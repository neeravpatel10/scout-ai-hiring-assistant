"""The shortlist export: one CSV and one Markdown file per job, from the checked ranking. No contact details: the
columns have no place for them, and every cell is passed through redact_contacts anyway (a test checks the files)."""
import csv

from . import settings as S
from .guardrails import redact_contacts
from .jobs import load_jobs
from .scoring import rank

COLUMNS = ["rank", "name", "app_id", "score", "model_score", "risk", "reward", "notice_days", "must_haves_met", "flags", "top_evidence"]


def rows(job_id: str) -> list[dict]:
    ranked, excluded = rank(job_id)
    out = []
    for c in ranked + excluded:
        ev = c["ev"]
        met = f"{sum(m['verified'] for m in c['must'])}/{len(c['must'])}" if ev else ""
        top = "; ".join(f'{m["text"]}: "{m["evidence"]}"' for m in c["reqs"] if m["verified"])
        row = {"rank": c.get("rank", "-"), "name": c["app"]["name"], "app_id": c["app"]["id"],
               "score": c["score"] if ev else "", "model_score": ev.model_overall if ev else "", "risk": ev.risk.score if ev else "",
               "reward": ev.reward.score if ev else "", "notice_days": "" if not ev or ev.notice_days is None else ev.notice_days,
               "must_haves_met": met, "flags": "; ".join(c["flags"] + ([c["reason"]] if c.get("reason") else [])),
               "top_evidence": top}
        out.append({k: redact_contacts(str(v)) for k, v in row.items()})
    return out


def to_markdown(title: str, table: list[dict]) -> str:
    cell = lambda v: str(v).replace("|", "/").replace("\n", " ")
    lines = [f"# Shortlist: {title}", "", "Score = 100 x weights of the requirements met with a checked quote / "
             "all weights. Ranked: every must-have met; ties: stronger evidence, then shorter notice. Rank '-' = not ranked, the flags say why.", "",
             "| " + " | ".join(COLUMNS) + " |", "|" + "---|" * len(COLUMNS)]
    lines += ["| " + " | ".join(cell(r[c]) for c in COLUMNS) + " |" for r in table]
    return "\n".join(lines) + "\n"


def export_all() -> list:
    """Write workspace/exports/<job_id>_shortlist.csv and .md for every open job. Returns the paths."""
    S.EXPORTS.mkdir(parents=True, exist_ok=True)
    paths = []
    for job in load_jobs():
        table = rows(job.id)
        csv_path, md_path = S.EXPORTS / f"{job.id}_shortlist.csv", S.EXPORTS / f"{job.id}_shortlist.md"
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(table)
        md_path.write_text(to_markdown(job.title, table), encoding="utf-8")
        paths += [csv_path, md_path]
    return paths
