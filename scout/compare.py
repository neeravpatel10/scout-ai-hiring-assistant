"""The compare: a side-by-side TABLE made by code (0 model calls), and a chat grounded on that table only.

    table(job_id, app_ids)  candidates in code-rank order: rank, Match % and its breakdown, notice, risk/reward, flags,
                            every requirement (must-haves first) with its verdict and its CHECKED quote, the ties
    CompareChat.answer(q)   "who is first / weakest / the ranking" -> answered by code from the table (0 calls);
                            anything else -> 1 model call on the table, then code checks every "quoted" span: a span
                            not in the table's quotes or the resumes becomes ⟨unverified: ...⟩
Why (measured 2026-11-27): the model put paraphrases in quote marks, re-ranked two candidates with the same score by
its own feeling, and called a nice-to-have "important". Code now owns the order, the labels and the quotes."""
import re

from . import settings as S
from .guardrails import redact_contacts
from .jobs import get_job
from .reader import found
from .scoring import model_text, rank

KEEP_TURNS = 6          # question + answer pairs kept in the history (older ones are dropped, the system message stays)
NOT_IN = "not in the evaluations"
ORDER_RULE = ("Ranked by Match % (higher first). Ties are broken by stronger must-have evidence (quotes from paid work "
              "count 3, projects 2, anything else 1), then the shorter notice period, then the application id. Anyone "
              "missing a must-have, or with an unclear or unchecked one, is not ranked, whatever the %.")


def _tie_reason(a: dict, b: dict) -> str:
    """Why `a` is ranked above `b` when both have the same Match % (the same keys rank() sorts by)."""
    if a["evidence_strength"] != b["evidence_strength"]:
        return f"stronger must-have evidence ({a['evidence_strength']} vs {b['evidence_strength']})"
    na, nb = a["notice_days"], b["notice_days"]
    if na != nb:
        return f"shorter notice ({'not stated' if na is None else f'{na} days'} vs {'not stated' if nb is None else f'{nb} days'})"
    return "the application id (everything else equal)"


def _row(c: dict, order: list) -> dict:
    ev, by_id = c["ev"], {r["id"]: r for r in c["reqs"]}
    reqs = [{"id": r.id, "text": r.text, "must": r.must, "weight": r.weight,
             "verdict": by_id[r.id]["verdict"] if r.id in by_id else "missing",
             "quote": by_id[r.id]["evidence"] if r.id in by_id and by_id[r.id]["checked"] else None,
             "verified": bool(by_id.get(r.id, {}).get("verified"))} for r in order]
    return {"app_id": c["app"]["id"], "name": redact_contacts(c["app"]["name"]), "rank": c.get("rank"),
            "reason": c.get("reason"), "match": c["score"], "points_met": c["points_met"],
            "points_total": c["points_total"], "must_met": c["must_met"], "must_total": c["must_total"],
            "nice_met": c["nice_met"], "nice_total": c["nice_total"], "evidence_strength": c["evidence_strength"],
            "notice_days": ev.notice_days if ev else None, "risk": ev.risk.score if ev else None,
            "reward": ev.reward.score if ev else None, "flags": [redact_contacts(f) for f in c["flags"]],
            "requirements": reqs}


def table(job_id: str, app_ids: list[str] | None = None) -> dict:
    """The comparison table (code only). app_ids None: the ranked candidates. Ranked ones first in rank order, then
    any chosen candidate who is not ranked (rank None, with the reason)."""
    job = get_job(job_id)
    if job is None:
        raise ValueError(f"no job {job_id}")
    ranked, others = rank(job_id)
    pick = (lambda c: True) if app_ids is None else (lambda c: c["app"]["id"] in app_ids)
    chosen = [c for c in ranked if pick(c)] + ([] if app_ids is None else [c for c in others if pick(c)])
    order = sorted(job.requirements, key=lambda r: not r.must)          # must-haves first, the job's order kept
    rows = [_row(c, order) for c in chosen]
    ties, by_match = [], {}
    for r in rows:
        if r["rank"] is not None:
            by_match.setdefault(r["match"], []).append(r)
    for match, group in by_match.items():
        if len(group) > 1:
            steps = [f"{a['name']} ({a['app_id']}) above {b['name']} ({b['app_id']}): {_tie_reason(a, b)}"
                     for a, b in zip(group, group[1:])]
            ties.append({"match": match, "app_ids": [r["app_id"] for r in group], "rule": "; ".join(steps)})
    return {"job_id": job.id, "title": job.title, "order_rule": ORDER_RULE,
            "requirements": [{"id": r.id, "text": r.text, "must": r.must, "weight": r.weight} for r in order],
            "candidates": rows, "ties": ties}


