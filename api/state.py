"""The API process's shared services, made once on first use and kept (like the dashboard's st.session_state).
Tests put fakes straight into CACHE: ("llm", live) -> chat model, ("gmail", kind) -> Gmail service, "store" -> store.
The watcher is a background thread in this process: start() / stop(); its events feed GET /watcher."""
import threading
from datetime import datetime

from scout import settings as S
from scout.guardrails import redact_contacts

CACHE: dict = {}
SESSIONS: dict = {}                 # compare chats: session_id -> CompareChat
FEED: list[dict] = []               # newest first: {at, kind, app_id, text}
WATCH = {"thread": None, "stop": threading.Event(), "last_check": None, "source": None}


def is_live(app: dict | None) -> bool:
    """A real person's application (Gmail, upload): its text only ever goes to a local model."""
    return bool(app) and app.get("source") in S.LIVE_SOURCES


def llm(live: bool = False):
    """The chat model for live (local only) or sample text. builder G's settings.make_llm(live=...) decides which."""
    if ("llm", live) not in CACHE:
        CACHE[("llm", live)] = S.make_llm(live=live)
    return CACHE[("llm", live)]


def store():
    """The resume store, or None when it can't be made (search is a nice-to-have, screening is not).
    ResumeStore() picks the embedder itself: the local one for every resume once any live application exists."""
    if "store" not in CACHE:
        try:
            from scout.store import ResumeStore
            CACHE["store"] = ResumeStore()
        except Exception:
            CACHE["store"] = None
    return CACHE["store"]


def gmail(kind: str):
    if ("gmail", kind) not in CACHE:
        from scout.intake import gmail_service
        CACHE[("gmail", kind)] = gmail_service(kind)
    return CACHE[("gmail", kind)]


def forget_models() -> None:
    """The model config changed: the next call makes its models again (no restart). Chats hold a model: dropped too."""
    for k in [k for k in CACHE if k == "store" or (isinstance(k, tuple) and k[0] == "llm")]:
        CACHE.pop(k, None)
    SESSIONS.clear()


def forget_gmail() -> None:
    """A new or removed token: the next Gmail call builds its service again from the files."""
    for key in [k for k in CACHE if isinstance(k, tuple) and k[0] == "gmail"] + ["gmail_address"]:
        CACHE.pop(key, None)


def record(r: dict) -> None:
    """One check (an InboxResult dict) into the feed, as one-line events, newest first."""
    at = r.get("at") or f"{datetime.now():%H:%M:%S}"
    WATCH["last_check"] = at
    events = [{"kind": "check", "app_id": None, "text": f"{len(r.get('new', []))} new"}]
    events += [{"kind": "new", "app_id": i, "text": "taken in"} for i in r.get("new", [])]
    events += [{"kind": "evaluated", "app_id": i, "text": "screened"} for i in r.get("evaluated", [])]
    events += [{"kind": "needs_human", "app_id": i, "text": why} for i, why in r.get("needs_human", {}).items()]
    events += [{"kind": "error", "app_id": i, "text": why} for i, why in r.get("errors", {}).items()]
    events += [{"kind": "draft", "app_id": None, "text": f"draft {d} waits in Approvals"} for d in r.get("resend_drafts", [])]
    FEED[:0] = [e | {"at": at, "text": redact_contacts(str(e["text"]))[:200]} for e in reversed(events)]
    del FEED[200:]


def watcher_source() -> str:
    """Gmail when a read token exists, else the sample late/ folder (the dashboard's default too)."""
    return "gmail" if (S.SECRETS / "token_read.json").exists() else "late"


def start(poll) -> None:
    """poll: one check (it records its own result). Runs every POLL_SECONDS until stop()."""
    if WATCH["thread"] and WATCH["thread"].is_alive():
        return
    WATCH["stop"] = stop_event = threading.Event()

    def loop():
        while not stop_event.is_set():
            try:
                poll()
            except Exception as error:      # Gmail down or no token: say so in the feed, keep watching
                record({"errors": {"watcher": f"{error.__class__.__name__}: {str(error)[:150]}"}})
            stop_event.wait(S.POLL_SECONDS)
    WATCH["thread"] = threading.Thread(target=loop, name="scout-watcher", daemon=True)
    WATCH["thread"].start()


def stop() -> None:
    WATCH["stop"].set()
    if WATCH["thread"]:
        WATCH["thread"].join(timeout=5)
    WATCH["thread"] = None


def is_watching() -> bool:
    return bool(WATCH["thread"] and WATCH["thread"].is_alive())
