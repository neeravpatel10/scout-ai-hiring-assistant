"""Bring your own model: which provider + model answers, per slot, with the user's own API key.

Two slots, each for chat and for embeddings:
    sample  the sample (synthetic) data: any provider
    live    real applicants' resumes: local providers only (Ollama), unless a person explicitly accepted that live
            resumes go to a cloud provider (stored with who and when, audited)
Models are made with LangChain's init_chat_model("<provider>:<model>") and init_embeddings(...), so any installed
LangChain provider package works. The provider packages are optional (requirements-providers.txt).
Config: workspace/model_config.json. Keys: SECRETS/scout_keys.json; an environment variable, if set, wins."""
import importlib.util
import json
import os
from datetime import datetime

from . import settings as S

PROVIDERS = {   # suggested models are examples: any model name the provider accepts can be typed in
    "google_genai": {"label": "Google Gemini", "package": "langchain_google_genai", "pip": "langchain-google-genai",
                     "env": ["GOOGLE_API_KEY", "GEMINI_API_KEY"], "local": False,
                     "chat": ["gemini-3.5-flash-lite", "gemini-3.5-flash"], "embed": ["gemini-embedding-001"]},
    "openai": {"label": "OpenAI (or any OpenAI-compatible URL, e.g. OpenRouter)", "package": "langchain_openai",
               "pip": "langchain-openai", "env": ["OPENAI_API_KEY"], "local": False, "base_url": True,
               "chat": ["gpt-5-mini", "gpt-5"], "embed": ["text-embedding-3-small"]},
    "anthropic": {"label": "Anthropic Claude", "package": "langchain_anthropic", "pip": "langchain-anthropic",
                  "env": ["ANTHROPIC_API_KEY"], "local": False,
                  "chat": ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"], "embed": []},
    "groq": {"label": "Groq", "package": "langchain_groq", "pip": "langchain-groq", "env": ["GROQ_API_KEY"],
             "local": False, "chat": ["llama-3.3-70b-versatile"], "embed": []},
    "mistralai": {"label": "Mistral AI", "package": "langchain_mistralai", "pip": "langchain-mistralai",
                  "env": ["MISTRAL_API_KEY"], "local": False, "chat": ["mistral-small-latest", "mistral-large-latest"],
                  "embed": ["mistral-embed"]},
    "ollama": {"label": "Ollama (local, on this machine)", "package": "langchain_ollama", "pip": "langchain-ollama",
               "env": [], "local": True, "base_url": True, "chat": ["llama3.1:8b"], "embed": ["nomic-embed-text"]},
    "fake": {"label": "Fake (no model at all: demos and tests)", "package": None, "pip": "", "env": [], "local": True,
             "chat": ["fake"], "embed": ["fake"]},
}
SLOT = {"provider": "", "model": "", "temperature": 0.0, "base_url": None, "rps": None}


class ProviderMissing(RuntimeError):
    """The provider's LangChain package is not installed: the message says what to pip install."""


def installed(provider: str) -> bool:
    p = PROVIDERS[provider]
    return p["package"] is None or importlib.util.find_spec(p["package"]) is not None


def need(provider: str) -> dict:
    if provider not in PROVIDERS:
        raise ValueError(f"unknown provider {provider!r}: use one of {', '.join(PROVIDERS)}")
    if not installed(provider):
        raise ProviderMissing(f"{PROVIDERS[provider]['label']} is not installed: pip install {PROVIDERS[provider]['pip']}")
    return PROVIDERS[provider]


# ---------------- keys ----------------
def _keys_path():
    return S.SECRETS / "scout_keys.json"


def _keys() -> dict:
    try:
        return json.loads(_keys_path().read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def key(provider: str) -> tuple[str, str]:
    """(the key, where it came from: "env" | "file" | ""). An environment variable wins over the saved file."""
    for name in PROVIDERS[provider]["env"]:
        if os.getenv(name):
            return os.environ[name], "env"
    saved = _keys().get(provider, "")
    return saved, "file" if saved else ""


def key_status(provider: str) -> dict:
    """Never the key itself: only whether one is set, its last 4 characters and its source."""
    value, source = key(provider)
    return {"set": bool(value), "last4": value[-4:] if len(value) >= 8 else "", "source": source}


def save_key(provider: str, value: str) -> None:
    need(provider)
    if not PROVIDERS[provider]["env"]:
        raise ValueError(f"{provider} needs no API key")
    if len(value.strip()) < 8:
        raise ValueError("that is too short to be an API key")
    keys = _keys() | {provider: value.strip()}
    S.SECRETS.mkdir(parents=True, exist_ok=True)
    _keys_path().write_text(json.dumps(keys), encoding="utf-8")
    try:
        os.chmod(_keys_path(), 0o600)        # owner only, where the OS allows it (Windows keeps its folder ACLs)
    except OSError:
        pass


def delete_key(provider: str) -> bool:
    keys = _keys()
    if keys.pop(provider, None) is None:
        return False
    _keys_path().write_text(json.dumps(keys), encoding="utf-8")
    return True


def hide(text: str, *secrets: str) -> str:
    """An error message with every key replaced (providers sometimes echo part of a bad key)."""
    for s in [*secrets, *_keys().values()]:
        if s and len(s) >= 8:
            text = text.replace(s, "***")
    return text


# ---------------- the config ----------------
def _slot(provider: str, model: str, rps=None) -> dict:
    return SLOT | {"provider": provider, "model": model, "rps": rps}


def defaults() -> dict:
    """What Scout did before this page existed: SCOUT_MODEL / SCOUT_LIVE_MODEL decide."""
    gem, llama = _slot("google_genai", "gemini-3.5-flash-lite", 0.2), _slot("ollama", "llama3.1:8b")
    gem_e, local_e = _slot("google_genai", "gemini-embedding-001"), _slot("ollama", "nomic-embed-text")
    sample, sample_e = (llama, local_e) if S.BACKEND == "ollama" else (gem, gem_e)
    live, live_e = (gem, gem_e) if S.LIVE_MODEL == "gemini" else (llama, local_e)
    optin = {"google_genai": {"by": "SCOUT_LIVE_MODEL=gemini", "at": ""}} if S.LIVE_MODEL == "gemini" else {}
    return {"chat": {"sample": sample, "live": live}, "embed": {"sample": sample_e, "live": live_e},
            "live_cloud_optin": optin}


def _config_path():
    return S.WORK / "model_config.json"


def config() -> dict:
    """The saved config over the defaults. SCOUT_MODEL=fake still forces the fake models (see `forced`)."""
    cfg = defaults()
    try:
        saved = json.loads(_config_path().read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        saved = {}
    for part in ("chat", "embed"):
        for slot in ("sample", "live"):
            cfg[part][slot] = cfg[part][slot] | saved.get(part, {}).get(slot, {})
    cfg["live_cloud_optin"] = saved.get("live_cloud_optin", cfg["live_cloud_optin"])
    cfg["forced"] = "SCOUT_MODEL=fake: every model is the fake one" if S.BACKEND == "fake" else ""
    return cfg


EMBEDDERS = ("google_genai", "openai", "mistralai", "ollama", "fake")      # providers init_embeddings supports here


def save_config(new: dict, by: str, accept_live_cloud: bool = False) -> tuple[dict, list[str]]:
    """Validate and save. A cloud provider in a live slot needs accept_live_cloud (or an earlier opt-in for that
    provider). Returns (the config, the providers newly opted in). ValueError / ProviderMissing on a bad choice."""
    optin, added = dict(config()["live_cloud_optin"]), []
    out = {"chat": {}, "embed": {}}
    for part in ("chat", "embed"):
        for slot in ("sample", "live"):
            s = SLOT | new[part][slot]
            p = need(s["provider"])
            if not str(s["model"]).strip():
                raise ValueError(f"{part} {slot}: choose a model")
            if part == "embed" and s["provider"] not in EMBEDDERS:
                raise ValueError(f"{p['label']} has no embedding models here: use one of {', '.join(EMBEDDERS)}")
            if slot == "live" and not p["local"] and s["provider"] not in optin:
                if not accept_live_cloud:
                    raise ValueError("live resumes stay on this machine unless you accept that real applicants' "
                                     f"resumes are sent to {p['label']}")
                optin[s["provider"]] = {"by": by, "at": datetime.now().isoformat(timespec="seconds")}
                added.append(s["provider"])
            out[part][slot] = s
    used = {out[part]["live"]["provider"] for part in ("chat", "embed")}
    out["live_cloud_optin"] = {k: v for k, v in optin.items() if k in used}      # an unused opt-in is withdrawn
    S.WORK.mkdir(parents=True, exist_ok=True)
    tmp = _config_path().with_suffix(".tmp")
    tmp.write_text(json.dumps(out, indent=1), encoding="utf-8")
    tmp.replace(_config_path())
    return config(), added


def live_cloud_allowed(model) -> bool:
    """True when this (cloud) model's provider was explicitly accepted for live resumes."""
    optin = config()["live_cloud_optin"]
    if provider := getattr(model, "scout_provider", None):
        return provider in optin
    module = type(model).__module__
    return any(PROVIDERS[p]["package"] and module.startswith(PROVIDERS[p]["package"]) for p in optin if p in PROVIDERS)


# ---------------- making the models ----------------
def chat_model(slot: dict, api_key: str | None = None):
    """A LangChain chat model for one slot: init_chat_model("<provider>:<model>", ...)."""
    provider, p = slot["provider"], need(slot["provider"])
    if provider == "fake":
        from .fakes import FakeLLM
        return FakeLLM()
    from langchain.chat_models import init_chat_model
    kw = {"temperature": slot.get("temperature", 0), "callbacks": [S._counter()]}
    if provider == "ollama":
        kw |= {"num_ctx": S.NUM_CTX, "client_kwargs": {"timeout": 300}}   # a hung Ollama becomes an error
    if provider == "google_genai":
        kw |= {"timeout": 60, "max_retries": 2}
    if slot.get("base_url") and p.get("base_url"):
        kw["base_url"] = slot["base_url"]
    if value := api_key or key(provider)[0]:
        kw["api_key"] = value
    if slot.get("rps"):
        from langchain_core.rate_limiters import InMemoryRateLimiter
        kw["rate_limiter"] = InMemoryRateLimiter(requests_per_second=float(slot["rps"]))
    return init_chat_model(f"{provider}:{slot['model']}", **kw)


class LCEmbed:
    """Any LangChain Embeddings with the client.models.embed_content(...) shape the resume store uses."""

    def __init__(self, embeddings, provider: str):
        self.lc, self.scout_provider, self.scout_local = embeddings, provider, PROVIDERS[provider]["local"]
        self.models = self

    def embed_content(self, model, contents, config=None):
        from types import SimpleNamespace
        query = (config or {}).get("task_type") == "RETRIEVAL_QUERY"
        vecs = [self.lc.embed_query(contents[0])] if query else self.lc.embed_documents(list(contents))
        return SimpleNamespace(embeddings=[SimpleNamespace(values=v) for v in vecs])


def embed_client(slot: dict, api_key: str | None = None):
    """(client, model name) for one embedding slot."""
    provider = slot["provider"]
    need(provider)
    if provider == "fake":
        from .fakes import FakeEmbed
        return FakeEmbed(), "fake"
    value = api_key or key(provider)[0]
    if provider == "google_genai":                # google-genai's own client: what the store has always used
        from google import genai
        return (genai.Client(api_key=value) if value else genai.Client()), slot["model"]
    from langchain.embeddings import init_embeddings
    kw = {"api_key": value} if value else {}
    if slot.get("base_url") and PROVIDERS[provider].get("base_url"):
        kw["base_url"] = slot["base_url"]
    return LCEmbed(init_embeddings(f"{provider}:{slot['model']}", **kw), provider), slot["model"]


def test(provider: str, model: str, kind: str = "chat", api_key: str | None = None, base_url: str | None = None) -> dict:
    """One tiny call (no application text): {ok, latency_ms, error}. The error never contains the key."""
    import time
    slot = SLOT | {"provider": provider, "model": model, "base_url": base_url}
    start = time.perf_counter()
    try:
        if kind == "embed":
            client, name = embed_client(slot, api_key)
            client.models.embed_content(model=name, contents=["ok"], config={"task_type": "RETRIEVAL_QUERY"})
        else:
            chat_model(slot, api_key).invoke("Reply with the single word OK.")
    except ProviderMissing:
        raise
    except Exception as error:      # the provider's own words (bad key, unknown model, quota), key removed
        return {"ok": False, "latency_ms": None, "error": hide(f"{error.__class__.__name__}: {error}", api_key or "")[:300]}
    return {"ok": True, "latency_ms": round(1000 * (time.perf_counter() - start)), "error": ""}


def ollama_models(base_url: str = "http://127.0.0.1:11434") -> dict:
    """The models Ollama has pulled on this machine: {running, models: [{name, size_gb}], error}."""
    import urllib.request
    try:
        with urllib.request.urlopen(f"{base_url.rstrip('/')}/api/tags", timeout=3) as r:
            tags = json.loads(r.read().decode("utf-8"))
    except Exception as error:      # not running, or not installed
        return {"running": False, "models": [], "error": f"Ollama is not answering at {base_url} ({error.__class__.__name__})"}
    return {"running": True, "error": "", "models": [{"name": m["name"], "size_gb": round(m.get("size", 0) / 1e9, 1)}
                                                     for m in tags.get("models", [])]}
