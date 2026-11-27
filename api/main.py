"""Scout's HTTP API, between the Python core (scout/) and the Next.js frontend (web/).

    uvicorn api.main:app --host 127.0.0.1 --port 8077      (from the project folder; start.ps1 / start.sh do it)
    http://127.0.0.1:8077/docs  the endpoints;  /openapi.json  the source of the frontend's types

Local only: binds 127.0.0.1 (port SCOUT_API_PORT, default 8077), CORS only for the web app on port 3000.
Every route except /api/health and /api/auth/* needs a login (cookie scout_session): 401 without, 403 for a role
that may not do it (routers/auth.py). Every JSON response passes through
redact_contacts on the way out: no email address or phone number can leave, whatever an endpoint returns."""
import re
import sys
from contextlib import asynccontextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import Depends, FastAPI, Request  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402

from scout.guardrails import redact_contacts  # noqa: E402

from . import state  # noqa: E402
from .routers import auth, bias, gmail, inbox, jobs, models, ops, people, templates  # noqa: E402

ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]     # people type either


ID_KEYS = {"id", "app_id", "job_id", "candidate_id", "session_id", "draft_id", "msg_id", "req_id"}
SAFE_ID = re.compile(r"[\w.:-]+")     # letters, digits, _ . : -  : no '@', no spaces, so it can't hold an email


def scrub(value, key: str = ""):
    """Every string in a JSON value, contact details replaced ('s***@x.com' masks don't match and stay).
    Id fields are left alone when they are plain ids: 'barista_1795766689382' is not a phone number."""
    if isinstance(value, str):
        if key in ID_KEYS and SAFE_ID.fullmatch(value):
            return value
        return redact_contacts(value)
    if isinstance(value, list):
        return [scrub(v, key) for v in value]
    if isinstance(value, dict):
        return {k: scrub(v, k) for k, v in value.items()}
    return value


class RedactedJSON(JSONResponse):
    def render(self, content) -> bytes:
        return super().render(scrub(content))


@asynccontextmanager
async def lifespan(app):
    yield
    state.stop()                    # the watcher thread ends with the server


app = FastAPI(title="Scout API", version="4.0", default_response_class=RedactedJSON, lifespan=lifespan)


@app.exception_handler(ValueError)
async def bad_value(request: Request, error: ValueError):
    return RedactedJSON({"detail": str(error)}, status_code=422)


@app.exception_handler(RequestValidationError)
async def bad_request(request: Request, error: RequestValidationError):
    parts = [f"{'.'.join(str(p) for p in e['loc'][1:]) or 'body'}: {e['msg']}" for e in error.errors()]
    return RedactedJSON({"detail": "; ".join(parts)}, status_code=422)


@app.middleware("http")
async def json_500(request: Request, call_next):
    """An unexpected error is JSON too, and (added before CORS) still carries the CORS headers the browser needs."""
    try:
        return await call_next(request)
    except Exception as error:      # noqa: BLE001 - one broken endpoint answers 500, the server keeps running
        return RedactedJSON({"detail": f"{error.__class__.__name__}: {str(error)[:300]}"}, status_code=500)


app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_methods=["*"], allow_headers=["*"])
for router in (jobs.router, inbox.router, people.router, ops.router, gmail.router, models.router, templates.router,
               bias.router):
    app.include_router(router, prefix="/api", dependencies=[Depends(auth.signed_in)])
app.include_router(auth.router, prefix="/api")


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}

