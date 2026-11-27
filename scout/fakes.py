"""Deterministic stand-ins for the models (SCOUT_MODEL=fake): the API and the e2e tests run with no model at all.
The sample applications get the real gemini-3.5-flash-lite evaluations saved in tests/fixtures/evaluations_measured.json
(realistic numbers); any other application gets a rule-based evaluation whose quotes are copied from its own text,
so the code's quote check passes. Both count as local models: no text leaves the machine."""
import hashlib
import json
import re
from types import SimpleNamespace
from typing import ClassVar

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda

from . import settings as S

MEASURED = S.ROOT / "tests" / "fixtures" / "evaluations_measured.json"
ANSWER = "Sample answer from the fake model (SCOUT_MODEL=fake): no model was called."


class FakeEmbed:
    """Bag-of-words vectors from hashed words: no network, but texts that share words are close."""
    scout_local = True
    calls = 0

    class models:
        @staticmethod
        def embed_content(model, contents, config=None):
            FakeEmbed.calls += 1

            def vec(t):
                v = [0.0] * 64
                for w in t.lower().split():
                    v[int(hashlib.md5(w.strip(".,;:").encode()).hexdigest(), 16) % 64] += 1
                return v
            return SimpleNamespace(embeddings=[SimpleNamespace(values=vec(t)) for t in contents])


def _last(messages) -> str:
    m = messages[-1]
    return m[1] if isinstance(m, tuple) else m.content


def evaluation(app_id: str):
    """The measured evaluation for a sample application; otherwise: a requirement is met when its text (or a synonym)
    appears in the application, and the quote is exactly those words."""
    from .jobs import get_job
    from .scoring import Evaluation, Factor, Point, Verdict, model_text
    app = S.app_by_id(app_id)
    job = get_job(app["job_id"])
    measured = json.loads(MEASURED.read_text(encoding="utf-8")).get(app_id)
    if app.get("source") not in S.LIVE_SOURCES and measured and measured["role"] == job.title:
        return Evaluation(**{f: measured[f] for f in Evaluation.model_fields})
    text, verdicts = model_text(app_id), []
    for r in job.requirements:
        hit = next((m for t in [r.text, *r.synonyms] if (m := re.search(re.escape(t), text, re.I))), None)
        verdicts.append(Verdict(req_id=r.id, verdict="met" if hit else "not_met", evidence=hit.group(0) if hit else ""))
    met = [v for v in verdicts if v.verdict == "met"]
    gaps = [Point(text=f"No sign of {r.text}.", evidence="") for r, v in zip(job.requirements, verdicts) if v not in met]
    return Evaluation(
        app_id=app_id, name=app["name"], role=job.title, requirements=verdicts,
        model_overall=round(100 * len(met) / max(1, len(verdicts))), notice_days=None,
        summary=f"{app_id} shows {len(met)} of {len(verdicts)} requirements (fake model: the words were found).",
        strengths=[Point(text=f"Mentions {v.evidence}.", evidence=v.evidence) for v in met[:3]],
        gaps=gaps[:3] or [Point(text="Nothing missing by keyword.", evidence="")],
        risk=Factor(score=5, reason="fake model: not judged"), reward=Factor(score=len(met), reason="fake model: count met"),
        interview_questions=[f"Tell us about your work with {r.text}." for r in job.requirements][:3]
        + ["What did you build most recently?"] * max(0, 3 - len(job.requirements)))


def structured(schema, messages):
    from .builder import ResumeData
    from .jobs import JobSpec, parse_job
    from .scoring import Evaluation
    text = _last(messages)
    if schema is JobSpec:
        jd = re.sub(r"</?jd>", "", text).strip()
        return JobSpec(**parse_job("draft", jd).model_dump(include=set(JobSpec.model_fields)))
    app_id = re.search(r'<application id="([^"]+)">', text).group(1)
    ev = evaluation(app_id)
    if schema is Evaluation:
        return ev
    if schema is ResumeData:
        return ResumeData(name=ev.name, headline=ev.role, target_role=ev.role, experience=[], education=[],
                          skills=[v.evidence for v in ev.requirements if v.verdict == "met"])
    raise ValueError(f"the fake model has no answer for {schema.__name__}")


class FakeLLM(BaseChatModel):
    """A chat model: plain calls answer ANSWER (no tool calls, so an agent stops at once); with_structured_output
    returns the evaluation / resume data / job spec above."""
    scout_local: ClassVar[bool] = True
    model: str = "fake"

    @property
    def _llm_type(self) -> str:
        return "scout-fake"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        return ChatResult(generations=[ChatGeneration(message=AIMessage(ANSWER))])

    def bind_tools(self, tools, **kwargs):
        return self

    def with_structured_output(self, schema, **kwargs):
        return RunnableLambda(lambda messages: structured(schema, messages))


def seed() -> dict:
    """Take in the sample mailbox and evaluate it with the fake model (the measured evaluations). 0 model calls."""
    from .intake import check_inbox, local_messages
    from .scoring import evaluate_new
    got = check_inbox(local_messages(S.DATA / "mailbox"))
    return {"new": got["new"]} | evaluate_new(FakeLLM())
