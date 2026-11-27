"""The inbox: check now (Gmail / the sample mailbox / the late folder), upload a resume, screen what is new, and the
live watcher (a background thread in this process).  Live text (gmail, upload) only ever goes
to state.llm(live=True), the local model."""
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from scout import settings as S, storage, watcher
from scout.intake import check_inbox, local_messages, upload_message
from scout.scoring import evaluate_new, load_evaluations

from .. import state
from .auth import audit, recruiter
from ..convert import need_job
from ..models_ops import InboxCheck, InboxResult, ScreenResult, Uploaded, WatcherBody, WatcherState

router = APIRouter(tags=["inbox"])


def check(source: str) -> InboxResult:
    """One check. sample: take in the 18 sample emails (0 model calls; screen them with POST /screen).
    late / gmail: watcher.poll_once = take in + screen + index + 'please resend' drafts."""
    if source == "sample":
        got = check_inbox(local_messages(S.DATA / "mailbox"))
        result = InboxResult(at=f"{datetime.now():%H:%M:%S}", new=got["new"], seen_before=got["seen_before"],
                             skipped=got["skipped"], acks=got["acks"])
    else:
        live = source == "gmail"
        fetch = watcher.gmail_source(state.gmail("read")) if live else watcher.folder_source(S.DATA / "late")
        r = watcher.poll_once(fetch, state.llm(live), state.store())
        result = InboxResult(at=r["at"], new=r["new"], skipped=r["skipped"], evaluated=r["evaluated"],
                             needs_human=r["human"], errors=r["errors"], resend_drafts=r["drafts"], seconds=r["seconds"])
    state.record(result.model_dump())
    return result


@router.post("/inbox/check")
def inbox_check(body: InboxCheck, user: dict = Depends(recruiter("check the inbox"))) -> InboxResult:
    return check(body.source)


def screen(ids: list[str]) -> ScreenResult:
    """Evaluate these applications: live ones with the local model, sample ones with the default model.
    shortcut: calls = screened + errors (an error before the call, e.g. a missing job, counts too)."""
    live = {a["id"] for a in storage.load_index() if state.is_live(a)}
    out = ScreenResult(evaluated=[], needs_human={}, errors={}, calls=0, local_calls=0)
    for is_live, group in ((True, [i for i in ids if i in live]), (False, [i for i in ids if i not in live])):
        if not group:
            continue
        ev = evaluate_new(state.llm(is_live), only=group)
        out.evaluated += ev["done"]
        out.needs_human |= ev["human"]
        out.errors |= ev["errors"]
        n = len(ev["done"]) + len(ev["errors"])
        out.calls += n
        out.local_calls += n if is_live else 0
    return out


@router.post("/screen")
def screen_new(user: dict = Depends(recruiter("screen applications"))) -> ScreenResult:
    """Screen every application with no saved evaluation (1 model call each; saved ones cost 0)."""
    done = load_evaluations()
    return screen([a["id"] for a in storage.load_index() if a["id"] not in done])


@router.post("/inbox/upload")
def upload(file: UploadFile = File(...), name: str = Form(...), job_id: str = Form(...),
           user: dict = Depends(recruiter("upload resumes"))) -> Uploaded:
    """A resume (PDF or .docx) uploaded by the recruiter: taken in and screened on the local model (it is live)."""
    job = need_job(job_id)
    if not (file.filename or "").lower().endswith((".pdf", ".docx")) or not name.strip():
        raise HTTPException(422, "upload a PDF or Word .docx resume, with the candidate's name")
    got = check_inbox([upload_message(name.strip(), job.title, file.filename, file.file.read())])
    if not got["new"]:
        raise HTTPException(409, "this file was uploaded before" if got["seen_before"] else
                            (got["skipped"] or ["the job is not open"])[0])
    app_id = got["new"][0]
    audit(user, "resume_uploaded", f"app:{app_id}")
    r = screen([app_id])
    state.record({"new": [app_id], "evaluated": r.evaluated, "needs_human": r.needs_human, "errors": r.errors})
    note = r.needs_human.get(app_id) or r.errors.get(app_id) or ""
    return Uploaded(app_id=app_id, screened=app_id in r.evaluated, note=note)


def watcher_state() -> WatcherState:
    return WatcherState(live=state.is_watching(), every=S.POLL_SECONDS, source=state.watcher_source(),
                        last_check=state.WATCH["last_check"], events=state.FEED[:50])


@router.get("/watcher")
def get_watcher() -> WatcherState:
    return watcher_state()


@router.post("/watcher")
def set_watcher(body: WatcherBody, user: dict = Depends(recruiter("switch the watcher"))) -> WatcherState:
    """On: check every POLL_SECONDS (Gmail when a read token exists, else the sample late/ folder). Off: stop."""
    if body.live:
        state.start(lambda: check(state.watcher_source()))
    else:
        state.stop()
    return watcher_state()
