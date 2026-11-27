"""Logins and roles (scout/auth.py + api/routers/auth.py): two demo accounts, sessions in SQLite, 401 without a
session, 403 when the role may not do it, and the person as the audit actor.   python -m pytest -q tests/test_auth.py"""
import json

import pytest
from conftest import load_measured
from fastapi.testclient import TestClient
from test_api import FakeLLM, login

from api import state
from api.main import app
from scout import auth, guardrails, pipeline, storage


@pytest.fixture
def two(home):
    """(recruiter client, hiring-manager client) on the same workspace, the 18 samples taken in and screened."""
    state.CACHE.clear(), state.SESSIONS.clear()
    state.CACHE.update({("llm", False): FakeLLM(load_measured()), ("llm", True): FakeLLM(), "store": None})
    with TestClient(app) as rec, TestClient(app) as man:
        login(rec, "ananya", "demo-recruiter")
        login(man, "farhan", "demo-manager")
        rec.post("/api/inbox/check", json={"source": "sample"})
        rec.post("/api/screen")
        yield rec, man
    state.CACHE.clear()


def test_bad_login_and_no_session_are_401(home):
    with TestClient(app) as c:
        for user, pw in (("ananya", "wrong"), ("nobody", "demo-recruiter"), ("", "")):
            r = c.post("/api/auth/login", json={"username": user, "password": pw})
            assert r.status_code == 401 and r.json()["detail"] == "Wrong username or password."
        assert c.get("/api/jobs").status_code == 401 and c.get("/api/auth/me").status_code == 401
        assert c.get("/api/health").status_code == 200, "health needs no login"
        r = c.post("/api/auth/login", json={"username": "Ananya", "password": "demo-recruiter"})
        assert r.json() == {"username": "ananya", "display_name": "Ananya (recruiter)", "role": "recruiter"}
        cookie = r.headers["set-cookie"].lower()
        assert "scout_session=" in cookie and "httponly" in cookie and "samesite=lax" in cookie and "path=/" in cookie
        assert c.get("/api/jobs").status_code == 200


def test_passwords_are_salted_scrypt_hashes(home):
    with TestClient(app) as c:
        login(c, "ananya", "demo-recruiter")
    rows = [dict(r) for r in storage.rows("SELECT * FROM users")]
    assert {r["username"] for r in rows} == {"ananya", "farhan"}
    assert all("demo" not in r["hash"] and len(r["hash"]) == 128 and len(r["salt"]) == 32 for r in rows)
    assert rows[0]["salt"] != rows[1]["salt"]


def test_hiring_manager_reads_and_notes_but_cannot_send_erase_or_configure(two):
    rec, man = two
    draft = rec.post("/api/applications/A-03/drafts", json={"kind": "invite"}).json()
    cid = rec.get("/api/applications/A-05").json()["candidate"]["id"]
    forbidden = [("post", f"/api/drafts/{draft['id']}/approve", None), ("post", f"/api/drafts/{draft['id']}/reject", None),
                 ("delete", f"/api/candidates/{cid}", None), ("post", "/api/gmail/connect", {"kind": "read"}),
                 ("delete", "/api/gmail/read", None), ("post", "/api/jobs/confirm", {"draft": {"title": "X"}}),
                 ("post", "/api/jobs/data_analyst/close", None), ("put", "/api/settings/send-mode", {"mode": "gmail"}),
                 ("post", "/api/screen", None), ("post", "/api/watcher", {"live": True}),
                 ("post", "/api/inbox/check", {"source": "sample"}), ("post", "/api/applications/A-03/drafts", {"kind": "reject"})]
    for method, path, body in forbidden:
        r = getattr(man, method)(path, **({"json": body} if body else {}))
        assert r.status_code == 403 and r.json()["detail"].startswith("Hiring managers can't"), (path, r.text)
    assert man.post(f"/api/drafts/{draft['id']}/approve").json()["detail"] == "Hiring managers can't approve emails."
    assert man.get("/api/jobs/data_analyst/ranking").status_code == 200
    assert man.post("/api/compare", json={"job_id": "data_analyst", "question": "Who is first?"}).status_code == 200
    assert man.post("/api/compare/table", json={"job_id": "data_analyst"}).status_code == 200
    assert man.post("/api/applications/A-03/notes", json={"body": "Strong SQL."}).status_code == 200
    assert man.post("/api/applications/A-03/stage", json={"to": "interview"}).json()["stage"] == "interview"
    no = man.post("/api/applications/A-03/stage", json={"to": "rejected", "reason": "missing must-have"})
    assert no.status_code == 403 and pipeline.stage("A-03") == "interview"
    assert [d["status"] for d in guardrails.load_drafts()] == ["pending"], "nothing was decided by the manager"


def test_the_audit_actor_is_the_person(two):
    rec, man = two
    man.post("/api/applications/A-03/notes", json={"body": "Strong SQL."})
    man.post("/api/applications/A-03/stage", json={"to": "shortlisted"})
    draft = rec.post("/api/applications/A-03/drafts", json={"kind": "invite"}).json()
    rec.post(f"/api/drafts/{draft['id']}/approve")
    rec.post("/api/jobs/support_lead/close")
    actors = {(r["action"], r["actor"]) for r in rec.get("/api/audit").json()}
    assert {("note_added", "farhan"), ("stage_changed", "farhan"), ("email_drafted", "ananya"),
            ("email_approved", "ananya"), ("job_closed", "ananya"), ("login", "farhan")} <= actors
    assert pipeline.notes("A-03")[0]["author"] == "farhan"


def test_logout_and_expiry_end_the_session(two):
    rec, man = two
    token = man.cookies.get(auth.COOKIE)
    assert man.post("/api/auth/logout").status_code == 200
    assert man.get("/api/auth/me").status_code == 401
    man.cookies.set(auth.COOKIE, token)                         # the old token, replayed: it is gone
    assert man.get("/api/jobs").status_code == 401
    db = storage.connect()
    db.execute("UPDATE sessions SET expires = '2000-01-01T00:00:00'")
    db.close()
    assert rec.get("/api/auth/me").status_code == 401, "an expired session is refused"


def test_demo_users_shown_or_hidden_and_overridable(home, monkeypatch):
    with TestClient(app) as c:
        shown = c.get("/api/auth/demo-users").json()
        assert [(u["username"], u["role"], u["password"]) for u in shown] == [
            ("ananya", "recruiter", "demo-recruiter"), ("farhan", "hiring_manager", "demo-manager")]
        monkeypatch.setenv("SCOUT_DEMO_LOGINS", "0")
        assert c.get("/api/auth/demo-users").status_code == 404
        auth._SYNCED.clear()
        monkeypatch.setenv("SCOUT_USERS", json.dumps([{"username": "zoe", "password": "s3cret-pass", "role": "recruiter"}]))
        assert c.post("/api/auth/login", json={"username": "ananya", "password": "demo-recruiter"}).status_code == 401
        assert login(c, "zoe", "s3cret-pass")["role"] == "recruiter"
