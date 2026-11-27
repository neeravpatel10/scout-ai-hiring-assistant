"""The privacy rule: a live application (Gmail, upload) only ever reaches a LOCAL model. Recorders stand in for the
models and note which application ids each backend saw; the guard (settings.assert_cloud_ok) must refuse the rest."""
import re
from types import SimpleNamespace

import pytest
from conftest import DATA, FakeGmail
from langchain_core.messages import AIMessage
from test_offline import nine_kinds

from scout import intake, settings as S, storage
from scout.fakes import structured


class Recorder:
    """A model (chat + embeddings) that records the application ids it saw and answers like the fake model."""

    def __init__(self, local: bool):
        self.scout_local, self.seen, self.model = local, set(), "local-rec" if local else "cloud-rec"
        self.embedded = []                                           # every text sent for embedding
        self.models = SimpleNamespace(embed_content=self._embed)

    def _see(self, anything):
        self.seen |= set(re.findall(r'(?:application id=|"app_id": )"(A-\d+)"', str(anything)))

    def with_structured_output(self, schema, **kw):
        return SimpleNamespace(invoke=lambda m: self._see(m) or structured(schema, m))

    def invoke(self, messages):
        self._see(messages)
        return AIMessage("ok")

    def _embed(self, model, contents, config=None):
        self.embedded += contents
        return SimpleNamespace(embeddings=[SimpleNamespace(values=[1.0, float(len(t) % 7)]) for t in contents])


@pytest.fixture
def mixed(mailbox, monkeypatch):
    """18 sample applications (source local) + 2 live Gmail ones (A-19, A-20) + 1 upload (A-21); a cloud and a local
    recorder, and make_llm / embed_client patched so live=True gives the local one."""
    intake.check_inbox(intake.fetch_gmail(FakeGmail(nine_kinds()[:2])))
    intake.check_inbox([intake.upload_message("Uma Upload", "data analyst", "cv.docx",
                                              (DATA / "mailbox" / "A-05_resume.docx").read_bytes())])
    cloud, local = Recorder(False), Recorder(True)
    monkeypatch.setattr(S, "make_llm", lambda live=False: local if live else cloud)
    monkeypatch.setattr(S, "embed_client", lambda live=False: (local, "local-emb") if live else (cloud, "cloud-emb"))
    monkeypatch.setattr(S, "LIVE_MODEL", "ollama")
    return SimpleNamespace(cloud=cloud, local=local, live={"A-19", "A-20", "A-21"})


def test_guard(mixed):
    assert S.live_ids(["A-01", "A-19", "A-21", "A-99"]) == {"A-19", "A-21", "A-99"}, "an unknown id counts as live"
    S.assert_cloud_ok(["A-01", "A-02"], mixed.cloud)                 # sample data may go to the cloud
    S.assert_cloud_ok(["A-19"], mixed.local)                         # live data may go to a local model
    for ids in (["A-19"], ["A-01", "A-21"]):
        with pytest.raises(S.PrivacyError):
            S.assert_cloud_ok(ids, mixed.cloud)
    with pytest.raises(S.PrivacyError):
        S.assert_cloud_ok(["A-20"])                                  # no model named: refused
    S.LIVE_MODEL = "gemini"                                          # the explicit opt-in (restored by monkeypatch)
    S.assert_cloud_ok(["A-19"], mixed.cloud)


