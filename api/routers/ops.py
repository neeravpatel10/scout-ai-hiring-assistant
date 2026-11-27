"""Settings, the compare chat, approvals, export and the audit log."""
import re
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from scout import export as E, pipeline, settings as S, storage
from scout.guardrails import approve, load_drafts, reject

from .. import state
from .auth import audit as record, recruiter
from ..convert import draft_out, need_job
from ..models import SendMode, Settings
from ..models_ops import AuditRow, CompareAnswer, CompareBody, CompareTable, Decision, Draft, Exported, TableBody

router = APIRouter(tags=["ops"])


@router.get("/settings")
def settings() -> Settings:
    from scout import providers
    cfg = providers.config()["chat"]
    name = lambda slot: "fake" if S.BACKEND == "fake" else slot["model"]
    return Settings(company=S.COMPANY, model=name(cfg["sample"]), live_model=name(cfg["live"]),
                    send_mode=S.SEND_MODE, blind=S.BLIND, poll_seconds=S.POLL_SECONDS, tag=S.TAG,
                    recruiter=S.RECRUITER)


@router.put("/settings/send-mode")
def send_mode(body: SendMode, user: dict = Depends(recruiter("change the send mode"))) -> Settings:
    """Process-wide until the API restarts (like the dashboard toggle). Default: SCOUT_SEND in .env, else outbox."""
    S.SEND_MODE = body.mode
    record(user, "send_mode_changed", f"settings:{body.mode}")
    return settings()


@router.post("/compare/table")
def compare_table(body: TableBody) -> CompareTable:
    """The side-by-side table, made by code (0 model calls): rank order, Match % and its breakdown, checked quotes."""
    from scout.compare import table
    need_job(body.job_id)
    return CompareTable(**table(body.job_id, body.app_ids))


@router.post("/compare")
def compare(body: CompareBody) -> CompareAnswer:
    """One chat per session_id (and job + candidate choice). Rank questions are answered by code; the rest by the
    model on the table only, every quoted span checked. Local model if ANY application of the job is live."""
    from scout.compare import CompareChat
    need_job(body.job_id)
    local = any(state.is_live(a) for a in storage.load_index() if a["job_id"] == body.job_id)
    sid = body.session_id if body.session_id in state.SESSIONS else uuid.uuid4().hex[:12]
    chat = state.SESSIONS.get(sid)
    if chat is None or (chat.job_id, chat.app_ids) != (body.job_id, body.app_ids):
        chat = state.SESSIONS[sid] = CompareChat(state.llm(local), body.job_id, body.app_ids)
    return CompareAnswer(**chat.answer(body.question), session_id=sid, local=local)


@router.get("/drafts")
def drafts(status: str = "pending") -> list[Draft]:
    """status=pending (default) or all. The recipient is masked."""
    return [draft_out(d) for d in load_drafts() if status == "all" or d["status"] == status]


def decided(draft_id: str, result: str) -> Decision:
    d = next((d for d in load_drafts() if d["id"] == draft_id), None)
    if d is None:
        raise HTTPException(404, f"no draft {draft_id}")
    return Decision(result=result, draft=draft_out(d))


@router.post("/drafts/{draft_id}/approve")
def approve_draft(draft_id: str, user: dict = Depends(recruiter("approve emails"))) -> Decision:
    """Deliver exactly this one email if every rule holds: the outbox always, Gmail too in gmail send mode."""
    decided(draft_id, "")                                                   # 404 first
    service = None
    if S.SEND_MODE == "gmail":
        try:
            service = state.gmail("send")
        except Exception:           # no send token: sample drafts still go to the outbox; a Gmail one says why
            service = None
    out = decided(draft_id, approve(draft_id, send_service=service))
    record(user, "email_approved", f"draft:{draft_id}", {"app": out.draft.app_id})
    return out


@router.post("/drafts/{draft_id}/reject")
def reject_draft(draft_id: str, user: dict = Depends(recruiter("reject emails"))) -> Decision:
    decided(draft_id, "")
    out = decided(draft_id, reject(draft_id))
    record(user, "email_rejected", f"draft:{draft_id}", {"app": out.draft.app_id})
    return out


@router.post("/export")
def export_all() -> Exported:
    """Write <job_id>_shortlist.csv and .md for every open job; download them from GET /export/<job_id>.csv|.md."""
    return Exported(files=[p.name for p in E.export_all()])


def exported(job_id: str, ext: str) -> FileResponse:
    path = S.EXPORTS / f"{job_id}_shortlist.{ext}"
    if not re.fullmatch(r"[\w-]+", job_id) or not path.is_file():         # an id, never a path
        raise HTTPException(404, f"no {ext} export for {job_id}: POST /api/export first")
    return FileResponse(path, filename=path.name, media_type="text/csv" if ext == "csv" else "text/markdown")


@router.get("/export/{job_id}.csv", response_class=FileResponse)
def export_csv(job_id: str):
    return exported(job_id, "csv")


@router.get("/export/{job_id}.md", response_class=FileResponse)
def export_md(job_id: str):
    return exported(job_id, "md")


@router.get("/audit")
def audit(limit: int = 200) -> list[AuditRow]:
    """Newest first: {id, at, actor, action, entity, detail}. Ids and numbers only, by construction."""
    return pipeline.audit_log(max(1, min(limit, 1000)))
