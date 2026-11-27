"""The FastAPI backend (api/), tested with TestClient: the real routes and the real Scout code, fake models (one for
sample text, one standing in for the local model), fake Gmail, a fresh workspace per test (conftest's `home`).
Every response any test receives is scanned for email addresses and phone numbers.   python -m pytest -q tests/test_api.py"""
import json
import re
import time
from types import SimpleNamespace

import pytest
from conftest import DATA, DOCX, FakeChat, FakeGmail, ScriptedEvaluator, gmail_msg, load_measured, make_eval, word_file
from fastapi.testclient import TestClient

from api import state
from api.main import app
from scout import gmail_setup, guardrails, pipeline, settings as S, storage

ORIGIN = "http://localhost:3000"


class FakeLLM(FakeChat):
    """Every model call the API can make: a JobDraft, scripted evaluations, a ResumeData, compare answers.
    `used` records each structured call's schema, so a test can tell which model (cloud or local) did the work."""

    def __init__(self, evaluations=None, draft=None):
        super().__init__()
        self.scorer, self.draft, self.used = ScriptedEvaluator(evaluations or {}), draft, []

    def with_structured_output(self, schema, **kw):
        from scout.builder import ResumeData
        self.used.append(schema.__name__)
        if schema.__name__ == "JobSpec":
            return SimpleNamespace(invoke=lambda m: self.draft)
        if schema.__name__ == "ResumeData":
            return SimpleNamespace(invoke=lambda m: ResumeData(name="Test Person", headline="Support lead",
                                                               target_role="r", skills=["Zendesk"], experience=[],
                                                               education=[]))
        return self.scorer


def login(client, username, password):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return r.json()


class Client(TestClient):
    """A TestClient that keeps every response body, for the contact-details scan."""
    bodies: list[str] = []

    def request(self, *args, **kwargs):
        r = super().request(*args, **kwargs)
        Client.bodies.append(r.text)
        return r


@pytest.fixture
def api(home):
    """(client, cloud, local): the client, the fake default model and the fake LOCAL model (live text only)."""
    state.CACHE.clear(), state.FEED.clear(), state.SESSIONS.clear()
    state.WATCH["last_check"] = None
    measured = load_measured()
    cloud, local = FakeLLM(measured), FakeLLM(measured)
    local.scout_local = True                     # what settings.is_local looks for (the privacy guard)
    state.CACHE.update({("llm", False): cloud, ("llm", True): local, "store": None})
    Client.bodies = []
    with Client(app) as client:
        login(client, "ananya", "demo-recruiter")
        yield client, cloud, local
    state.stop()
    state.CACHE.clear()
    for body in Client.bodies:            # the privacy rule, for every response of every test
        assert not re.search(guardrails.EMAIL, body), f"an email address left the API: {body[:200]}"
        assert not re.search(guardrails.PHONE, body), f"a phone number left the API: {body[:200]}"


def screened(client):
    """The 18 sample applications taken in (0 calls) and screened with the measured evaluations."""
    assert len(client.post("/api/inbox/check", json={"source": "sample"}).json()["new"]) == 18
    return client.post("/api/screen").json()


def test_health_settings_and_send_mode(api):
    client, _, _ = api
    assert client.get("/api/health").json() == {"ok": True}
    s = client.get("/api/settings").json()
    assert s["send_mode"] == "outbox" and s["company"] == S.COMPANY and s["live_model"]
    assert client.put("/api/settings/send-mode", json={"mode": "gmail"}).json()["send_mode"] == "gmail"
    assert S.SEND_MODE == "gmail"
    bad = client.put("/api/settings/send-mode", json={"mode": "carrier pigeon"})
    assert bad.status_code == 422 and isinstance(bad.json()["detail"], str)
    client.put("/api/settings/send-mode", json={"mode": "outbox"})


