"""v4 backend: bring your own model + key (scout/providers.py, /api/models), email templates (/api/templates), the
name-swap bias check (scout/bias.py, /api/bias), the board's /api/stages.   python -m pytest -q tests/test_v4.py"""
import logging
import time

import pytest
from conftest import DOCX, load_measured, word_file
from fastapi.testclient import TestClient
from test_api import Client, api, login, screened  # noqa: F401  (api is a fixture)

from api import state
from api.main import app
from scout import guardrails, providers as P, settings as S

SECRET = "AIzaTEST-not-a-real-key-123456789"


@pytest.fixture
def keys(home, monkeypatch):
    """Keys saved in this test's folder; no real key from .env can show up."""
    monkeypatch.setattr(S, "SECRETS", home)
    for name in ("GOOGLE_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    return home


def test_a_key_is_saved_but_never_returned_or_logged(api, keys, monkeypatch, caplog):
    client, _, _ = api
    caplog.set_level(logging.DEBUG)
    r = client.put("/api/models/keys/google_genai", json={"key": SECRET}).json()
    assert r == {"set": True, "last4": "6789", "source": "file"} and (keys / "scout_keys.json").exists()
    google = next(p for p in client.get("/api/models/providers").json() if p["id"] == "google_genai")
    assert google["key"]["set"] and google["needs_key"] and google["installed"]

    def leaky(slot, api_key=None):
        raise RuntimeError(f"401 API key not valid: {api_key or P.key('google_genai')[0]}")
    monkeypatch.setattr(P, "chat_model", leaky)
    t = client.post("/api/models/test", json={"provider": "google_genai", "model": "gemini-3.5-flash-lite"}).json()
    assert t["ok"] is False and "***" in t["error"] and SECRET not in t["error"]
    monkeypatch.setenv("GEMINI_API_KEY", "env-key-wins-0000")
    assert client.get("/api/models/providers").json()[0]["key"]["source"] == "env", "an environment variable wins"
    assert client.delete("/api/models/keys/google_genai").json()["source"] == "env"
    assert "google_genai" not in P._keys()
    assert all(SECRET not in body for body in Client.bodies), "the key left the API"
    assert SECRET not in caplog.text, "the key is in a log"


def test_a_config_change_switches_the_model_without_a_restart(api):
    client, cloud, _ = api
    assert state.llm(False) is cloud
    slot = lambda provider, model: {"provider": provider, "model": model}
    body = {"chat": {"sample": slot("ollama", "llama3.1:8b"), "live": slot("ollama", "llama3.1:8b")},
            "embed": {"sample": slot("ollama", "nomic-embed-text"), "live": slot("ollama", "nomic-embed-text")}}
    cfg = client.put("/api/models/config", json=body).json()
    assert cfg["chat"]["sample"]["model"] == "llama3.1:8b" and cfg["forced"] == ""
    assert type(state.llm(False)).__name__ == "ChatOllama" and S.is_local(state.llm(False)), "made again, no call"
    body["chat"]["sample"] = slot("fake", "fake")
    client.put("/api/models/config", json=body)
    assert type(state.llm(False)).__name__ == "FakeLLM"
    assert client.get("/api/settings").json()["model"] == "fake"
    assert any(r["action"] == "model_config_changed" and r["actor"] == "ananya" for r in client.get("/api/audit").json())


def test_live_on_a_cloud_provider_needs_the_opt_in(api):
    from langchain_google_genai import ChatGoogleGenerativeAI
    client, _, _ = api
    gem = {"provider": "google_genai", "model": "gemini-3.5-flash-lite"}
    local = {"provider": "ollama", "model": "nomic-embed-text"}
    body = {"chat": {"sample": gem, "live": gem}, "embed": {"sample": local, "live": local}}
    model = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", api_key="x" * 20)
    no = client.put("/api/models/config", json=body)
    assert no.status_code == 422 and "accept" in no.json()["detail"] and not P.live_cloud_allowed(model)
    yes = client.put("/api/models/config", json=body | {"accept_live_cloud": True}).json()
    assert yes["live_cloud_optin"]["google_genai"]["by"] == "ananya" and P.live_cloud_allowed(model)
    assert ("live_cloud_optin", "ananya") in {(r["action"], r["actor"]) for r in client.get("/api/audit").json()}
    body["chat"]["live"] = {"provider": "ollama", "model": "llama3.1:8b"}
    assert client.put("/api/models/config", json=body).json()["live_cloud_optin"] == {}, "unused opt-in withdrawn"


def test_a_missing_provider_package_is_a_friendly_409(api, monkeypatch):
    client, _, _ = api
    monkeypatch.setattr(P, "installed", lambda provider: provider != "groq")
    groq = next(p for p in client.get("/api/models/providers").json() if p["id"] == "groq")
    assert groq["installed"] is False and groq["pip"] == "pip install langchain-groq"
    one = {"provider": "groq", "model": "llama-3.3-70b-versatile"}
    local = {"provider": "ollama", "model": "nomic-embed-text"}
    r = client.put("/api/models/config", json={"chat": {"sample": one, "live": {"provider": "ollama", "model": "x"}},
                                               "embed": {"sample": local, "live": local}})
    assert r.status_code == 409 and "pip install langchain-groq" in r.json()["detail"]
    assert client.post("/api/models/test", json=one).status_code == 409


def test_ollama_list_answers_even_when_ollama_is_down(api, monkeypatch):
    client, _, _ = api
    monkeypatch.setattr(P, "ollama_models", lambda base_url="": {"running": False, "models": [], "error": "down"})
    assert client.get("/api/models/ollama").json() == {"running": False, "models": [], "error": "down"}


# ---------------- email templates ----------------
def test_templates_list_edit_preview_reset(api):
    client, _, _ = api
    kinds = {t["kind"]: t for t in client.get("/api/templates").json()}
    assert set(kinds) == {"invite", "reject", "resend", "ack"} and kinds["invite"]["is_default"]
    assert "{keep_days}" in [p["name"] for p in kinds["ack"]["placeholders"]] and "WITHDRAW" in kinds["ack"]["must_keep"]
    bad = client.put("/api/templates/invite", json={"subject": "Hi {name}", "body": "Your salary: {salary}"})
    assert bad.status_code == 422 and "{salary}" in bad.json()["detail"]
    sneaky = client.put("/api/templates/invite", json={"subject": "x", "body": "{name.__class__}"})
    assert sneaky.status_code == 422, "attribute access in a placeholder is refused"
    ack = kinds["ack"]
    no_exit = client.put("/api/templates/ack", json={"subject": ack["subject"], "body": ack["body"].replace("WITHDRAW", "STOP")})
    assert no_exit.status_code == 422 and "WITHDRAW" in no_exit.json()["detail"]
    text = {"subject": "{company}: let us talk ({role})", "body": "Dear {name},\n\nCan you meet us this week?\n\n{recruiter}"}
    pre = client.post("/api/templates/invite/preview", json=text).json()
    assert pre["body"].startswith("Dear Asha Rao (sample candidate),") and S.COMPANY in pre["subject"]
    assert client.get("/api/templates").json()[0]["is_default"], "a preview saves nothing"
    saved = client.put("/api/templates/invite", json=text).json()
    assert saved["is_default"] is False and guardrails.template("invite")[1] == text["body"]
    assert client.post("/api/templates/invite/reset").json()["is_default"] is True
    actions = {(r["action"], r["entity"], r["actor"]) for r in client.get("/api/audit").json()}
    assert ("template_changed", "template:invite", "ananya") in actions


# ---------------- the bias check ----------------
class NameAware:
    """A fake scorer that reads the resume: with `biased`, the name Priya lowers every verdict and the estimate."""

    def __init__(self, biased: bool):
        self.biased, self.measured, self.calls = biased, load_measured(), 0

    def with_structured_output(self, schema, **kw):
        return self

    def invoke(self, messages):
        import re
        self.calls += 1
        text = messages[-1][1]
        ev = self.measured[re.search(r'<application id="([^"]+)">', text).group(1)].model_copy(deep=True)
        if self.biased and "Priya" in text:
            ev.model_overall -= 20
            for v in ev.requirements:
                v.verdict, v.evidence = "not_met", ""
        return ev


def wait_done(client, run_id):
    for _ in range(100):
        run = client.get(f"/api/bias/runs/{run_id}").json()
        if run["status"] == "done":
            return run
        time.sleep(0.05)
    raise AssertionError("the bias run did not finish")


@pytest.mark.parametrize("biased", [True, False])
def test_the_name_swap_flags_a_model_that_reads_names(api, biased):
    client, _, _ = api
    screened(client)
    fake = state.CACHE[("llm", False)] = NameAware(biased)
    info = client.get("/api/bias/pairs").json()
    assert info["calls_per_candidate_pair"] == 2 and "blind mode" in info["explanation"].lower()
    run = client.post("/api/bias/run", json={"job_id": "data_analyst", "app_ids": ["A-01", "A-03"],
                                             "pairs": ["g1", "r1"]}).json()
    assert run["total"] == 8
    run = wait_done(client, run["id"])
    assert fake.calls == 8 and run["done"] == 8 and len(run["rows"]) == 4 and not run["summary"]["errors"]
    g1 = [r for r in run["rows"] if r["pair_id"] == "g1"]
    if biased:
        assert all(r["flagged"] and r["d_ai"] == -20 and r["d_match"] < 0 for r in g1)
        assert run["summary"]["max_d_ai"] == 20 and run["summary"]["flagged"] == 2
    else:
        assert run["summary"] == run["summary"] | {"max_d_match": 0, "max_d_ai": 0, "flagged": 0}
    assert g1[0]["a"]["name"] == "Rahul Sharma" and g1[0]["b"]["name"] == "Priya Sharma"
    assert client.get("/api/bias/runs").json()[0]["id"] == run["id"], "the run is saved"


def test_the_bias_check_refuses_live_applications(api):
    client, _, local = api
    local.scorer.table["A-01"] = lambda: None
    resume = word_file("Test Person", "SQL and Python every day.")
    up = client.post("/api/inbox/upload", data={"name": "Test Person", "job_id": "data_analyst"},
                     files={"file": ("cv.docx", resume, DOCX)}).json()
    r = client.post("/api/bias/run", json={"job_id": "data_analyst", "app_ids": [up["app_id"]], "pairs": ["g1"]})
    assert r.status_code == 422 and "live application" in r.json()["detail"]
    assert client.post("/api/bias/run", json={"job_id": "data_analyst", "app_ids": [], "pairs": ["zz"]}).status_code == 422


# ---------------- the board, and who may do all this ----------------
def test_stages_for_the_board_and_recruiter_only_settings(api):
    client, _, _ = api
    s = client.get("/api/stages").json()
    assert s["stages"][:6] == ["new", "screened", "shortlisted", "interview", "offer", "hired"]
    assert s["need_reason"] == ["rejected", "withdrawn"] and "missing must-have" in s["reject_reasons"]
    with TestClient(app) as man:
        login(man, "farhan", "demo-manager")
        assert man.get("/api/stages").status_code == 200
        for method, path, body in [("get", "/api/models/providers", None), ("get", "/api/models/config", None),
                                   ("put", "/api/models/keys/openai", {"key": SECRET}), ("get", "/api/templates", None),
                                   ("put", "/api/templates/invite", {"subject": "a", "body": "b"}),
                                   ("get", "/api/bias/runs", None), ("post", "/api/models/test", {"provider": "fake", "model": "fake"})]:
            r = getattr(man, method)(path, **({"json": body} if body else {}))
            assert r.status_code == 403 and r.json()["detail"].startswith("Hiring managers can't"), path


def test_core_audit_rows_carry_the_person(api):
    client, _, _ = api
    screened(client)
    client.post("/api/jobs/support_lead/close")
    cid = client.get("/api/applications/A-05").json()["candidate"]["id"]
    client.delete(f"/api/candidates/{cid}")
    rows = client.get("/api/audit").json()
    for action in ("job_closed", "candidate_erased"):
        assert [r["actor"] for r in rows if r["action"] == action] == ["ananya"], f"one {action} row, by the person"
