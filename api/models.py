"""The API's request and response shapes. /openapi.json is built from these: the frontend's types come from it.
No model has a field for a full email address or phone number; the one address field (`to`, `masked_email`,
`account_masked`) is always masked first, and every JSON response is scanned again on the way out (main.py)."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from scout.jobs import JobDraft


class Settings(BaseModel):
    company: str
    model: str
    live_model: str
    send_mode: str
    blind: bool
    poll_seconds: float
    tag: str
    recruiter: str


class SendMode(BaseModel):
    mode: Literal["outbox", "gmail"]


class JobRow(BaseModel):
    id: str
    title: str
    status: str
    version: int
    location: str
    workplace_type: str
    must_count: int
    nice_count: int
    applicants: int
    confirmed_at: str


class Flag(BaseModel):
    req_id: str | None
    level: str
    message: str


class DraftResult(BaseModel):
    draft: JobDraft
    flags: list[Flag]


class ConfirmBody(BaseModel):
    draft: JobDraft


class Req(BaseModel):
    id: str
    text: str
    must: bool
    weight: int
    verdict: str
    evidence: str
    source: str
    checked: bool
    verified: bool


class Factor(BaseModel):
    score: int
    reason: str


class Point(BaseModel):
    text: str
    evidence: str


class Card(BaseModel):
    app_id: str
    name: str
    job_id: str
    role: str
    applied: str
    received_at: str | None = None   # when Scout took it in (local ISO time); None for older records
    source: str
    rank: int | None
    reason: str | None          # why not ranked (None when ranked)
    score: int | None           # the code score (Scout's own)
    model_overall: int | None   # the model's own 0-100, for comparison only
    must: list[Req]
    risk: int | None
    reward: int | None
    notice_days: int | None
    evidence_strength: int
    flags: list[str]
    stale: bool
    stage: str
    live: bool
    # the Match % (= score) explained: requirements met WITH a checked quote, and their points (weights)
    must_met: int = 0
    must_total: int = 0
    nice_met: int = 0
    nice_total: int = 0
    points_met: int = 0
    points_total: int = 0


class Ranking(BaseModel):
    ranked: list[Card]
    others: list[Card]
