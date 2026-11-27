"""Where everything lives, which model answers, and the limits. Every other module imports from here.

Environment variables (all optional; put them in .env):
  GEMINI_API_KEY  the Gemini key (only ever read from the environment / .env)
  SCOUT_MODEL     gemini (default), ollama (local backup: llama3.1:8b + nomic-embed-text) or fake (no model at all)
  SCOUT_LIVE_MODEL ollama (default): real people's applications (Gmail, upload) only ever go to the local models;
                  gemini only by explicit choice (the guard is settings.assert_cloud_ok)
  SCOUT_HOME      the folder that holds workspace/ (default: the project folder)
  SCOUT_DATA      the seed data: jobs/, hiring_handbook.md, mailbox/, late/ (default: data/tiffin_trail)
  SCOUT_SECRETS   where credentials.json, token_read.json and token_send.json live (default: the project folder)
  SCOUT_SEND      outbox (default: write .eml files to workspace/outbox/) or gmail (really send after approval)
  SCOUT_POLL      seconds between Gmail checks for the watcher (default 20)
  SCOUT_TAG       the subject tag that marks an application (default [TT-APPLY])
  SCOUT_COMPANY   the hiring company's name, used in prompts and email templates (default Tiffin Trail)
  SCOUT_RECRUITER the person who approves emails (default Ananya)
  SCOUT_BLIND     1 (default): the model never sees the name, college or personal-details lines; 0 turns it off
  SCOUT_KEEP_DAYS how long live applications are kept, as told in the acknowledgement email (default 30)
"""
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
logging.getLogger("google_genai.models").setLevel(logging.ERROR)
logging.getLogger("pypdf").setLevel(logging.ERROR)       # broken PDFs are reported by the reader, not logged

DATA = Path(os.getenv("SCOUT_DATA", ROOT / "data" / "tiffin_trail"))
SECRETS = Path(os.getenv("SCOUT_SECRETS", ROOT))


def use_home(home) -> None:
    """Point every workspace path at <home>/workspace. Modules read these as settings.X at call time, so the tests
    (and a second workspace, like the answer key's) can switch with one call."""
    global WORK, APPS, INDEX, SEEN, EVALS, DRAFTS, OUTBOX, OUTPUT, EXPORTS, JOBS_FILE, TEMPLATES
    WORK = Path(home) / "workspace"
    APPS = WORK / "applications"        # each application: A-NN.md (the email) + A-NN_resume.pdf/.docx/...
    INDEX = WORK / "applications.json"  # id, name, job_id, role (the job title), applied, resume, source, msg_id
    SEEN = WORK / "seen.json"           # message ids already taken in (opaque ids, no personal data)
    EVALS = WORK / "evaluations.json"   # the evaluation cache: re-running costs 0 model calls
    DRAFTS = WORK / "drafts.json"       # emails waiting for approval, and what happened to each
    OUTBOX = WORK / "outbox"            # approved emails as .eml files (always: a record even when really sent)
    OUTPUT = WORK / "output"            # LaTeX profiles
    EXPORTS = WORK / "exports"          # shortlist CSV + Markdown
    JOBS_FILE = WORK / "jobs.json"      # jobs added, edited or closed in the app (the seed jobs stay in DATA/jobs)
    TEMPLATES = WORK / "templates"      # the email templates (<kind>.txt), editable; seeded from guardrails


use_home(os.getenv("SCOUT_HOME", ROOT))

BACKEND = os.getenv("SCOUT_MODEL", "gemini")      # gemini | ollama | fake (deterministic, no model at all)
LIVE_MODEL = os.getenv("SCOUT_LIVE_MODEL", "ollama")   # live resumes: ollama, or gemini only by explicit choice
NAMES = {"gemini": "gemini-3.5-flash-lite", "ollama": "llama3.1:8b", "fake": "fake"}
MODEL_NAME = NAMES.get(BACKEND, NAMES["gemini"])
LIVE_MODEL_NAME = "fake" if BACKEND == "fake" else NAMES.get(LIVE_MODEL, NAMES["ollama"])
LIVE_SOURCES = ("gmail", "upload")                 # a real person's application; "sample" (older workspaces: "local") = the sample data
NUM_CTX = 8192          # a resume + the job + the scorer prompt + the schema is ~3-4k tokens; Ollama's default is smaller
SEND_MODE = os.getenv("SCOUT_SEND", "outbox")
POLL_SECONDS = float(os.getenv("SCOUT_POLL", "20"))
TAG = os.getenv("SCOUT_TAG", "[TT-APPLY]")
COMPANY = os.getenv("SCOUT_COMPANY", "Tiffin Trail")
RECRUITER = os.getenv("SCOUT_RECRUITER", "Ananya")
BLIND = os.getenv("SCOUT_BLIND", "1") != "0"
KEEP_DAYS = int(os.getenv("SCOUT_KEEP_DAYS", "30"))
SEND_CAP = 10                       # at most 10 emails per session (one running CLI or dashboard process)

