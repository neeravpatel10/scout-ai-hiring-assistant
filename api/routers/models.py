"""Settings -> Models (recruiter only): providers, the two slots (sample / live), API keys, test connection, the local
Ollama models. Keys are never returned: only {set, last4, source}. A config change takes effect at once."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from scout import providers as P, storage

from .. import state
from .auth import audit, recruiter

router = APIRouter(tags=["models"], dependencies=[Depends(recruiter("change model settings"))])


class KeyStatus(BaseModel):
    set: bool
    last4: str
    source: str                 # env (an environment variable, wins) | file (saved here) | "" (none)


class Provider(BaseModel):
    id: str
    label: str
    installed: bool
    pip: str                    # what to install when not installed
    needs_key: bool
    key: KeyStatus
    local: bool                 # may answer for live resumes without an opt-in
    base_url: bool              # accepts a custom base URL (OpenAI-compatible, Ollama)
    chat_models: list[str]      # suggestions; any model name the provider accepts works
    embed_models: list[str]


class Slot(BaseModel):
    provider: str
    model: str
    temperature: float = 0.0
    base_url: str | None = None
    rps: float | None = None    # requests per second (0.2 = the Gemini free tier's pace); None = no limit


class Pair(BaseModel):
    sample: Slot
    live: Slot


class OptIn(BaseModel):
    by: str
    at: str


class ModelConfig(BaseModel):
    chat: Pair
    embed: Pair
    live_cloud_optin: dict[str, OptIn] = {}
    forced: str = ""            # set when SCOUT_MODEL=fake overrides everything
    resumes_to_embed: int = 0   # texts the resume store embeds again after an embedding change (batched calls)


class ConfigBody(BaseModel):
    chat: Pair
    embed: Pair
    accept_live_cloud: bool = False   # "I accept that real applicants' resumes are sent to <provider>"


class KeyBody(BaseModel):
    key: str


class TestBody(BaseModel):
    provider: str
    model: str
    kind: Literal["chat", "embed"] = "chat"
    key: str | None = None      # test a key before saving it; None = the saved / environment key
    base_url: str | None = None


class TestResult(BaseModel):
    ok: bool
    latency_ms: int | None
    error: str


def config_out() -> ModelConfig:
    return ModelConfig(**P.config(), resumes_to_embed=len(storage.load_index()))


@router.get("/models/providers")
def providers() -> list[Provider]:
    return [Provider(id=k, label=p["label"], installed=P.installed(k), pip=p["pip"] and f"pip install {p['pip']}",
                     needs_key=bool(p["env"]), key=KeyStatus(**P.key_status(k)), local=p["local"],
                     base_url=bool(p.get("base_url")), chat_models=p["chat"], embed_models=p["embed"])
            for k, p in P.PROVIDERS.items()]


@router.get("/models/config")
def get_config() -> ModelConfig:
    return config_out()


def missing(error: P.ProviderMissing):
    return HTTPException(409, str(error))


@router.put("/models/config")
def put_config(body: ConfigBody, user: dict = Depends(recruiter("change model settings"))) -> ModelConfig:
    """422: a live slot on a cloud provider without the opt-in, or a bad choice. 409: the provider isn't installed."""
    try:
        _, added = P.save_config(body.model_dump(), user["username"], body.accept_live_cloud)
    except P.ProviderMissing as error:
        raise missing(error) from None
    state.forget_models()
    audit(user, "model_config_changed", "models:config")
    for provider in added:
        audit(user, "live_cloud_optin", f"models:{provider}")
    return config_out()


@router.put("/models/keys/{provider}")
def put_key(provider: str, body: KeyBody, user: dict = Depends(recruiter("change model settings"))) -> KeyStatus:
    try:
        P.save_key(provider, body.key)
    except P.ProviderMissing as error:
        raise missing(error) from None
    state.forget_models()
    audit(user, "api_key_saved", f"models:{provider}")
    return KeyStatus(**P.key_status(provider))


@router.delete("/models/keys/{provider}")
def delete_key(provider: str, user: dict = Depends(recruiter("change model settings"))) -> KeyStatus:
    if provider not in P.PROVIDERS:
        raise HTTPException(404, f"unknown provider {provider}")
    if P.delete_key(provider):
        audit(user, "api_key_deleted", f"models:{provider}")
    state.forget_models()
    return KeyStatus(**P.key_status(provider))


@router.post("/models/test")
def test(body: TestBody) -> TestResult:
    """One tiny call with no application text in it; the provider's error message comes back with the key removed."""
    try:
        P.need(body.provider)
        return TestResult(**P.test(body.provider, body.model, body.kind, body.key, body.base_url))
    except P.ProviderMissing as error:
        raise missing(error) from None


class OllamaModel(BaseModel):
    name: str
    size_gb: float


class OllamaList(BaseModel):
    running: bool
    models: list[OllamaModel]
    error: str


@router.get("/models/ollama")
def ollama() -> OllamaList:
    """{running, models: [{name, size_gb}], error}: the models pulled on this machine (http://127.0.0.1:11434)."""
    return OllamaList(**P.ollama_models())