def test_jobs_list_one_close_reopen_funnel(api):
    client, _, _ = api
    jobs = client.get("/api/jobs").json()
    assert {j["id"] for j in jobs} >= {"backend_engineer", "data_analyst"} and jobs[0]["must_count"] > 0
    job = client.get("/api/jobs/data_analyst").json()
    assert job["requirements"] and job["status"] == "open"
    assert client.get("/api/jobs/nope").status_code == 404
    assert client.post("/api/jobs/data_analyst/close").json()["status"] == "closed"
    assert client.post("/api/jobs/data_analyst/reopen").json()["status"] == "open"
    assert client.post("/api/jobs/nope/close").status_code == 404
    funnel = client.get("/api/jobs/data_analyst/funnel").json()
    assert set(funnel) == set(pipeline.STAGES)


JD = "Kitchen Manager, Bengaluru. You must hold a food safety certificate. Hindi is a plus."


def test_job_draft_then_confirm(api):
    from scout.jobs import JobDraft, Requirement
    client, cloud, _ = api
    cloud.draft = JobDraft(title="Kitchen Manager", location="Bengaluru", requirements=[
        Requirement(text="Food safety certificate", weight=3, jd_quote="hold a food safety certificate"),
        Requirement(text="Hindi", must=False, kind="language", jd_quote="Hindi is a plus"),
        Requirement(text="Young and energetic", weight=1, jd_quote="young")])
    r = client.post("/api/jobs/draft", json={"text": JD}).json()
    assert [q["id"] for q in r["draft"]["requirements"]] == ["r1", "r2", "r3"]
    assert any(f["req_id"] == "r3" and f["level"] == "error" for f in r["flags"]), "invented + protected word"
    by_file = client.post("/api/jobs/draft", files={"file": ("jd.txt", JD.encode(), "text/plain")})
    assert by_file.status_code == 200 and by_file.json()["draft"]["source_text"] == JD
    assert client.post("/api/jobs/draft", files={"file": ("jd.exe", b"x")}).status_code == 422
    assert client.post("/api/jobs/draft", json={"text": "  "}).status_code == 422
    draft = r["draft"] | {"requirements": r["draft"]["requirements"][:2]}         # the person deleted row r3
    job = client.post("/api/jobs/confirm", json={"draft": draft}).json()
    assert job["id"] == "kitchen_manager" and job["version"] == 1 and job["status"] == "open"
    assert "kitchen_manager" in {j["id"] for j in client.get("/api/jobs").json()}
    no_must = draft | {"requirements": [draft["requirements"][1]]}
    bad = client.post("/api/jobs/confirm", json={"draft": no_must})
    assert bad.status_code == 422 and "must-have" in bad.json()["detail"]


def test_sample_screen_ranking_and_profile_with_checked_quotes(api):
    client, cloud, local = api
    r = screened(client)
    assert len(r["evaluated"]) == 18 and r["local_calls"] == 0 and not local.scorer.calls, "sample data: cloud"
    assert r["calls"] == len(cloud.scorer.calls)
    rank = client.get("/api/jobs/data_analyst/ranking").json()
    assert rank["ranked"] and rank["ranked"][0]["rank"] == 1 and rank["ranked"][0]["live"] is False
    assert all(c["reason"] for c in rank["others"])
    top = rank["ranked"][0]["app_id"]
    p = client.get(f"/api/applications/{top}").json()
    assert p["card"]["app_id"] == top and p["stage"] == "new" and len(p["interview_questions"]) == 3
    assert any(q["checked"] and q["evidence"] for q in p["requirements"])
    assert "***@" in p["candidate"]["masked_email"]
    assert client.get("/api/applications/A-99").status_code == 404


