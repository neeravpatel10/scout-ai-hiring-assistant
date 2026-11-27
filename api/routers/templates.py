"""Settings -> Email templates (recruiter only): read, edit, preview and reset the invite / reject / resend / ack
templates (workspace/templates/<kind>.txt). Unknown placeholders are refused; the ack keeps its privacy notice.
A pending draft made from the OLD text no longer matches its template: approving it is refused (draft it again)."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from scout import guardrails as G
from scout.jobs import load_jobs

from .auth import audit, recruiter

router = APIRouter(tags=["templates"], dependencies=[Depends(recruiter("edit email templates"))])


class Placeholder(BaseModel):
    name: str                   # as written in a template: {name}
    means: str


class Template(BaseModel):
    kind: str
    subject: str
    body: str
    default_subject: str
    default_body: str
    is_default: bool
    must_keep: list[str]        # text that has to stay in this template ([] except for the ack)
    pending_drafts: int         # drafts of this kind still waiting: saving changes makes them unsendable
    placeholders: list[Placeholder]


class TemplateBody(BaseModel):
    subject: str
    body: str


class Preview(BaseModel):
    subject: str
    body: str


def one(kind: str) -> Template:
    subject, body = G.template(kind)
    d_subject, d_body = G.DEFAULT_TEMPLATES[kind]
    pending = sum(d["kind"] == kind and d["status"] == "pending" for d in G.load_drafts())
    return Template(kind=kind, subject=subject, body=body, default_subject=d_subject, default_body=d_body,
                    is_default=(subject, body) == (d_subject, d_body), pending_drafts=pending,
                    must_keep=list(G.ACK_MUST_KEEP) if kind == "ack" else [],
                    placeholders=[Placeholder(name="{" + k + "}", means=v) for k, v in G.PLACEHOLDERS.items()])


def known(kind: str) -> str:
    if kind not in G.KINDS:
        raise ValueError(f"unknown template {kind!r}: use one of {', '.join(G.KINDS)}")
    return kind


@router.get("/templates")
def templates() -> list[Template]:
    return [one(k) for k in G.KINDS]


@router.put("/templates/{kind}")
def save(kind: str, body: TemplateBody, user: dict = Depends(recruiter("edit email templates"))) -> Template:
    """422 with the reason: an unknown placeholder, broken braces, or an ack without WITHDRAW / the notice."""
    G.save_template(known(kind), body.subject, body.body)
    audit(user, "template_changed", f"template:{kind}")
    return one(kind)


@router.post("/templates/{kind}/preview")
def preview(kind: str, body: TemplateBody) -> Preview:
    """The unsaved text filled in for a sample candidate (checked the same way as a save; nothing is written)."""
    G.check_template(known(kind), body.subject, body.body)
    role = next((j.title for j in load_jobs()), "Data Analyst")
    fill = G.fill("Asha Rao (sample candidate)", role, "resume.doc")
    return Preview(subject=body.subject.format(**fill), body=body.body.format(**fill))


@router.post("/templates/{kind}/reset")
def reset(kind: str, user: dict = Depends(recruiter("edit email templates"))) -> Template:
    G.reset_template(known(kind))
    audit(user, "template_reset", f"template:{kind}")
    return one(kind)
