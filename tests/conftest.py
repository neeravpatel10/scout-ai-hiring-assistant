"""Fakes for the offline tests: no network, no model, no Gmail login. Everything else is Scout's real code.
Each test gets its own empty workspace (settings.use_home), so your own workspace/ is never touched."""
import base64
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ["SCOUT_HOME"] = tempfile.mkdtemp(prefix="scout_test_")     # set before scout is imported
os.environ["SCOUT_SECRETS"] = os.environ["SCOUT_HOME"]                 # no real token can be picked up
os.environ["SCOUT_SEND"] = "outbox"
sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

from scout import guardrails, settings as S  # noqa: E402

DATA = ROOT / "data" / "tiffin_trail"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@pytest.fixture
def home(tmp_path):
    """A fresh, empty workspace for one test; the session's email counter starts at 0; blind mode on."""
    S.use_home(tmp_path)
    S.SEND_MODE, S.BLIND = "outbox", True
    guardrails._SESSION["sent"] = 0
    yield tmp_path


@pytest.fixture
def mailbox(home):
    """The 18 sample applications taken in from data/tiffin_trail/mailbox."""
    from scout.intake import check_inbox, local_messages
    assert len(check_inbox(local_messages(DATA / "mailbox"))["new"]) == 18
    return home


# ---------------- Gmail ----------------
def gmail_msg(mid, subject, body, attach=None, sender="Test Person <test.person@example.org>"):
    """A message as users().messages().get(format="full") returns it. attach: (file name, mimeType, bytes)."""
    parts = [{"mimeType": "text/plain", "body": {"data": base64.urlsafe_b64encode(body.encode()).decode()}}]
    files = {}
    if attach:
        name, mime, data = attach
        parts.append({"mimeType": mime, "filename": name, "body": {"attachmentId": f"att-{mid}"}})
        files[f"att-{mid}"] = data
    headers = [{"name": "Subject", "value": subject}, {"name": "From", "value": sender},
               {"name": "Date", "value": "Fri, 27 Nov 2026 09:30:00 +0530"}]
    return {"id": mid, "files": files, "raw": {"id": mid, "payload": {"headers": headers, "mimeType": "multipart/mixed",
                                                                      "parts": parts}}}


class FakeGmail:
    """The same users().messages().list/get/attachments().get/send(...).execute() chain the real client has.
    A careless server: list ignores the query and returns everything, so only Scout's code can filter.
    send() records the raw message instead of sending it."""

    def __init__(self, inbox=()):
        self.inbox, self.queries, self.gets, self.sent = list(inbox), [], [], []

    def users(self):
        return self

    def messages(self):
        return self

    def attachments(self):
        return self

    def list(self, userId, q, maxResults=100, **kw):
        self.queries.append(q)
        self._next = {"messages": [{"id": m["id"], "threadId": m["id"]} for m in self.inbox]}
        return self

    def get(self, userId, id, format=None, messageId=None, **kw):
        if messageId:                                                   # attachments().get(...)
            data = next(m["files"][id] for m in self.inbox if m["id"] == messageId)
            self._next = {"data": base64.urlsafe_b64encode(data).decode()}
        else:
            self.gets.append(id)
            self._next = next(m["raw"] for m in self.inbox if m["id"] == id)
        return self

    def send(self, userId, body):
        self.sent.append(body)
        self._next = {"id": f"sent-{len(self.sent)}", "labelIds": ["SENT"]}
        return self

    def execute(self):
        return self._next


def word_file(*lines) -> bytes:
    """A real .docx made in memory with python-docx."""
    import io
    from docx import Document
    doc, buf = Document(), io.BytesIO()
    for line in lines:
        doc.add_paragraph(line)
    doc.save(buf)
    return buf.getvalue()


from scout.fakes import FakeEmbed  # noqa: E402,F401  (moved to scout/fakes.py for SCOUT_MODEL=fake)


# ---------------- models ----------------
def make_eval(app_id, overall, notice, quotes, strengths=(), gaps=(), risk=3, reward=7, verdicts=None, source="work"):
    """An Evaluation for one application: quotes[i] is the evidence for the job's requirement i, in order
    ("" = not met; missing at the end = not met). verdicts: {req_id: "unclear"/...} overrides. strengths / gaps
    are (text, quote) pairs. overall becomes model_overall (the model's own number)."""
    from scout.jobs import get_job
    from scout.scoring import Evaluation, Factor, Point, Verdict
    app = S.app_by_id(app_id)
    assert app, f"{app_id} is not in the index"
    job = get_job(app["job_id"])
    quotes = list(quotes) + [""] * (len(job.requirements) - len(quotes))
    reqs = [Verdict(req_id=r.id, verdict=(verdicts or {}).get(r.id, "met" if q else "not_met"), evidence=q,
                    source=source if q else "other") for r, q in zip(job.requirements, quotes)]
    return Evaluation(
        app_id=app_id, name=app["name"], role=job.title, model_overall=overall, notice_days=notice, summary="A fit.",
        requirements=reqs, strengths=[Point(text=t, evidence=q) for t, q in strengths],
        gaps=[Point(text=t, evidence=q) for t, q in gaps], risk=Factor(score=risk, reason="r"),
        reward=Factor(score=reward, reason="w"), interview_questions=["Q1?", "Q2?", "Q3?"])


class ScriptedEvaluator:
    """Stands in for the chat model in evaluate_new: with_structured_output(Evaluation).invoke(messages) returns the
    scripted Evaluation for the application id it finds in the messages (or raises, if none is scripted).
    A local model for the privacy guard (no text leaves the test)."""
    scout_local = True

    def __init__(self, table: dict):
        self.table, self.calls = table, []

    def with_structured_output(self, schema, **kw):
        return self

    def invoke(self, messages):
        app_id = re.search(r'<application id="([^"]+)">', messages[-1][1]).group(1)
        self.calls.append(app_id)
        if app_id not in self.table:
            raise ValueError(f"no scripted evaluation for {app_id}")
        value = self.table[app_id]
        return value() if callable(value) else value.model_copy(deep=True)


class FakeChat:
    """A chat model for the compare chat: records every call, answers from a script."""
    scout_local = True

    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def invoke(self, messages):
        from langchain_core.messages import AIMessage
        self.calls.append(messages)
        return AIMessage(self.answers.pop(0) if self.answers else "ok")


def scripted_agent_model(*replies):
    """A scripted chat model for create_agent (tool calls included), with bind_tools that returns itself."""
    from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
    from typing import ClassVar

    class Scripted(GenericFakeChatModel):
        scout_local: ClassVar[bool] = True

        def bind_tools(self, tools, **kw):
            return self
    return Scripted(messages=iter(replies))


def load_measured():
    """Real evaluations from the live run (gemini-3.5-flash-lite), saved without contact details."""
    from scout.scoring import Evaluation
    raw = json.loads((ROOT / "tests" / "fixtures" / "evaluations_measured.json").read_text(encoding="utf-8"))
    return {k: Evaluation(**{f: v[f] for f in Evaluation.model_fields}) for k, v in raw.items()}
