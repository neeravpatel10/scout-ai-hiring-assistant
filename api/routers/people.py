"""One application's profile and the actions on it: stage, notes, email drafts, the LaTeX profile, erase.
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse

from scout import pipeline, storage
from scout.guardrails import create_draft, redact_contacts

from .. import state
from ..convert import draft_out, need_app, profile
from ..models_ops import Draft, DraftKind, Erased, NoteBody, Profile, StageBody

router = APIRouter(tags=["applications"])


@router.get("/applications/{app_id}")
def get_profile(app_id: str) -> Profile:
    return profile(app_id)


@router.post("/applications/{app_id}/stage")
def move(app_id: str, body: StageBody) -> Profile:
    """rejected / withdrawn need a reason (pipeline.REJECT_REASONS for rejected, or 'other: ...'): else 422."""
    need_app(app_id)
    pipeline.move(app_id, body.to, reason=body.reason)
    return profile(app_id)


@router.post("/applications/{app_id}/notes")
def add_note(app_id: str, body: NoteBody) -> Profile:
    """Contact details in the note are removed before it is saved."""
    need_app(app_id)
    pipeline.add_note(app_id, body.body)
    return profile(app_id)


@router.post("/applications/{app_id}/drafts")
def draft(app_id: str, body: DraftKind) -> Draft:
    """A pending email from a template; it waits in Approvals. The same pending draft comes back, never a second."""
    need_app(app_id)
    return draft_out(create_draft(app_id, body.kind))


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
def erase(candidate_id: str) -> Erased:
    """Delete a person everywhere (rows, files, exports, vectors); the audit log keeps one row with ids only."""
    if not storage.get_candidate(candidate_id):
        raise HTTPException(404, f"no candidate {candidate_id}")
    state.SESSIONS.clear()          # compare chats hold evaluations in memory: drop them with the person
    return Erased(**pipeline.erase_candidate(candidate_id))