def _line(r: dict) -> str:
    head = (f"#{r['rank']}" if r["rank"] else "NOT RANKED") + f" {r['name']} ({r['app_id']})"
    if r["rank"] is None:
        head += f": {r['reason']}"
    head += (f". Match {r['match']}% = {r['points_met']} of {r['points_total']} points (must-haves {r['must_met']}/"
             f"{r['must_total']}, nice-to-haves {r['nice_met']}/{r['nice_total']}); notice "
             f"{'not stated' if r['notice_days'] is None else str(r['notice_days']) + ' days'}; risk {r['risk']}/10; "
             f"reward {r['reward']}/10; flags: {'; '.join(r['flags']) or 'none'}")
    reqs = [f"  - [{'MUST-HAVE' if q['must'] else 'NICE-TO-HAVE'}, weight {q['weight']}] {q['text']}: "
            f"{q['verdict'].replace('_', ' ')}, " + (f'quote "{q["quote"]}"' if q["quote"] else "no checked quote")
            for q in r["requirements"]]
    return "\n".join([head, *reqs])


def render(t: dict) -> str:
    ties = "\n".join(f"- {x['match']}%: {x['rule']}" for x in t["ties"]) or "- none"
    return redact_contacts("\n".join(_line(r) for r in t["candidates"]) + f"\nTIES (already broken by the rule):\n{ties}")


def system_message(job_id: str, app_ids: list[str] | None = None, t: dict | None = None) -> str:
    t = t or table(job_id, app_ids)
    return f"""You help {S.RECRUITER} compare the candidates for ONE job: {t['title']}.
You know ONLY the table below: answer only about these candidates and only from these evaluations.
Rules:
- The order is the table's rank (#1 is first). Never re-rank by your own judgement: "first", "best", "weakest" and
  "last" always follow the table's rank. {ORDER_RULE}
- Each requirement is a MUST-HAVE or a NICE-TO-HAVE exactly as labelled in [brackets]. Never call a nice-to-have
  required or important.
- Put text in "double quotes" ONLY when it is copied exactly from a quote in the table. Paraphrase without quote marks.
- If the table does not say, answer exactly "{NOT_IN}" and stop.
- Never write phone numbers, email addresses or dates of birth. Never judge on age, gender, photo or college.
- Keep it short: at most 6 lines.
TABLE:
{render(t)}"""


GROUP = r"(?!\s+(two|three|four|five|\d|candidates|ones|people|applicants))"     # "the top two": not ONE person
TOP = re.compile(rf"\b(first|best|top|strongest|highest)\b{GROUP}", re.I)
BOTTOM = re.compile(rf"\b(weakest|last|lowest|worst|bottom)\b{GROUP}", re.I)
WHO = re.compile(r"\b(who|which (candidate|one|person|applicant))\b", re.I)     # not "which requirements"
RANKING = re.compile(r"\b(ranking|rank order|ranked order|order of the candidates)\b", re.I)
QUOTED = re.compile(r'"([^"\n]{2,300})"|“([^”\n]{2,300})”')


def _why(r: dict) -> str:
    return (f"Match {r['match']}% ({r['points_met']} of {r['points_total']} points; must-haves {r['must_met']}/"
            f"{r['must_total']}, nice-to-haves {r['nice_met']}/{r['nice_total']})")


def rank_answer(question: str, t: dict) -> str | None:
    """A rank question answered from the table (0 calls), or None when the question is not one."""
    ranked = [r for r in t["candidates"] if r["rank"] is not None]
    if not ((WHO.search(question) and (TOP.search(question) or BOTTOM.search(question))) or RANKING.search(question)):
        return None
    if any(q["text"].lower() in question.lower() for q in t["requirements"]):
        return None                     # "who is best at SQL?" is about one requirement, not the overall rank
    if not ranked:
        return "Nobody is ranked for this job yet (see the not-ranked reasons in the table)."
    if RANKING.search(question) and not WHO.search(question):
        return "\n".join(f"#{r['rank']} {r['name']} ({r['app_id']}): {_why(r)}" for r in ranked)
    r = ranked[-1] if BOTTOM.search(question) and not TOP.search(question) else ranked[0]
    word = "last of the ranked candidates" if r is ranked[-1] and r is not ranked[0] else "first"
    text = f"{r['name']} ({r['app_id']}) is {word} (rank {r['rank']} of {len(ranked)}): {_why(r)}."
    tie = next((x for x in t["ties"] if r["app_id"] in x["app_ids"]), None)
    if tie:
        text += f" Same Match % as {', '.join(i for i in tie['app_ids'] if i != r['app_id'])}; tie broken by: {tie['rule']}."
    if unranked := len(t["candidates"]) - len(ranked):
        text += f" {unranked} more not ranked (a missing or unchecked must-have)."
    return text