def test_stage_notes_and_approve_writes_the_outbox(api):
    client, _, _ = api
    screened(client)
    bad = client.post("/api/applications/A-01/stage", json={"to": "rejected"})
    assert bad.status_code == 422 and "reason" in bad.json()["detail"]
    p = client.post("/api/applications/A-01/stage", json={"to": "rejected", "reason": "missing must-have"}).json()
    assert p["stage"] == "rejected" and p["history"][-1]["to_stage"] == "rejected"
    p = client.post("/api/applications/A-01/notes", json={"body": "call her at 98450 12345 or a.b@x.com"}).json()
    assert p["notes"][-1]["body"] == "call her at [phone] or [email]"
    yes = client.post("/api/applications/A-03/drafts", json={"kind": "invite"}).json()
    no = client.post("/api/applications/A-02/drafts", json={"kind": "reject"}).json()
    assert yes["to"].startswith(guardrails.sender_address("A-03")[0]) and "***@" in yes["to"]
    assert {d["id"] for d in client.get("/api/drafts").json()} == {yes["id"], no["id"]}
    assert client.post(f"/api/drafts/{no['id']}/reject").json()["draft"]["status"] == "rejected"
    assert not S.OUTBOX.exists() or not list(S.OUTBOX.glob("*.eml")), "Reject writes nothing"
    done = client.post(f"/api/drafts/{yes['id']}/approve").json()
    assert done["draft"]["status"] == "sent" and len(list(S.OUTBOX.glob("*.eml"))) == 1
    assert client.post(f"/api/drafts/{yes['id']}/approve").json()["draft"]["status"] == "sent", "one per approval"
    assert len(list(S.OUTBOX.glob("*.eml"))) == 1
    assert len(client.get("/api/drafts?status=all").json()) == 2 and not client.get("/api/drafts").json()
    assert client.post("/api/drafts/D-999/approve").status_code == 404


def test_erase_a_candidate(api):
    client, _, _ = api
    screened(client)
    cid = client.get("/api/applications/A-05").json()["candidate"]["id"]
    out = client.delete(f"/api/candidates/{cid}").json()
    assert "A-05" in out["applications"] and out["files"] >= 1
    assert client.get("/api/applications/A-05").status_code == 404
    assert client.get("/api/audit?limit=5").json()[0]["action"] == "candidate_erased"
    assert client.delete(f"/api/candidates/{cid}").status_code == 404


def test_export_and_downloads(api):
    client, _, _ = api
    screened(client)
    files = client.post("/api/export").json()["files"]
    assert "data_analyst_shortlist.csv" in files and "data_analyst_shortlist.md" in files
    csv = client.get("/api/export/data_analyst.csv")
    assert csv.status_code == 200 and csv.text.startswith("rank,name")
    assert client.get("/api/export/data_analyst.md").text.startswith("# Shortlist")
    assert client.get("/api/export/nope.csv").status_code == 404
    assert client.get("/api/export/..%5C..%5Cscout.csv").status_code == 404


def test_late_check_then_the_watcher_on_and_off(api, monkeypatch):
    client, cloud, local = api
    r = client.post("/api/inbox/check", json={"source": "late"}).json()
    assert r["new"] == ["A-19", "A-20", "A-21"] and r["evaluated"] == ["A-20"] and len(r["resend_drafts"]) == 1
    assert set(r["needs_human"]) == {"A-19", "A-21"} and not local.scorer.calls
    monkeypatch.setattr(S, "POLL_SECONDS", 0.05)
    assert client.post("/api/watcher", json={"live": True}).json()["live"] is True
    deadline = time.time() + 5
    while time.time() < deadline and len([e for e in state.FEED if e["kind"] == "check"]) < 3:
        time.sleep(0.05)
    w = client.get("/api/watcher").json()
    assert w["live"] and w["source"] == "late" and w["last_check"] and w["every"] == 0.05
    assert [e["kind"] for e in w["events"]].count("check") >= 3, "the thread keeps checking (0 new each time)"
    assert client.post("/api/watcher", json={"live": False}).json()["live"] is False
    assert not state.is_watching()


