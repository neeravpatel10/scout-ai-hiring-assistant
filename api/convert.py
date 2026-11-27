"""Core dicts -> API models.: applicant-written text
through redact_contacts, addresses through mask. The application's `sender` (a full address) is never copied."""
from fastapi import HTTPException

from scout import pipeline, storage
from scout.guardrails import load_drafts, mask, redact_contacts
from scout.jobs import get_job
from scout.scoring import rank

BREAKDOWN = ("must_met", "must_total", "nice_met", "nice_total", "points_met", "points_total")

from . import state
from .models import Card, Factor, Point, Req
from .models_ops import Candidate, Draft, Profile


def clean(text) -> str:
    return redact_contacts(str(text or ""))


def masked(address: str) -> str:
    return mask(address) if address else "(no address)"


def to_card(c: dict) -> Card:
    app, ev = c["app"], c.get("ev")
    return Card(app_id=app["id"], name=clean(app["name"]), job_id=app["job_id"], role=app.get("role", ""),
                applied=app.get("applied", ""), received_at=app.get("received_at"), source=app.get("source", ""), rank=c.get("rank"),
                reason=clean(c["reason"]) if c.get("reason") else None, score=c.get("score"),
                model_overall=c.get("model_overall"), must=[Req(**r) for r in c.get("must", [])],
                risk=ev.risk.score if ev else None, reward=ev.reward.score if ev else None,
                notice_days=ev.notice_days if ev else None, evidence_strength=c.get("evidence_strength", 0),
                **{k: c.get(k, 0) for k in BREAKDOWN},
                flags=[clean(f) for f in c.get("flags", [])], stale=bool(c.get("stale")),
                stage=app.get("stage") or pipeline.stage(app["id"]), live=state.is_live(app))


def need_app(app_id: str) -> dict:
    if (app := storage.app_by_id(app_id)) is None:
        raise HTTPException(404, f"no application {app_id}")
    return app


def need_job(job_id: str):
    if (job := get_job(job_id)) is None:
        raise HTTPException(404, f"no job {job_id}")
    return job


def find_card(app: dict) -> dict:
    """The application's card from its job's ranking (so it carries rank / reason), as the Profile tab did."""
    ranked, others = rank(app["job_id"])
    return next(c for c in ranked + others if c["app"]["id"] == app["id"])


def draft_out(d: dict) -> Draft:
    return Draft(**{k: d.get(k, "") for k in Draft.model_fields} | {
        "to": masked(d.get("to", "")), "name": clean(d.get("name")), "subject": clean(d.get("subject")),
        "body": clean(d.get("body")), "result": clean(d.get("result"))})


def profile(app_id: str) -> Profile:
    app = need_app(app_id)
    c = find_card(app)
    ev = c.get("ev")
    who = pipeline.candidate_of(app_id)
    point = lambda p: Point(text=clean(p.text), evidence=clean(p.evidence))
    factor = lambda f: Factor(score=f.score, reason=clean(f.reason))
    return Profile(
        card=to_card(c), requirements=[Req(**r) for r in c.get("reqs", [])],
        strengths=[point(p) for p in c.get("strengths", [])], gaps=[point(p) for p in c.get("gaps", [])],
        risk=factor(ev.risk) if ev else None, reward=factor(ev.reward) if ev else None,
        interview_questions=[clean(q) for q in ev.interview_questions] if ev else [],
        summary=clean(ev.summary) if ev else "",
        flags=[clean(f) for f in c.get("flags", []) + ([c["reason"]] if c.get("reason") else [])],
        stage=pipeline.stage(app_id), history=pipeline.history(app_id),
        notes=[n | {"body": clean(n.get("body"))} for n in pipeline.notes(app_id)],
        emails=[draft_out(d) for d in load_drafts() if d["app_id"] == app_id],
        candidate=Candidate(id=who.get("id", ""), display_name=clean(who.get("display_name")),
                            masked_email=masked(who.get("email") or "")),
        live=state.is_live(app))