GAPS = re.compile(r"\b(missing|miss|lacks?|lacking|gaps?|not met|(do|does)n'?t meet|(do|does) not meet|short of)\b", re.I)


def gaps_answer(question: str, t: dict) -> str | None:
    """'What are they missing?' answered from the table (0 calls): a model once said a met requirement was missing.
    A requirement counts as missing unless it is met WITH a checked quote."""
    if not GAPS.search(question) or not t["candidates"]:
        return None
    lines = []
    for r in t["candidates"]:
        gaps = [f"{q['text']} ({'must-have' if q['must'] else 'nice-to-have'}: "
                f"{'met, but the quote was not found' if q['verdict'] == 'met' else q['verdict'].replace('_', ' ')})"
                for q in r["requirements"] if not (q["verdict"] == "met" and q["quote"])]
        head = f"#{r['rank']}" if r["rank"] else "not ranked"
        lines.append(f"{head} {r['name']} ({r['app_id']}): " + ("; ".join(gaps) if gaps else "nothing missing"))
    return "\n".join(lines)


def check_quotes(answer: str, t: dict, texts: dict[str, str]) -> tuple[str, list[str]]:
    """Every "double-quoted" span must be in the table (a checked quote or a requirement) or in a candidate's
    resume text (reader.found: case, spacing and Markdown ignored). Others become ⟨unverified: ...⟩."""
    known = [q["quote"] or "" for r in t["candidates"] for q in r["requirements"]] + [q["text"] for q in t["requirements"]]
    unverified = []

    def mark(m):
        span = m.group(1) or m.group(2)
        if any(found(span, k) for k in known) or any(found(span, x) for x in texts.values()):
            return m.group(0)
        unverified.append(span)
        return f"⟨unverified: {span}⟩"
    return QUOTED.sub(mark, answer), unverified


class CompareChat:
    """One chat per job (and candidate choice). answer() = 0 calls for rank questions and unknown ids, else 1."""

    def __init__(self, llm, job_id: str, app_ids: list[str] | None = None):
        """llm may be None. If ANY application of this job is live, the chat uses the local model (settings.pick_llm).
        app_ids None: every applicant of the job (ranked first, then the not-ranked with their reasons)."""
        ranked, others = rank(job_id)
        every = [c["app"]["id"] for c in ranked + others]
        self.job_id, self.app_ids = job_id, app_ids
        self.table = table(job_id, every if app_ids is None else app_ids)
        self.system = system_message(job_id, t=self.table)
        self.ids = {r["app_id"] for r in self.table["candidates"]}
        self.texts = {i: model_text(i) for i in self.ids}
        self.llm = S.pick_llm(llm, bool(S.live_ids(every)))
        self.history: list[tuple[str, str]] = []

    def answer(self, question: str) -> dict:
        """{answer, answered_by: "code" | "model", unverified: [quoted spans code could not find]}."""
        unknown = [i for i in re.findall(r"\bA-\d{2,}\b", question) if i not in self.ids]
        if unknown:                                 # a code refusal: no model call for an id that isn't here
            out = {"answer": f"{unknown[0]} is {NOT_IN} for this comparison.", "answered_by": "code", "unverified": []}
        elif (text := rank_answer(question, self.table) or gaps_answer(question, self.table)) is not None:
            out = {"answer": text, "answered_by": "code", "unverified": []}
        else:
            text, bad = check_quotes(self._model(question), self.table, self.texts)
            out = {"answer": text, "answered_by": "model", "unverified": bad}
        out["answer"] = redact_contacts(out["answer"])
        self.history += [("human", question), ("ai", out["answer"])]
        return out

    def ask(self, question: str) -> str:
        """The model's answer (always 1 call, except an unknown id), quotes checked. The CLI and older callers."""
        unknown = [i for i in re.findall(r"\bA-\d{2,}\b", question) if i not in self.ids]
        if unknown:
            answer = f"{unknown[0]} is {NOT_IN} for this job."
        else:
            answer = redact_contacts(check_quotes(self._model(question), self.table, self.texts)[0])
        self.history += [("human", question), ("ai", answer)]
        return answer

    def _model(self, question: str) -> str:
        S.assert_cloud_ok(self.ids, self.llm)       # the privacy guard: every chosen candidate's evaluation is in the prompt
        reply = self.llm.invoke([("system", self.system), *self.history[-2 * KEEP_TURNS:], ("human", question)])
        return reply.text if isinstance(reply.text, str) else reply.text()
