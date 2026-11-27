"""Response shapes for the profile, inbox, watcher, approvals, export, audit and Gmail endpoints."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from .models import Card, Factor, Point, Req


class Draft(BaseModel):
    id: str
    app_id: str
    name: str
    role: str
    kind: str
    to: str                     # masked: s***@example.com
    subject: str
    body: str
    status: str
    created: str = ""
    decided: str = ""
    result: str = ""


class StageEvent(BaseModel):
    id: int
    app_id: str
    from_stage: str | None
    to_stage: str
    reason: str | None
    actor: str
    at: str


class Note(BaseModel):
    id: int
    app_id: str
    author: str
    body: str
    at: str


class AuditRow(BaseModel):
    id: int
    at: str
    actor: str
    action: str
    entity: str
    detail: dict


class Candidate(BaseModel):
    id: str
    display_name: str
    masked_email: str


class Profile(BaseModel):
    card: Card
    requirements: list[Req]
    strengths: list[Point]
    gaps: list[Point]
    risk: Factor | None
    reward: Factor | None
    interview_questions: list[str]
    summary: str
    flags: list[str]
    stage: str
    history: list[StageEvent]
    notes: list[Note]
    emails: list[Draft]
    candidate: Candidate
    live: bool


class StageBody(BaseModel):
    to: str
    reason: str = ""


class NoteBody(BaseModel):
    body: str


class DraftKind(BaseModel):
    kind: Literal["invite", "reject", "resend"]


class Decision(BaseModel):
    result: str
    draft: Draft


class Erased(BaseModel):
    candidate: str
    applications: list[str]
    files: int
    store: str


class CompareBody(BaseModel):
    job_id: str
    question: str
    session_id: str | None = None


class CompareAnswer(BaseModel):
    answer: str
    session_id: str
    local: bool


class InboxCheck(BaseModel):
    source: Literal["gmail", "sample", "late"]


class InboxResult(BaseModel):
    at: str
    new: list[str]
    seen_before: int = 0
    skipped: list[str] = []
    evaluated: list[str] = []
    needs_human: dict[str, str] = {}
    errors: dict[str, str] = {}
    acks: dict[str, str] = {}
    resend_drafts: list[str] = []
    seconds: float = 0


class Uploaded(BaseModel):
    app_id: str
    screened: bool
    note: str = ""


class ScreenResult(BaseModel):
    evaluated: list[str]
    needs_human: dict[str, str]
    errors: dict[str, str]
    calls: int
    local_calls: int


class Event(BaseModel):
    at: str
    kind: str                   # check | new | evaluated | needs_human | error | draft
    app_id: str | None
    text: str


class WatcherState(BaseModel):
    live: bool
    every: float
    source: str                 # gmail (a read token exists) or late (the sample folder)
    last_check: str | None
    events: list[Event]


class WatcherBody(BaseModel):
    live: bool


class Exported(BaseModel):
    files: list[str]


class TokenStatus(BaseModel):
    scopes: list[str]
    expiry: str
    refresh: bool
    saved: datetime
    sign_in_again: datetime
    sending_allowed: bool


class Step(BaseModel):
    what: str
    url: str


class GmailStatus(BaseModel):
    credentials: bool
    read: TokenStatus | None
    send: TokenStatus | None
    account_masked: str | None
    steps: list[Step]


class ConnectBody(BaseModel):
    kind: Literal["read", "send"]
