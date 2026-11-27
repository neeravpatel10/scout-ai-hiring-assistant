"""Every read and write of Scout's records, in one SQLite file: workspace/scout.db (stdlib sqlite3, no server).

Why SQLite and not JSON files: the Gmail watcher and the dashboard both write. Rewriting a whole JSON file can lose
the other side's update; a SQLite transaction can't. WAL mode lets readers and one writer work at the same time.

    candidates    one person, deduped by normalised email (Gmail dots and +tags removed)
    applications  one application: the same dict the old applications.json held, + candidate_id and stage
    evaluations   app_id -> the evaluation dict (JSON text) + the job version it was scored against
    emails        drafts waiting for approval, and what happened to each
    seen          message ids already taken in (opaque ids, no personal data)
    stage_events, notes, audit_log   written by pipeline.py
Deleting a candidate deletes its applications, and those delete their evaluations, emails, stage events and notes
(ON DELETE CASCADE). The audit log has no link to them, so it survives an erasure.
Resumes, the outbox .eml files and the Chroma store stay files. Jobs stay JSON files (jobs.py owns them).
Always `?` placeholders, never f-strings in SQL: a name like "O'Brien" or "'; DROP TABLE" is just data.
"""
import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from . import settings as S

_JOBS_LOCK = threading.Lock()     # jobs.json is still a file: one writer at a time in this process
_INIT_LOCK = threading.Lock()     # creating the tables + WAL switch + JSON import happen once per database file
_READY: set[Path] = set()         # shortcut: per process; another process creating the same file at the same instant
                                  # could still race (the watcher and the dashboard start seconds apart in practice)

SCHEMA = """
CREATE TABLE IF NOT EXISTS candidates (
    id TEXT PRIMARY KEY, display_name TEXT, email TEXT, email_norm TEXT UNIQUE, source TEXT,
    created_at TEXT, merged_into TEXT);
CREATE TABLE IF NOT EXISTS applications (
    id TEXT PRIMARY KEY, candidate_id TEXT REFERENCES candidates(id) ON DELETE CASCADE,
    job_id TEXT, source TEXT, stage TEXT NOT NULL DEFAULT 'new', data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS evaluations (
    app_id TEXT PRIMARY KEY REFERENCES applications(id) ON DELETE CASCADE,
    job_version INTEGER NOT NULL DEFAULT 1, data TEXT NOT NULL, saved_at TEXT);
CREATE TABLE IF NOT EXISTS emails (
    id TEXT PRIMARY KEY, app_id TEXT REFERENCES applications(id) ON DELETE CASCADE,
    kind TEXT, status TEXT, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS seen (msg_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS stage_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT, app_id TEXT REFERENCES applications(id) ON DELETE CASCADE,
    from_stage TEXT, to_stage TEXT, reason TEXT, actor TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT, app_id TEXT REFERENCES applications(id) ON DELETE CASCADE,
    author TEXT, body TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, actor TEXT, action TEXT, entity TEXT, detail TEXT);
CREATE INDEX IF NOT EXISTS apps_by_job ON applications(job_id);
CREATE INDEX IF NOT EXISTS apps_by_candidate ON applications(candidate_id);
"""


