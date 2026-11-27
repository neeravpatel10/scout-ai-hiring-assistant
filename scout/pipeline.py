"""The hiring pipeline: which stage each application is in, how it got there, notes on it, the audit log, erasure
and the funnel. Everything is a row in workspace/scout.db (see storage.py).

Product rules in code:
- A human decides: move() is called by the dashboard's stage buttons, never by the model. There is no auto-reject.
- Rejected and withdrawn need a reason (rejected: one of REJECT_REASONS, or "other: ...").
- Notes are redacted on save (no email, phone or date of birth is ever stored in a note).
- The audit log holds ids and numbers only, never names, emails or resume text, so it can survive an erasure.
"""
import difflib
import re
import shutil
from itertools import combinations

from . import settings as S, storage
from .storage import now, rows, transaction

STAGES = ["new", "screened", "shortlisted", "interview", "offer", "hired", "rejected", "withdrawn", "needs_human"]
REJECT_REASONS = ["missing must-have", "failed knockout", "weaker than shortlist", "position closed", "duplicate",
                  "other"]
_SAFE_WORDS = set(STAGES) | set(REJECT_REASONS) | {"gmail", "upload", "sample", "outbox", "recruiter", "scout"}
_ID = re.compile(r"[A-Za-z0-9_:.\-]{1,60}")


# ---------------- who is who ----------------
def candidate_of(app_id: str) -> dict:
    """The candidate behind an application: {id, display_name, email, email_norm, source, created_at, merged_into}.
    It holds the email address: mask it before showing it (guardrails.mask). {} when there is no such application."""
    r = rows("SELECT c.* FROM candidates c JOIN applications a ON a.candidate_id = c.id WHERE a.id = ?", (app_id,))
    return dict(r[0]) if r else {}


def applications_of(candidate_id: str) -> list[dict]:
    return [storage._app(r) for r in rows("SELECT * FROM applications WHERE candidate_id = ? ORDER BY rowid",
                                          (candidate_id,))]


def _name_key(name: str) -> str:
    return " ".join(re.sub(r"[^a-z ]", " ", (name or "").lower()).split())


def possible_duplicates() -> list[tuple[str, str, str]]:
    """(app_id, app_id, why) pairs. Same normalised email = the same candidate already ("same email"). A similar name
    on a different candidate is only a suggestion ("similar name"): a person decides, nothing is merged here."""
    apps = storage.load_index()
    out = [(a["id"], b["id"], "same email") for a, b in combinations(apps, 2) if a["candidate_id"] == b["candidate_id"]]
    for a, b in combinations(apps, 2):
        x, y = _name_key(a.get("name")), _name_key(b.get("name"))
        if a["candidate_id"] != b["candidate_id"] and x and y and difflib.SequenceMatcher(None, x, y).ratio() >= 0.85:
            out.append((a["id"], b["id"], "similar name"))
    return out


# ---------------- stages ----------------
def stage(app_id: str) -> str:
    r = rows("SELECT stage FROM applications WHERE id = ?", (app_id,))
    if not r:
        raise ValueError(f"no application {app_id}")
    return r[0]["stage"]


def move(app_id: str, to_stage: str, actor: str = "recruiter", reason: str = "") -> None:
    """Move an application to a stage and record it (a stage event + an audit row), in one transaction.
    Raises ValueError for an unknown stage or application, or a missing reason. Moving to the same stage does nothing."""
    if to_stage not in STAGES:
        raise ValueError(f"unknown stage {to_stage!r}: use one of {', '.join(STAGES)}")
    reason = (reason or "").strip()
    if to_stage in ("rejected", "withdrawn") and not reason:
        raise ValueError(f"a reason is required to move to {to_stage}")
    if to_stage == "rejected" and reason not in REJECT_REASONS and not reason.lower().startswith("other"):
        raise ValueError(f"reject reason must be one of {', '.join(REJECT_REASONS)} (or 'other: ...')")
    from .guardrails import redact_contacts
    with transaction() as db:
        r = db.execute("SELECT stage FROM applications WHERE id = ?", (app_id,)).fetchone()
        if r is None:
            raise ValueError(f"no application {app_id}")
        if r["stage"] == to_stage:
            return
        db.execute("UPDATE applications SET stage = ? WHERE id = ?", (to_stage, app_id))
        db.execute("INSERT INTO stage_events (app_id, from_stage, to_stage, reason, actor, at) VALUES (?,?,?,?,?,?)",
                   (app_id, r["stage"], to_stage, redact_contacts(reason), actor, now()))
        _audit(db, "stage_changed", f"app:{app_id}", {"from": r["stage"], "to": to_stage,
                                                      "reason": reason if reason in REJECT_REASONS else
                                                      ("other" if reason else None)}, actor)


