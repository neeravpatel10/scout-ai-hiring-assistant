"""One application's profile and the actions on it: stage, notes, email drafts, the LaTeX profile, erase.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

from scout import pipeline, storage
from scout.auth import MANAGER_STAGES
from scout.guardrails import create_draft, redact_contacts

from .. import state
from .auth import audit, recruiter, signed_in
from ..convert import draft_out, need_app, profile
from ..models_ops import Draft, DraftKind, Erased, NoteBody, Profile, StageBody

router = APIRouter(tags=["applications"])


class Stages(BaseModel):
    stages: list[str]               # the board's columns, in order
    reject_reasons: list[str]       # rejected needs one of these (or "other: ..."); withdrawn needs any reason
    manager_stages: list[str]       # a hiring manager may move only among these
    need_reason: list[str]


@router.get("/stages")
def stages() -> Stages:
    """What the pipeline board needs to draw its columns and check a drop before calling POST .../stage."""
    return Stages(stages=pipeline.STAGES, reject_reasons=pipeline.REJECT_REASONS, manager_stages=list(MANAGER_STAGES),
                  need_reason=["rejected", "withdrawn"])


@router.get("/applications/{app_id}")
def get_profile(app_id: str) -> Profile:
    return profile(app_id)


@router.post("/applications/{app_id}/stage")
def move(app_id: str, body: StageBody, user: dict = Depends(signed_in)) -> Profile:
    """rejected / withdrawn need a reason (pipeline.REJECT_REASONS for rejected, or 'other: ...'): else 422."""
    need_app(app_id)
    if user["role"] != "recruiter" and (body.to not in MANAGER_STAGES or pipeline.stage(app_id) not in MANAGER_STAGES):
        raise HTTPException(403, f"Hiring managers can't move stages outside {', '.join(MANAGER_STAGES)}.")
    pipeline.move(app_id, body.to, actor=user["username"], reason=body.reason)
    return profile(app_id)


@router.post("/applications/{app_id}/notes")
def add_note(app_id: str, body: NoteBody, user: dict = Depends(signed_in)) -> Profile:
    """Contact details in the note are removed before it is saved."""
    need_app(app_id)
    pipeline.add_note(app_id, body.body, author=user["username"])
    return profile(app_id)


@router.post("/applications/{app_id}/drafts")
def draft(app_id: str, body: DraftKind, user: dict = Depends(recruiter("draft emails"))) -> Draft:
    """A pending email from a template; it waits in Approvals. The same pending draft comes back, never a second."""
    need_app(app_id)
    d = create_draft(app_id, body.kind)
    audit(user, "email_drafted", f"draft:{d['id']}", {"app": app_id})
    return draft_out(d)


@router.get("/applications/{app_id}/profile.tex", response_class=PlainTextResponse,
            responses={200: {"content": {"text/plain": {"schema": {"type": "string"}}}}})
def latex(app_id: str) -> PlainTextResponse:
    """The LaTeX profile (1 model call the first time, local if the application is live; then cached)."""
    from scout.builder import profile_tex
    app = need_app(app_id)
    tex, _ = profile_tex(state.llm(state.is_live(app)), app)
    return PlainTextResponse(redact_contacts(tex), headers={
        "Content-Disposition": f'attachment; filename="{app_id}_profile.tex"'})


@router.delete("/candidates/{candidate_id}")
def erase(candidate_id: str, user: dict = Depends(recruiter("erase candidates"))) -> Erased:
    """Delete a person everywhere (rows, files, exports, vectors); the audit log keeps one row with ids only."""
    if not storage.get_candidate(candidate_id):
        raise HTTPException(404, f"no candidate {candidate_id}")
    state.SESSIONS.clear()          # compare chats hold evaluations in memory: drop them with the person
    out = pipeline.erase_candidate(candidate_id, actor=user["username"])
    return Erased(**out)
