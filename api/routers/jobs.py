"""Jobs: the list, one job, add a job (draft -> a person edits -> confirm), close / reopen, ranking, funnel.
Nothing the model drafted is used before Confirm."""
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request

from scout import jobs as J, pipeline, storage
from scout.jobs import Job
from scout.scoring import rank

from .. import state
from .auth import audit, recruiter
from ..convert import need_job, to_card
from ..models import ConfirmBody, DraftResult, Flag, JobRow, Ranking

router = APIRouter(tags=["jobs"])
JD_TYPES = (".pdf", ".docx", ".txt", ".md")


def row(j: Job, counts: dict) -> JobRow:
    return JobRow(id=j.id, title=j.title, status=j.status, version=j.version, location=j.location,
                  workplace_type=j.workplace_type, must_count=len(j.must_haves), nice_count=len(j.nice_to_haves),
                  applicants=counts.get(j.id, 0), confirmed_at=j.confirmed_at)


@router.get("/jobs")
def list_jobs() -> list[JobRow]:
    counts: dict = {}
    for a in storage.load_index():
        counts[a["job_id"]] = counts.get(a["job_id"], 0) + 1
    return [row(j, counts) for j in J.all_jobs()]


@router.get("/jobs/{job_id}")
def one_job(job_id: str) -> Job:
    return need_job(job_id)


def jd_text(name: str, data: bytes) -> str:
    """The text of an uploaded JD: .txt/.md as is, .pdf/.docx through the resume reader."""
    if name.lower().endswith((".txt", ".md")):
        return data.decode("utf-8", "replace")
    from scout.reader import resume_text
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / Path(name).name
        path.write_bytes(data)
        return resume_text(path)


DRAFT_BODY = {"requestBody": {"required": True, "content": {
    "application/json": {"schema": {"type": "object", "required": ["text"],
                                      "properties": {"text": {"type": "string"}}}},
    "multipart/form-data": {"schema": {"type": "object", "required": ["file"],
                                       "properties": {"file": {"type": "string", "format": "binary"}}}}}}}


@router.post("/jobs/draft", openapi_extra=DRAFT_BODY)
async def draft(request: Request, user: dict = Depends(recruiter("add jobs"))) -> DraftResult:
    """JSON {text} or a multipart file (pdf / docx / txt / md). 1 model call (sample data: no person's text)."""
    if request.headers.get("content-type", "").startswith("multipart/"):
        file = (await request.form()).get("file")
        if file is None or not hasattr(file, "filename") or not file.filename.lower().endswith(JD_TYPES):
            raise HTTPException(422, f"upload the job description as one of {', '.join(JD_TYPES)}")
        from scout.reader import Unreadable
        try:
            text = jd_text(file.filename, await file.read())
        except Unreadable as error:          # a scanned PDF: say so, as the reader words it
            raise HTTPException(422, str(error)) from None
    else:
        try:
            text = str((await request.json()).get("text") or "")
        except Exception:
            raise HTTPException(422, "send JSON {\"text\": \"...\"} or a multipart file") from None
    from starlette.concurrency import run_in_threadpool
    d = await run_in_threadpool(J.draft_job, state.llm(False), text)     # ValueError (empty) -> 422
    return DraftResult(draft=d, flags=[Flag(**f) for f in J.check_draft(d, d.source_text)])


@router.post("/jobs/confirm")
def confirm(body: ConfirmBody, user: dict = Depends(recruiter("add or change jobs"))) -> Job:
    job = J.confirm_job(body.draft, confirmed_by=user["username"])     # no title / no must-have: ValueError -> 422
    audit(user, "job_confirmed", f"job:{job.id}", {"version": job.version})
    return job


@router.post("/jobs/{job_id}/close")
def close(job_id: str, user: dict = Depends(recruiter("close jobs"))) -> Job:
    need_job(job_id)
    J.close_job(job_id)
    audit(user, "job_closed", f"job:{job_id}")
    return need_job(job_id)


@router.post("/jobs/{job_id}/reopen")
def reopen(job_id: str, user: dict = Depends(recruiter("reopen jobs"))) -> Job:
    need_job(job_id)
    J.reopen_job(job_id)
    audit(user, "job_reopened", f"job:{job_id}")
    return need_job(job_id)


@router.get("/jobs/{job_id}/ranking")
def ranking(job_id: str) -> Ranking:
    need_job(job_id)
    ranked, others = rank(job_id)
    return Ranking(ranked=[to_card(c) for c in ranked], others=[to_card(c) for c in others])


@router.get("/jobs/{job_id}/funnel")
def funnel(job_id: str) -> dict[str, int]:
    need_job(job_id)
    return pipeline.funnel(job_id)