def history(app_id: str) -> list[dict]:
    """Every stage change, oldest first: {id, app_id, from_stage, to_stage, reason, actor, at}."""
    return [dict(r) for r in rows("SELECT * FROM stage_events WHERE app_id = ? ORDER BY id", (app_id,))]


# ---------------- notes ----------------
def add_note(app_id: str, body: str, author: str = "recruiter") -> None:
    """A note on an application. Emails, phones and dates of birth are replaced before it is saved (HR-08)."""
    from .guardrails import redact_contacts
    if not body.strip():
        raise ValueError("an empty note")
    with transaction() as db:
        if not db.execute("SELECT 1 FROM applications WHERE id = ?", (app_id,)).fetchone():
            raise ValueError(f"no application {app_id}")
        db.execute("INSERT INTO notes (app_id, author, body, at) VALUES (?,?,?,?)",
                   (app_id, author, redact_contacts(body.strip()), now()))
        _audit(db, "note_added", f"app:{app_id}", {"chars": len(body.strip())}, author)


def notes(app_id: str) -> list[dict]:
    """{id, app_id, author, body, at}, oldest first."""
    return [dict(r) for r in rows("SELECT * FROM notes WHERE app_id = ? ORDER BY id", (app_id,))]


# ---------------- audit ----------------
def _clean(value):
    """Keep numbers, booleans, None, ids and the fixed stage/reason words; anything else becomes "[removed]".
    shortcut: a one-word name with a digit in it would pass as an id; callers pass ids, not names."""
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    text = str(value)
    if text in _SAFE_WORDS or ("@" not in text and _ID.fullmatch(text) and re.search(r"[\d_:\-]", text)):
        return text
    return "[removed]"


def _audit(db, action: str, entity: str, detail: dict, actor: str) -> None:
    import json
    db.execute("INSERT INTO audit_log (at, actor, action, entity, detail) VALUES (?,?,?,?,?)",
               (now(), actor, action, _clean(entity), json.dumps(_clean(detail or {}))))


def audit(action: str, entity: str, detail: dict, actor: str = "scout") -> None:
    """One audit row, e.g. audit("evaluated", "app:A-07", {"score": 71, "job_version": 2}).
    Ids and numbers only: any other text in `detail` (a name, an email, resume text) is stored as "[removed]"."""
    with transaction() as db:
        _audit(db, action, entity, detail, actor)


def audit_log(limit: int = 200) -> list[dict]:
    """The newest rows first: {id, at, actor, action, entity, detail (a dict)}."""
    import json
    return [dict(r) | {"detail": json.loads(r["detail"])}
            for r in rows("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (int(limit),))]


# ---------------- erasure ----------------
def erase_candidate(candidate_id: str, actor: str = "recruiter") -> dict:
    """Delete a person everywhere: their rows (cascade), the saved emails and resumes, LaTeX profiles, outbox copies,
    the exports (they name people; rebuilt in one click) and their vectors in the resume store.
    Message ids stay in `seen` (opaque ids), so the same email is not taken in again. The audit log keeps one row
    saying it happened, with ids and counts only. Returns {"candidate", "applications", "files", "store"}."""
    if not storage.get_candidate(candidate_id):
        raise ValueError(f"no candidate {candidate_id}")
    app_ids = [a["id"] for a in applications_of(candidate_id)]
    files = 0
    for app_id in app_ids:
        for folder, pattern in ((S.APPS, f"{app_id}.md"), (S.APPS, f"{app_id}_resume.*"), (S.OUTPUT, f"{app_id}_*"),
                                (S.OUTBOX, f"*_{app_id}_*.eml")):
            for path in folder.glob(pattern) if folder.is_dir() else []:
                path.unlink()
                files += 1
    shutil.rmtree(S.EXPORTS, ignore_errors=True)
    store = "none"
    if app_ids and (S.WORK / "chroma_db").is_dir():
        try:
            from .store import delete_ids
            delete_ids(app_ids)
            store = "deleted"
        except Exception as error:       # noqa: BLE001 - the rows and files still go; the report says what didn't
            store = f"not deleted: {error.__class__.__name__}"
    with transaction() as db:
        db.execute("DELETE FROM candidates WHERE id = ?", (candidate_id,))   # cascades to applications and below
        _audit(db, "candidate_erased", f"candidate:{candidate_id}",
               {"applications": app_ids, "files": files, "store": store == "deleted"}, actor)
    return {"candidate": candidate_id, "applications": app_ids, "files": files, "store": store}


# ---------------- funnel ----------------
def funnel(job_id: str) -> dict[str, int]:
    """How many applications to this job are in each stage (every stage listed, 0 included)."""
    counts = {r["stage"]: r["n"] for r in rows("SELECT stage, COUNT(*) AS n FROM applications WHERE job_id = ? "
                                                "GROUP BY stage", (job_id,))}
    return {s: counts.get(s, 0) for s in STAGES}
