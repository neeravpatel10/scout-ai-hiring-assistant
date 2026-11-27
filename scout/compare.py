"""The compare chat: questions about one job's candidates, answered from their SAVED evaluations only.
All the evaluations (no contact details) go into one system message, in the code ranking's order; each question
costs exactly 1 model call; long chats keep only the last turns. Stopping rules are in the prompt, and one is in code:
an application id that is not among these candidates is refused without calling the model."""
import json
import re

from . import settings as S
from .guardrails import redact_contacts
from .jobs import get_job
from .scoring import rank

KEEP_TURNS = 6          # question + answer pairs kept in the history (older ones are dropped, the system message stays)
NOT_IN = "not in the evaluations"


def evaluations_block(job_id: str) -> str:
    """The ranked and excluded candidates of one job as compact JSON lines, contact details redacted."""
    ranked, excluded = rank(job_id)
    rows = []
    for c in ranked + excluded:
        ev = c["ev"]
        row = {"app_id": c["app"]["id"], "name": c["app"]["name"], "rank": c.get("rank"), "excluded": c.get("reason")}
        if ev:
            row |= {"score": c["score"], "model_overall": ev.model_overall, "notice_days": ev.notice_days, "risk": ev.risk.model_dump(),
                    "reward": ev.reward.model_dump(), "summary": ev.summary,
                    "requirements": [{"text": r["text"], "must_have": r["must"], "verdict": r["verdict"],
                                      "quote": r["evidence"], "quote_checked": r["checked"]} for r in c["reqs"]],
                    "strengths": [p.model_dump() for p in c["strengths"]], "gaps": [p.model_dump() for p in c["gaps"]],
                    "interview_questions": ev.interview_questions, "flags": c["flags"]}
        rows.append(json.dumps(row, ensure_ascii=False))
    return redact_contacts("\n".join(rows))


def system_message(job_id: str) -> str:
    job = get_job(job_id)
    return f"""You help a recruiter compare the candidates for ONE job: {job.title}.
You know ONLY the evaluations below (one JSON line per candidate; "rank" is the code ranking, already checked against
the hiring rules; "score" is computed by code from the requirement verdicts: keep that order and never re-rank by your own judgement; "excluded" says why someone is not ranked).
Stopping rules:
- Answer only about these candidates and only from these evaluations. Quote the evidence for every claim.
- If a person is not in the list, or the evaluations don't say, answer exactly "{NOT_IN}" and stop.
- Never write phone numbers, email addresses or dates of birth. Never judge on age, gender, photo or college.
- Answer in at most 8 short lines.
EVALUATIONS:
{evaluations_block(job_id)}"""


class CompareChat:
    """One chat per job. ask() = 1 model call (0 when code can refuse first)."""

    def __init__(self, llm, job_id: str):
        """llm may be None. If ANY application of this job is live, the chat uses the local model (settings.pick_llm)."""
        self.job_id = job_id
        self.system = system_message(job_id)
        self.ids = set(re.findall(r'"app_id": "([^"]+)"', self.system))
        self.llm = S.pick_llm(llm, bool(S.live_ids(self.ids)))
        self.history: list[tuple[str, str]] = []

    def ask(self, question: str) -> str:
        unknown = [i for i in re.findall(r"\bA-\d{2,}\b", question) if i not in self.ids]
        if unknown:                                 # a code refusal: no model call for an id that isn't here
            answer = f"{unknown[0]} is {NOT_IN} for this job."
        else:
            S.assert_cloud_ok(self.ids, self.llm)   # the privacy guard: every candidate's evaluation is in the prompt
            reply = self.llm.invoke([("system", self.system), *self.history[-2 * KEEP_TURNS:], ("human", question)])
            answer = redact_contacts(reply.text if isinstance(reply.text, str) else reply.text())
        self.history += [("human", question), ("ai", answer)]
        return answer