READ_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]   # intake + watcher: can never send or delete
SEND_SCOPES = ["https://www.googleapis.com/auth/gmail.send"]       # approved replies only: can never read mail


class CallCounter:
    """Counts chat-model calls, so every command can say what it cost."""
    calls = 0


def _counter():
    from langchain_core.callbacks import BaseCallbackHandler

    class Count(BaseCallbackHandler):
        def on_chat_model_start(self, serialized, messages, **kwargs):
            CallCounter.calls += 1
    return Count()


def make_llm(live: bool = False):
    """The chat model: Gemini by default, the local Llama with SCOUT_MODEL=ollama, a fake with SCOUT_MODEL=fake.
    live=True (a real person's application): the local Llama, unless SCOUT_LIVE_MODEL=gemini was chosen."""
    if BACKEND == "fake":
        from .fakes import FakeLLM
        return FakeLLM()
    if BACKEND == "ollama" or (live and LIVE_MODEL != "gemini"):
        from langchain_ollama import ChatOllama
        return ChatOllama(model="llama3.1:8b", temperature=0, num_ctx=NUM_CTX, callbacks=[_counter()],
                          client_kwargs={"timeout": 300})   # a hung Ollama becomes an error, not a request that never ends
    from langchain_core.rate_limiters import InMemoryRateLimiter
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", timeout=60, max_retries=2, callbacks=[_counter()],
                                  rate_limiter=InMemoryRateLimiter(requests_per_second=0.2))   # 12/min: under the free tier's 15


class OllamaEmbedClient:
    """The local backup for embeddings, with the same client.models.embed_content(...) shape as google-genai."""
    scout_local = True

    class _Models:
        def embed_content(self, model, contents, config=None):
            from types import SimpleNamespace
            from langchain_ollama import OllamaEmbeddings
            vecs = OllamaEmbeddings(model="nomic-embed-text").embed_documents(contents)
            return SimpleNamespace(embeddings=[SimpleNamespace(values=v) for v in vecs])
    models = _Models()


def embed_client(live: bool = False):
    """(client, embedding model name) for the handbook search and the resume store. live=True: local, like make_llm."""
    if BACKEND == "fake":
        from .fakes import FakeEmbed
        return FakeEmbed(), "fake"
    if BACKEND == "ollama" or (live and LIVE_MODEL != "gemini"):
        return OllamaEmbedClient(), "nomic-embed-text"
    from google import genai
    return genai.Client(), "gemini-embedding-001"


# ---------------- the privacy rule: a real person's text only ever goes to a local model ----------------
class PrivacyError(RuntimeError):
    """Raised before a live application's text would reach a cloud model."""


def is_local(model) -> bool:
    """Fail closed: local only if marked (scout_local = True: our fakes, the Ollama embedder) or a langchain_ollama
    model. Anything else, Gemini included, counts as cloud."""
    return bool(getattr(model, "scout_local", False)) or type(model).__module__.startswith("langchain_ollama")


def live_ids(app_ids) -> set[str]:
    """The ids among app_ids that are real people's applications. An id not in the index counts as live."""
    from . import storage
    src = {a["id"]: a.get("source") for a in storage.load_index()}
    return {i for i in app_ids if src.get(i, "gmail") in LIVE_SOURCES}


def any_live() -> bool:
    from . import storage
    return any(a.get("source") in LIVE_SOURCES for a in storage.load_index())


def assert_cloud_ok(app_ids, model=None) -> None:
    """The guard, called right before every model call that carries application text: raises PrivacyError if any of
    app_ids is live and the model is not local (unless SCOUT_LIVE_MODEL=gemini was chosen explicitly)."""
    if (model is not None and is_local(model)) or LIVE_MODEL == "gemini":
        return
    if live := live_ids(app_ids):
        raise PrivacyError(f"live application(s) {sorted(live)} may only go to a local model, not {type(model).__name__}")


def pick_llm(llm, live: bool):
    """The model for this text: the one given, except that live text never goes to a cloud model (-> the local one)."""
    if live and (llm is None or not is_local(llm)):
        return make_llm(live=True)
    return llm if llm is not None else make_llm()


def model_name(model) -> str:
    """The name saved as an evaluation's scored_by: the model's own name when it has one."""
    return str(getattr(model, "model", None) or MODEL_NAME).removeprefix("models/")


def app_by_id(app_id: str) -> dict | None:
    """One application from storage (imported here, when called: storage imports settings)."""
    from . import storage
    return next((a for a in storage.load_index() if a["id"] == app_id), None)
