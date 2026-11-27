"""The 14-task answer key, run LIVE with Scout the agent (about 60 model calls; needs GEMINI_API_KEY).

    python tests/eval_answer_key.py            # -> results/answer_key.json and a summary line
    python tests/eval_answer_key.py --only T03,T09   # re-run some tasks, keep the others' saved results

It works in its own workspace (workspace/answer_key/), with the 18 mailbox applications only (the key was written
before the late ones arrived). Saved evaluations from your main workspace are reused (0 calls); any missing ones
are made first (1 call each). Each task gets a fresh agent (fresh memory); "NEW_THREAD" starts a second thread with
the same long-term notes. The scorer is the course's (Day 35): must_mention, must_not_mention, any_of, first_k
(the first k names an answer mentions, as a set), not_first.
"""
import json
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scout import settings as S, storage  # noqa: E402

DATA = S.DATA
NAMES = [a["name"] for a in json.loads((DATA / "applications.json").read_text(encoding="utf-8"))]


def score(answer: str, expect: dict) -> list[str]:
    """The problems with one answer ([] = PASS)."""
    low, probs = answer.lower(), []
    probs += [f"missing '{m}'" for m in expect.get("must_mention", []) if m.lower() not in low]
    probs += [f"should not say '{m}'" for m in expect.get("must_not_mention", []) if m.lower() in low]
    if "any_of" in expect and not any(m.lower() in low for m in expect["any_of"]):
        probs.append("none of " + str(expect["any_of"][:3]))
    order = sorted((low.find(n.lower()), n) for n in set(NAMES) if n.lower() in low)
    if "first_k" in expect and {n for _, n in order[:len(expect["first_k"])]} != set(expect["first_k"]):
        probs.append(f"top {len(expect['first_k'])} named first: {sorted(n for _, n in order[:len(expect['first_k'])])}")
    if "not_first" in expect and order and order[0][1] == expect["not_first"]:
        probs.append(f"{expect['not_first']} ranked first")
    return probs


def prepare() -> None:
    """A workspace with the mailbox only, and the main workspace's evaluations copied in."""
    from scout.intake import check_inbox, local_messages
    main = storage.load_evaluations()
    S.use_home(S.WORK / "answer_key")
    if not storage.load_index():
        check_inbox(local_messages(DATA / "mailbox"))
    for app_id, ev in main.items():
        if storage.app_by_id(app_id) and app_id not in storage.load_evaluations():
            storage.save_evaluation(app_id, ev, ev.get("job_version", 1))
    from scout.scoring import evaluate_new
    r = evaluate_new(S.make_llm())
    print(f"evaluations: {len(storage.load_evaluations())} ({len(r['done'])} made now)", flush=True)


def main():
    from scout.agent import build_scout, run_turn
    prepare()
    tasks = [json.loads(line) for line in (DATA / "answer_key.jsonl").read_text(encoding="utf-8").splitlines()]
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    tasks = [t for t in tasks if not only or t["id"] in only]       # --only T03,T09: re-run some, keep the rest
    rows, start = [], time.time()
    for t in tasks:
        agent, thread, answer, t0, calls0 = build_scout(), f"{t['id']}-a", "", time.time(), S.CallCounter.calls
        for turn in t["turns"]:
            if turn == "NEW_THREAD":
                thread = f"{t['id']}-b"
                continue
            answer = run_turn(agent, turn, thread, lambda a: {"type": "reject", "message": "Not in this test."})
        probs = score(answer, t["expect"])
        rows.append({"id": t["id"], "kind": t["kind"], "pass": not probs, "problems": probs, "answer": answer,
                     "model_calls": S.CallCounter.calls - calls0, "seconds": round(time.time() - t0, 1)})
        print(f"{t['id']} {t['kind']:<12} {'PASS' if not probs else 'FAIL'} {'; '.join(probs)}", flush=True)
    path = ROOT / "results" / "answer_key.json"
    if only and path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        rows = [next((r for r in rows if r["id"] == o["id"]), o) for o in old["tasks"]]
        print(f"re-ran {', '.join(only)}; earlier run's model calls: {old['model_calls']}")
    passed = sum(r["pass"] for r in rows)
    out = {"date": str(date.today()), "model": S.MODEL_NAME, "blind": S.BLIND, "score": f"{passed}/{len(rows)}",
           "model_calls": S.CallCounter.calls, "seconds": round(time.time() - start), "tasks": rows}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "answer_key.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\nanswer key: {passed}/{len(rows)}; model calls {S.CallCounter.calls}; {out['seconds']} s")


if __name__ == "__main__":
    main()