def test_is_local_fails_closed():
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_ollama import ChatOllama
    assert S.is_local(ChatOllama(model="llama3.1:8b")) and S.is_local(S.OllamaEmbedClient())
    assert not S.is_local(ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", google_api_key="x"))
    assert not S.is_local(object()) and not S.is_local(None)


def test_make_llm_live_is_local_llama(monkeypatch):
    monkeypatch.setattr(S, "BACKEND", "gemini")
    monkeypatch.setattr(S, "LIVE_MODEL", "ollama")
    llm = S.make_llm(live=True)
    assert S.is_local(llm) and llm.model == "llama3.1:8b" and llm.temperature == 0 and llm.num_ctx == S.NUM_CTX
    assert S.embed_client(live=True)[1] == "nomic-embed-text"


def test_scoring_sends_live_only_to_local(mixed):
    from scout.scoring import evaluate_application, evaluate_new
    r = evaluate_new(mixed.cloud)
    assert mixed.live <= set(r["done"]) | set(r["human"]), r
    assert not mixed.live & mixed.cloud.seen and mixed.cloud.seen, "the cloud model never saw a live application"
    assert mixed.local.seen <= mixed.live and set(r["done"]) & mixed.live <= mixed.local.seen
    assert storage.load_evaluations()["A-21"]["scored_by"] == "local-rec"
    with pytest.raises(S.PrivacyError):                              # calling the scorer directly is guarded too
        evaluate_application(mixed.cloud, S.app_by_id("A-21"))


def test_profile_and_compare_go_local(mixed):
    from scout.builder import profile_tex
    from scout.compare import CompareChat
    from scout.scoring import evaluate_new
    evaluate_new(mixed.cloud)
    mixed.cloud.seen.clear()
    profile_tex(mixed.cloud, S.app_by_id("A-21"))
    assert "A-21" in mixed.local.seen and not mixed.cloud.seen
    assert CompareChat(mixed.cloud, "data_analyst").llm is mixed.local, "a job with live applicants -> local"
    assert CompareChat(mixed.cloud, "backend_engineer").llm is mixed.cloud, "sample-only job may stay cloud"
    chat = CompareChat(mixed.local, "data_analyst")
    chat.llm = mixed.cloud                                           # a bug that swapped the model: the guard stops it
    with pytest.raises(S.PrivacyError):
        chat.ask("who is first?")


def test_store_moves_to_local_embedder(mixed):
    from scout.store import ResumeStore
    store = ResumeStore(mixed.cloud, "cloud-emb")
    added = store.add_new()
    assert store.embed_model == "local-emb" and store.col.name == "resumes_local-emb"
    assert len(added) == 21 and len(mixed.local.embedded) == 21 and not mixed.cloud.embedded,         "with live data present, every resume is embedded locally"
    assert ResumeStore().embed_model == "local-emb", "the default store picks the local embedder too"


def test_agent_goes_local(mixed):
    from scout.agent import build_scout, run_turn
    agent = build_scout(llm=mixed.cloud, search_tools=[])
    assert agent.scout_llm is mixed.local
    agent.scout_llm = mixed.cloud
    with pytest.raises(S.PrivacyError):
        run_turn(agent, "who applied?", "t", lambda a: {"type": "approve"})


def test_handbook_search_goes_local_with_live_data(mixed):
    """The agent writes handbook queries itself (it could include a live candidate's details): local embedder too."""
    from scout import agent as A
    A._cache.clear()
    A.build_scout(llm=mixed.cloud)
    search_handbook = next(t for k, t in A._cache.items() if k[0] == "search")[0]
    search_handbook.invoke({"query": "rules about notice period for A-19"})
    assert not mixed.cloud.embedded, "no handbook chunk or query went to the cloud embedder"
    assert "rules about notice period for A-19" in mixed.local.embedded


# ---------------- SCOUT_MODEL=fake: no model at all ----------------
@pytest.fixture
def fake(home, monkeypatch):
    monkeypatch.setattr(S, "BACKEND", "fake")
    return home


def test_fake_backend_is_local_and_seeds_measured_numbers(fake):
    from conftest import load_measured
    from scout import fakes
    from scout.scoring import load_evaluations, rank
    assert all(S.is_local(m) for m in (S.make_llm(), S.make_llm(live=True), S.embed_client()[0], S.embed_client(True)[0]))
    r = fakes.seed()
    assert len(r["new"]) == 18 and not r["errors"]
    measured, saved = load_measured(), load_evaluations()
    assert set(saved) == set(r["done"]) and all(saved[i] == measured[i] for i in saved), "the measured evaluations"
    top = {c["app"]["name"] for c in rank("data_analyst")[0][:3]}
    assert top == {"Sneha Kulkarni", "Fatima Sheikh", "Riya Menon"}, "the same ground truth as the measured run"
    assert S.make_llm().invoke("hi").text == fakes.ANSWER


def test_fake_live_upload_quotes_check(fake):
    from scout import fakes
    from scout.builder import profile_tex
    from scout.jobs import JobSpec, draft_job
    from scout.scoring import card, evaluate_new, load_evaluations
    fakes.seed()
    got = intake.check_inbox([intake.upload_message("Uma Upload", "data analyst", "cv.docx",
                                                    (DATA / "mailbox" / "A-05_resume.docx").read_bytes())])
    app_id = got["new"][0]
    assert evaluate_new(only=[app_id])["done"] == [app_id]
    c = card(S.app_by_id(app_id), load_evaluations()[app_id])
    assert c["bad_quotes"] == [] and any(r["verified"] for r in c["reqs"]), "rule-based quotes are real quotes"
    assert r"\section*{Skills}" in profile_tex(None, S.app_by_id(app_id))[0]
    jd = (DATA / "jobs" / "support_lead.md").read_text(encoding="utf-8")
    d = draft_job(S.make_llm(), jd)
    assert isinstance(d, JobSpec) and d.requirements and d.requirements[0].id == "r1"


def test_sample_is_not_live_and_poll_reports_acks(home):
    from scout.watcher import poll_once
    from scout.fakes import FakeLLM
    r = poll_once(lambda: intake.local_messages(DATA / "mailbox"), FakeLLM())
    assert len(r["new"]) == 18 and r["seen_before"] == 0 and r["acks"] == {}
    assert {a["source"] for a in storage.load_index()} == {"sample"} and not S.any_live()
    assert poll_once(lambda: intake.local_messages(DATA / "mailbox"), FakeLLM())["seen_before"] == 18