def db_path() -> Path:
    return S.WORK / "scout.db"


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def connect() -> sqlite3.Connection:
    """A new connection (one per call: safe from any thread). Creates the tables on first use, and the first time
    it imports an old JSON workspace (applications.json, evaluations.json, ...) so nothing is lost or re-scored.
    Autocommit mode: writers use `with transaction() as db:`."""
    path = db_path()
    with _INIT_LOCK:            # first use: one thread creates the file, switches to WAL and imports; the rest wait
        if path not in _READY or not path.exists():     # a deleted workspace is set up again
            S.WORK.mkdir(parents=True, exist_ok=True)
            fresh = not path.exists()
            db = sqlite3.connect(path, timeout=30, isolation_level=None)
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript(SCHEMA)
            if fresh:
                db.execute("PRAGMA foreign_keys=ON")
                _import_json(db)
            db.close()
            _READY.add(path)
    db = sqlite3.connect(path, timeout=30, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")        # off by default in SQLite: without it CASCADE does nothing
    return db


@contextmanager
def transaction():
    """One write transaction. BEGIN IMMEDIATE takes the write lock at the start, so two writers wait in line
    (up to 30 s) instead of failing halfway. Commits on success, rolls back on any error."""
    db = connect()
    try:
        db.execute("BEGIN IMMEDIATE")
        yield db
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise
    finally:
        db.close()


def rows(sql: str, params=()) -> list[sqlite3.Row]:
    db = connect()
    try:
        return db.execute(sql, params).fetchall()
    finally:
        db.close()


# ---------------- candidates ----------------
def normalise_email(address: str) -> str:
    """'Scout.Test+jobs@GMail.com' -> 'scouttest@gmail.com'. Lower-case always; for Gmail, dots and +tags don't change
    the inbox, so they are dropped. Other domains keep dots (they can matter there). '' stays ''."""
    user, _, domain = (address or "").strip().lower().partition("@")
    if not domain:
        return ""
    if domain in ("gmail.com", "googlemail.com"):
        user, domain = user.split("+", 1)[0].replace(".", ""), "gmail.com"
    return f"{user}@{domain}"


def _candidate_for(db, app: dict) -> str:
    """The candidate id for this application: the existing one with the same normalised email, or a new one.
    An application with no address (a dashboard upload) always gets its own candidate."""
    email = app.get("sender") or ""
    if not email:
        from .guardrails import sender_address      # the From line of the saved A-NN.md (intake writes it first)
        email = sender_address(app["id"])
    norm = normalise_email(email) or None
    if norm and (hit := db.execute("SELECT id FROM candidates WHERE email_norm = ?", (norm,)).fetchone()):
        return hit["id"]
    last = db.execute("SELECT MAX(CAST(SUBSTR(id, 3) AS INTEGER)) FROM candidates").fetchone()[0] or 0
    cid = f"C-{last + 1:04d}"
    db.execute("INSERT INTO candidates (id, display_name, email, email_norm, source, created_at) VALUES (?,?,?,?,?,?)",
               (cid, app.get("name", ""), email, norm, app.get("source", ""), now()))
    return cid


def get_candidate(candidate_id: str) -> dict | None:
    r = rows("SELECT * FROM candidates WHERE id = ?", (candidate_id,))
    return dict(r[0]) if r else None


# ---------------- applications ----------------
_COLUMNS = ("candidate_id", "stage")         # live in their own columns; added to the dict on load


def _app(r) -> dict:
    return json.loads(r["data"]) | {"candidate_id": r["candidate_id"], "stage": r["stage"]}


def _save_app(db, app: dict) -> None:
    data = {k: v for k, v in app.items() if k not in _COLUMNS}
    old = db.execute("SELECT candidate_id FROM applications WHERE id = ?", (app["id"],)).fetchone()
    cid = old["candidate_id"] if old else _candidate_for(db, app)
    db.execute("INSERT INTO applications (id, candidate_id, job_id, source, data) VALUES (?,?,?,?,?) "
               "ON CONFLICT(id) DO UPDATE SET job_id = excluded.job_id, source = excluded.source, data = excluded.data",
               (app["id"], cid, app.get("job_id"), app.get("source"), json.dumps(data, ensure_ascii=False)))


def load_index() -> list[dict]:
    """Every application, oldest first: {id, name, job_id, role, applied, source, msg_id, resume, ...,
    candidate_id, stage}."""
    return [_app(r) for r in rows("SELECT * FROM applications ORDER BY rowid")]


def app_by_id(app_id: str) -> dict | None:
    r = rows("SELECT * FROM applications WHERE id = ?", (app_id,))
    return _app(r[0]) if r else None


def save_application(app: dict) -> None:
    """Insert or update one application. A new one is linked to its candidate (deduped by normalised email).
    The stage is never changed here: only pipeline.move() changes it."""
    with transaction() as db:
        _save_app(db, app)


def save_index(apps: list[dict]) -> None:
    """Upsert every application in the list. Unlike the old JSON rewrite, it never deletes a row that is missing
    from the list: a writer holding a stale list can't wipe the other writer's new rows. Delete with
    delete_applications()."""
    with transaction() as db:
        for app in apps:
            _save_app(db, app)


def delete_applications(app_ids: list[str]) -> None:
    """Delete these applications and (cascade) their evaluations, emails, stage events and notes. A candidate
    left with no application is deleted too (it holds an email address). Files are the caller's job."""
    with transaction() as db:
        db.executemany("DELETE FROM applications WHERE id = ?", [(i,) for i in app_ids])
        db.execute("DELETE FROM candidates WHERE id NOT IN (SELECT candidate_id FROM applications "
                   "WHERE candidate_id IS NOT NULL)")


delete_live = delete_applications          # the old name, used by intake.purge_live


# ---------------- evaluations ----------------
def _save_eval(db, app_id: str, ev: dict, job_version: int) -> None:
    data = {k: v for k, v in ev.items() if k != "job_version"}
    db.execute("INSERT INTO evaluations (app_id, job_version, data, saved_at) VALUES (?,?,?,?) ON CONFLICT(app_id) "
               "DO UPDATE SET job_version = excluded.job_version, data = excluded.data, saved_at = excluded.saved_at",
               (app_id, int(job_version), json.dumps(data, ensure_ascii=False), now()))


def load_evaluations() -> dict[str, dict]:
    """app_id -> the evaluation dict as saved (Evaluation.model_dump() + job_id, scored_by, ...) + job_version."""
    return {r["app_id"]: json.loads(r["data"]) | {"job_version": r["job_version"]}
            for r in rows("SELECT * FROM evaluations ORDER BY rowid")}


def save_evaluation(app_id: str, ev: dict, job_version: int = 1) -> None:
    """Insert or replace one evaluation. The application must exist (foreign key)."""
    with transaction() as db:
        _save_eval(db, app_id, ev, job_version)


load_evaluations_raw = load_evaluations    # the old name


def save_evaluations_raw(evals: dict) -> None:
    """Upsert every evaluation in the dict (the old whole-file save; never deletes). job_version comes from each
    dict's own "job_version" key (default 1)."""
    with transaction() as db:
        for app_id, ev in evals.items():
            _save_eval(db, app_id, ev, ev.get("job_version", 1))


# ---------------- emails (drafts) ----------------
def _save_draft(db, d: dict) -> None:
    db.execute("INSERT INTO emails (id, app_id, kind, status, data) VALUES (?,?,?,?,?) ON CONFLICT(id) DO UPDATE "
               "SET app_id = excluded.app_id, kind = excluded.kind, status = excluded.status, data = excluded.data",
               (d["id"], d.get("app_id"), d.get("kind"), d.get("status"), json.dumps(d, ensure_ascii=False)))


def load_drafts() -> list[dict]:
    """Every email draft, oldest first, as guardrails writes it (id, app_id, kind, to, subject, body, status, ...)."""
    return [json.loads(r["data"]) for r in rows("SELECT data FROM emails ORDER BY rowid")]


def save_draft(d: dict) -> None:
    with transaction() as db:
        _save_draft(db, d)


def save_drafts(drafts: list[dict]) -> None:
    """Upsert every draft in the list (never deletes)."""
    with transaction() as db:
        for d in drafts:
            _save_draft(db, d)


# ---------------- seen message ids ----------------
def seen_ids() -> set[str]:
    return {r["msg_id"] for r in rows("SELECT msg_id FROM seen")}


def load_seen() -> list[str]:
    return [r["msg_id"] for r in rows("SELECT msg_id FROM seen ORDER BY rowid")]


def mark_seen(msg_ids: list[str]) -> None:
    with transaction() as db:
        db.executemany("INSERT OR IGNORE INTO seen (msg_id) VALUES (?)", [(m,) for m in msg_ids])


save_seen = mark_seen                      # the old name: adds, never removes


# ---------------- old JSON workspace ----------------
def _read(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def _import_json(db) -> None:
    """Runs once, when scout.db is created: copy an old JSON workspace in. The JSON files are left as they were."""
    old = [_read(p, None) for p in (S.INDEX, S.EVALS, S.DRAFTS, S.SEEN)]
    if not any(old):
        return
    index, evals, drafts, seen = old[0] or [], old[1] or {}, old[2] or [], old[3] or []
    db.execute("BEGIN IMMEDIATE")
    try:
        for app in index:
            _save_app(db, app)
        known = {a["id"] for a in index}
        for app_id, ev in evals.items():
            if app_id in known:
                _save_eval(db, app_id, ev, ev.get("job_version", 1))
        for d in drafts:
            if d.get("app_id") in known:
                _save_draft(db, d)
        db.executemany("INSERT OR IGNORE INTO seen (msg_id) VALUES (?)", [(m,) for m in seen])
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise


# ---------------- jobs (JSON files; jobs.py owns the shape) ----------------
def load_seed_jobs() -> dict[str, dict]:
    folder = S.DATA / "jobs"
    return {p.stem: _read(p, {}) for p in sorted(folder.glob("*.json"))} if folder.is_dir() else {}


def load_saved_jobs() -> dict[str, dict]:
    return _read(S.JOBS_FILE, {})


def save_job(job: dict) -> None:
    """Write to a temp file, then rename: a crash mid-write never leaves half a file."""
    import os
    import tempfile
    with _JOBS_LOCK:
        jobs = load_saved_jobs() | {job["id"]: job}
        S.JOBS_FILE.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=S.JOBS_FILE.parent, suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(jobs, f, indent=1, ensure_ascii=False)
        os.replace(tmp, S.JOBS_FILE)