def test_live_applications_only_reach_the_local_model(api, home, monkeypatch):
    client, cloud, local = api
    local.scorer.table["A-01"] = lambda: make_eval("A-01", 60, 0, ["Zendesk"])
    resume = word_file("Test Person", "Support lead, 5 years. Zendesk and Freshdesk.", "test.person@example.org")
    up = client.post("/api/inbox/upload", data={"name": "Test Person", "job_id": "support_lead"},
                     files={"file": ("cv.docx", resume, DOCX)}).json()
    assert up == {"app_id": "A-01", "screened": True, "note": ""} and local.scorer.calls == ["A-01"]
    again = client.post("/api/inbox/upload", data={"name": "Test Person", "job_id": "support_lead"},
                        files={"file": ("cv.docx", resume, DOCX)})
    assert again.status_code == 409
    ask = client.post("/api/compare", json={"job_id": "support_lead", "question": "Compare them on must-haves."}).json()
    assert ask["local"] is True and len(local.calls) == 1 and not cloud.calls
    more = client.post("/api/compare", json={"job_id": "support_lead", "question": "Why?", "session_id": ask["session_id"]})
    assert more.json()["session_id"] == ask["session_id"] and len(local.calls) == 2
    tex = client.get("/api/applications/A-01/profile.tex")
    assert tex.status_code == 200 and r"\documentclass" in tex.text and "ResumeData" in local.used
    assert client.get("/api/applications/A-01").json()["live"] is True
    monkeypatch.setattr(S, "SECRETS", home)
    (home / "token_read.json").write_text(json.dumps({"scopes": S.READ_SCOPES}))
    msg = gmail_msg("m1", "[TT-APPLY] Customer Support Lead - Ravi Kumar", "Hi, my resume is attached.",
                    attach=("cv.docx", DOCX, word_file("Ravi Kumar", "Support lead, Zendesk.")),
                    sender="Ravi Kumar <ravi.k@example.org>")
    state.CACHE[("gmail", "read")] = FakeGmail([msg])
    local.scorer.table["A-02"] = lambda: make_eval("A-02", 50, 0, ["Zendesk"])
    got = client.post("/api/gmail/check").json()
    assert got["new"] == ["A-02"] and got["evaluated"] == ["A-02"] and local.scorer.calls[-1] == "A-02"
    assert not cloud.scorer.calls and not cloud.used, "no live text ever reached the default model"


DESKTOP = json.dumps({"installed": {"client_id": "123.apps.googleusercontent.com", "client_secret": "x"}}).encode()


class ProfileGmail(FakeGmail):
    def getProfile(self, userId):
        self._next = {"emailAddress": "scout.demo.account@gmail.com"}
        return self


def test_gmail_credentials_connect_status_disconnect(api, home, monkeypatch):
    client, _, _ = api
    monkeypatch.setattr(S, "SECRETS", home)
    s = client.get("/api/gmail/status").json()
    assert s["credentials"] is False and s["read"] is None and len(s["steps"]) == len(gmail_setup.STEPS)
    bad = client.post("/api/gmail/credentials", files={"file": ("c.json", b'{"web": {"client_id": "1"}}')})
    assert bad.status_code == 422 and "Web application" in bad.json()["detail"]
    ok = client.post("/api/gmail/credentials", files={"file": ("c.json", DESKTOP)})
    assert ok.json()["credentials"] is True and "client_secret" not in ok.text

    class FakeFlow:
        @classmethod
        def from_client_secrets_file(cls, path, scopes):
            return cls()

        def run_local_server(self, **kw):
            return SimpleNamespace(to_json=lambda: json.dumps({"scopes": S.READ_SCOPES, "refresh_token": "r"}))
    monkeypatch.setattr(gmail_setup, "InstalledAppFlow", FakeFlow)
    s = client.post("/api/gmail/connect", json={"kind": "read"}).json()
    assert s["read"]["refresh"] is True and s["send"] is None and (home / "token_read.json").exists()
    state.CACHE[("gmail", "read")] = ProfileGmail()
    assert client.get("/api/gmail/status").json()["account_masked"] == "s***@gmail.com"
    assert client.delete("/api/gmail/read").json()["read"] is None and not (home / "token_read.json").exists()
    assert client.post("/api/gmail/check").status_code == 409


def test_cors_only_for_the_frontend_and_errors_are_json(api, monkeypatch):
    client, _, _ = api
    pre = {"Access-Control-Request-Method": "GET"}
    ok = client.options("/api/jobs", headers=pre | {"Origin": ORIGIN})
    assert ok.headers.get("access-control-allow-origin") == ORIGIN
    also = client.options("/api/jobs", headers=pre | {"Origin": "http://127.0.0.1:3000"})
    assert also.headers.get("access-control-allow-origin") == "http://127.0.0.1:3000"
    evil = client.options("/api/jobs", headers=pre | {"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in evil.headers

    def boom(job_id):
        raise RuntimeError("broken for someone@example.com")
    monkeypatch.setattr(pipeline, "funnel", boom)
    r = client.get("/api/jobs/data_analyst/funnel", headers={"Origin": ORIGIN})
    assert r.status_code == 500 and r.json()["detail"] == "RuntimeError: broken for [email]"
    assert r.headers.get("access-control-allow-origin") == ORIGIN, "a 500 still reaches the browser"


def test_scout_model_fake_runs_the_whole_flow_with_builder_gs_fakes(api, monkeypatch):
    """SCOUT_MODEL=fake (scout/fakes.py): the services the API makes itself, no injected fakes, no model at all."""
    client, _, _ = api
    monkeypatch.setattr(S, "BACKEND", "fake")
    state.CACHE.clear()
    r = screened(client)
    assert len(r["evaluated"]) == 18 and not r["errors"]
    resume = word_file("Test Person", "Customer support lead, Zendesk, 5 years of experience.")
    up = client.post("/api/inbox/upload", data={"name": "Test Person", "job_id": "support_lead"},
                     files={"file": ("cv.docx", resume, DOCX)}).json()
    assert up["screened"] is True, up
    ask = client.post("/api/compare", json={"job_id": "support_lead", "question": "Who first?"}).json()
    assert ask["local"] is True and ask["answered_by"] == "code" and "is first" in ask["answer"]
    ask = client.post("/api/compare", json={"job_id": "support_lead", "question": "Compare them."}).json()
    assert ask["answered_by"] == "model" and "fake" in ask["answer"]
    assert client.get(f"/api/applications/{up['app_id']}/profile.tex").status_code == 200
    assert client.post("/api/jobs/draft", json={"text": JD}).json()["draft"]["source_text"] == JD
    ranked = client.get("/api/jobs/backend_engineer/ranking").json()["ranked"]
    assert ranked and all(c["score"] is not None for c in ranked)


def test_ids_with_long_digit_runs_are_not_redacted():
    """A job title with a long number made the id look like a phone: ids must survive, free text must not."""
    from api.main import scrub
    out = scrub({"job_id": "barista_1795766689382", "id": "A-1795766689382",
                 "summary": "call +91 90000 11111", "app_id": "x y +91 90000 11111"})
    assert out["job_id"] == "barista_1795766689382" and out["id"] == "A-1795766689382"
    assert "[phone]" in out["summary"] and "[phone]" in out["app_id"]     # an id with spaces is not a plain id


# ---------------- v3: a compare that can be trusted, a score people understand ----------------
def test_compare_table_follows_the_code_ranking_with_exact_labels(api):
    from scout.compare import CompareChat
    from scout.jobs import get_job
    from scout.scoring import rank
    client, cloud, _ = api
    screened(client)
    t = client.post("/api/compare/table", json={"job_id": "data_analyst"}).json()
    ranked = rank("data_analyst")[0]
    assert [c["app_id"] for c in t["candidates"]] == [c["app"]["id"] for c in ranked], "table order = rank order"
    assert [c["rank"] for c in t["candidates"]] == list(range(1, len(ranked) + 1))
    job = get_job("data_analyst")
    assert [r["must"] for r in t["requirements"]] == sorted((r.must for r in job.requirements), reverse=True)
    assert {(r["text"], r["must"]) for r in t["requirements"]} == {(r.text, r.must) for r in job.requirements}
    for c in t["candidates"]:
        assert c["match"] == round(100 * c["points_met"] / c["points_total"])
        assert all(q["quote"] is None or q["verdict"] != "missing" for q in c["requirements"])
    chosen = [t["candidates"][-1]["app_id"], "A-02"]
    two = client.post("/api/compare/table", json={"job_id": "data_analyst", "app_ids": chosen}).json()
    assert [c["app_id"] for c in two["candidates"]][0] == chosen[0] and len(two["candidates"]) == 2
    system = CompareChat(cloud, "data_analyst").system
    for r in job.requirements:
        assert f"[{'MUST-HAVE' if r.must else 'NICE-TO-HAVE'}, weight {r.weight}] {r.text}:" in system


def test_weakest_is_answered_by_code_with_rank_tie_breaks(api):
    from scout.scoring import rank
    client, cloud, _ = api
    screened(client)
    ranked = rank("data_analyst")[0]
    r = client.post("/api/compare", json={"job_id": "data_analyst", "question": "Who is the weakest and why?"}).json()
    assert r["answered_by"] == "code" and not cloud.calls, "0 model calls"
    assert r["answer"].startswith(f"{ranked[-1]['app']['name']} ({ranked[-1]['app']['id']}) is last")
    assert f"Match {ranked[-1]['score']}%" in r["answer"]
    top = client.post("/api/compare", json={"job_id": "data_analyst", "question": "Who should we interview first?"}).json()
    assert top["answered_by"] == "code" and f"({ranked[0]['app']['id']}) is first" in top["answer"]


def test_an_invented_quote_is_marked_unverified(api):
    client, cloud, _ = api
    screened(client)
    t = client.post("/api/compare/table", json={"job_id": "data_analyst"}).json()
    real = next(q["quote"] for q in t["candidates"][0]["requirements"] if q["quote"])
    invented = "daily hands-on SQL experience using BigQuery"
    cloud.answers = [f'Both are strong: "{real}" and "{invented}".']
    r = client.post("/api/compare", json={"job_id": "data_analyst", "question": "Compare the top two on must-haves"}).json()
    assert r["answered_by"] == "model" and len(cloud.calls) == 1
    assert r["unverified"] == [invented] and f"⟨unverified: {invented}⟩" in r["answer"]
    assert f'"{real}"' in r["answer"], "a checked quote keeps its quote marks"


def test_match_breakdown_on_a_hand_computed_example(api):
    from scout.intake import check_inbox, upload_message
    from scout.jobs import add_job
    from scout.scoring import card, evaluate_new
    client, _, local = api
    add_job("Test Analyst", ["Python", "SQL"], ["Excel"])                # weights 3, 3, 1 = 7 points
    resume = word_file("Test Person", "Python every day. Excel reports for the finance team.")
    app_id = check_inbox([upload_message("Test Person", "Test Analyst", "cv.docx", resume)])["new"][0]
    local.scorer.table[app_id] = lambda: make_eval(app_id, 70, 0, ["Python", "", "Excel"])
    evaluate_new(local, only=[app_id])
    c = card(storage.app_by_id(app_id), local.scorer.table[app_id]())
    assert (c["must_met"], c["must_total"], c["nice_met"], c["nice_total"]) == (1, 2, 1, 1)
    assert (c["points_met"], c["points_total"], c["score"]) == (4, 7, 57)           # 3 + 1 of 7 = 57%
    api_card = client.get(f"/api/applications/{app_id}").json()["card"]
    assert (api_card["points_met"], api_card["points_total"], api_card["score"]) == (4, 7, 57)
    assert api_card["rank"] is None and "SQL" in api_card["reason"], "a missing must-have: not ranked, whatever the %"


def test_compare_gaps_are_answered_by_code():
    """A model once said a met nice-to-have was missing: 'missing' questions come from the table, 0 calls."""
    from scout.compare import gaps_answer
    t = {"candidates": [{"rank": 1, "name": "Riya", "app_id": "A-01", "requirements": [
            {"text": "SQL", "must": True, "verdict": "met", "quote": "wrote SQL"},
            {"text": "A/B testing", "must": False, "verdict": "met", "quote": "ran 14 A/B tests"}]},
        {"rank": 2, "name": "Sneha", "app_id": "A-03", "requirements": [
            {"text": "SQL", "must": True, "verdict": "met", "quote": "SQL queries"},
            {"text": "A/B testing", "must": False, "verdict": "not_met", "quote": None}]}]}
    out = gaps_answer("Which important requirements are the top candidates missing?", t)
    assert "Riya (A-01): nothing missing" in out and "A/B testing (nice-to-have: not met)" in out
    assert gaps_answer("Who should we interview first?", t) is None


def test_cards_carry_received_at(api):
    """The Overview's "+N today" counts applications by when Scout took them in, not since the API started."""
    from datetime import date
    client, _, _ = api
    screened(client)
    cards = client.get("/api/jobs/data_analyst/ranking").json()
    every = cards["ranked"] + cards["others"]
    assert every and all((c["received_at"] or "").startswith(date.today().isoformat()) for c in every)
