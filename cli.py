"""Scout from the terminal: the same features as the dashboard.

    python cli.py login --read                    # once: Gmail read-only token (token_read.json)
    python cli.py login --send                    # once: Gmail send-only token (token_send.json)
    python cli.py check-inbox                     # the sample inbox: data/tiffin_trail/mailbox (18 applications)
    python cli.py check-inbox --folder late       # 3 late ones: a scanned PDF, a Word table, an old .doc
    python cli.py check-inbox --gmail             # your Gmail ([TT-APPLY] only, read-only)
    python cli.py watch                           # the live trigger: Gmail every 20 s (Ctrl+C stops)
    python cli.py watch --folder D:/dropbox       # the offline trigger: a folder of saved emails
    python cli.py screen                          # evaluate what is new (1 model call each), then rank every job
    python cli.py compare "Who should we interview first?" --job backend_engineer
    python cli.py approvals                       # every pending email: approve (y) or reject (n), one by one
    python cli.py email A-03 invite               # draft from the template, then y/n
    python cli.py ask "Who are the top 3 Data Analyst candidates?"
    python cli.py profile A-03                    # LaTeX profile -> workspace/output/A-03_profile.tex
    python cli.py export                          # shortlist CSV + Markdown per job -> workspace/exports/
    python cli.py add-job --file jd.pdf           # draft a job from a JD (1 model call), check it, confirm it
    python cli.py jobs --close data_analyst       # list jobs; close or reopen one
    python cli.py purge --live                    # after class: delete every live (Gmail/uploaded) application
    python cli.py status
"""
import argparse
import sys
from pathlib import Path

from scout import settings as S, storage

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


def yes(prompt: str, preset: str | None) -> bool:
    answer = preset or input(prompt).strip().lower()
    return answer in ("y", "yes", "approve")


def show_draft(d: dict) -> None:
    from scout.guardrails import mask
    print(f"\n--- {d['id']}: {d['kind']} for {d['name']} ({d['app_id']}, {d['role']}) ---")
    print(f"To: {mask(d['to'])} (the address the application came from)\nSubject: {d['subject']}\n\n{d['body']}\n")


def decide_drafts(drafts: list[dict], preset: str | None) -> None:
    from scout.guardrails import approve, reject
    for d in drafts:
        show_draft(d)
        print("  ->", approve(d["id"]) if yes("Approve and send? [y/N] ", preset) else reject(d["id"]))


def folder_of(name: str) -> Path:
    folder = Path(name) if Path(name).is_dir() else S.DATA / name          # "late" = data/tiffin_trail/late
    if not folder.is_dir():
        sys.exit(f"No folder {folder}")
    return folder


def index_new() -> None:
    from scout.store import ResumeStore
    try:
        print(f"resume store: {len(ResumeStore(*S.embed_client()).add_new())} added")
    except Exception as error:
        print(f"resume store not updated ({error.__class__.__name__}): search_resumes may miss the new ones")


def cmd_login(args):
    from scout.intake import login
    kind = "send" if args.send else "read"
    print(f"Signing in for the {kind} permission only. Wrote {login(kind)}")


def cmd_check_inbox(args):
    from scout.intake import check_inbox, fetch_gmail, gmail_service, local_messages, resend_drafts
    from scout.reader import problems
    msgs = fetch_gmail(gmail_service("read"), args.extra) if args.gmail else local_messages(folder_of(args.folder))
    r = check_inbox(msgs)
    print(f"{len(r['new'])} new: {', '.join(r['new']) or '-'}; {r['seen_before']} seen before; {len(r['skipped'])} skipped")
    for s in r["skipped"]:
        print("  skipped", s)
    for app_id in r["new"]:
        for p in problems(app_id):
            print(f"  needs a human: {app_id}: {p}")
    decide_drafts(resend_drafts(r["new"]), args.decision)
    if r["new"] and not args.no_index:
        index_new()


def cmd_watch(args):
    from scout.watcher import folder_source, gmail_source, watch
    from scout.store import ResumeStore
    if args.folder:
        fetch, where = folder_source(folder_of(args.folder)), args.folder
    else:
        from scout.intake import gmail_service
        fetch, where = gmail_source(gmail_service("read")), "Gmail"
    every = args.every or S.POLL_SECONDS
    print(f"Watching {where} every {every:g} s for {S.TAG} mail (Ctrl+C stops). Emails still need your approval.")
    watch(fetch, S.make_llm(), store=ResumeStore(*S.embed_client()), every=every, rounds=args.rounds)


def print_ranking(job) -> None:
    from scout.scoring import rank
    ranked, excluded = rank(job.id)
    print(f"\n{job.title}: {len(ranked)} ranked")
    for c in ranked:
        ev = c["ev"]
        print(f"  {c['rank']}. {c['app']['name']} ({c['app']['id']}) score {c['score']} (model {ev.model_overall}), risk {ev.risk.score}, "
              f"reward {ev.reward.score}, notice {ev.notice_days}, evidence {c['evidence_strength']}"
              + (f"  [{'; '.join(c['flags'])}]" if c["flags"] else ""))
    for c in excluded:
        print(f"  -- {c['app']['name']} ({c['app']['id']}): {c['reason']}")


def cmd_screen(args):
    from scout.jobs import load_jobs
    from scout.scoring import evaluate_new
    r = evaluate_new(S.make_llm(), only=args.redo.split(",") if args.redo else None, redo=bool(args.redo))
    print(f"evaluated now: {len(r['done'])} ({', '.join(r['done']) or 'all cached'})")
    for i, why in r["human"].items():
        print(f"  {i}: needs a human: {why}")
    for i, why in r["errors"].items():
        print(f"  {i}: not evaluated: {why}")
    for job in load_jobs():
        print_ranking(job)


def cmd_rank(args):
    from scout.jobs import find_job, load_jobs
    for job in [find_job(args.job)] if args.job else load_jobs():
        if job is None:
            sys.exit(f"No single open job matches {args.job!r}")
        print_ranking(job)


def cmd_compare(args):
    from scout.compare import CompareChat
    from scout.jobs import find_job
    job = find_job(args.job)
    if job is None:
        sys.exit(f"No single open job matches {args.job!r}: see python cli.py status")
    chat = CompareChat(S.make_llm(), job.id)
    for q in args.question or iter(lambda: input("\nyou> ").strip() or "quit", "quit"):
        a = chat.answer(q)                  # rank and "what's missing" questions are answered by code (0 calls)
        print(f"\nQ: {q}\nScout ({a['answered_by']}): {a['answer']}")


def cmd_approvals(args):
    from scout.guardrails import load_drafts
    pending = [d for d in load_drafts() if d["status"] == "pending"]
    print(f"{len(pending)} pending email(s)")
    decide_drafts(pending, args.decision)


def cmd_email(args):
    from scout.guardrails import create_draft
    decide_drafts([create_draft(args.app_id, args.kind)], args.decision)


def cmd_ask(args):
    from scout.agent import build_scout, run_turn

    def decide(action):
        from scout.guardrails import render, sender_address
        a = action["args"]
        app = storage.app_by_id(a["app_id"]) or {"name": "?", "role": "?"}
        subject, body = render(app["name"], app["role"], a["kind"], "the attachment") if a["kind"] in (
            "invite", "reject", "resend") else ("?", "?")
        show_draft({"id": "Scout's request", "name": app["name"], "role": app["role"], "to": sender_address(a["app_id"]),
                    "subject": subject, "body": body, **a})
        if yes("Approve and send? [y/N] ", args.decision):
            return {"type": "approve"}
        return {"type": "reject", "message": "The recruiter rejected this email. Do not send it again; ask what to change."}
    print(run_turn(build_scout(), args.question, args.thread, decide))


def cmd_profile(args):
    from scout.builder import profile_tex
    app = storage.app_by_id(args.app_id) or sys.exit(f"No application {args.app_id}")
    tex, made = profile_tex(S.make_llm(), app)
    print(f"workspace/output/{app['id']}_profile.tex ({'made now' if made else 'cached'}, {len(tex)} characters)")


def cmd_export(args):
    from scout.export import export_all
    for path in export_all():
        print("wrote", path.relative_to(S.WORK.parent))


def cmd_add_job(args):
    from scout.jobs import check_draft, confirm_job, draft_job
    from scout.reader import resume_text
    path = Path(args.file)
    text = path.read_text(encoding="utf-8") if path.suffix.lower() in (".txt", ".md") else resume_text(path)
    draft = draft_job(S.make_llm(), text)
    print(f"\nDraft: {draft.title} ({draft.location or 'no location'}; freshers ok: {draft.freshers_ok})")
    flags = check_draft(draft, text)
    for r in draft.requirements:
        mark = "MUST" if r.must else "nice"
        print(f"  {r.id} [{mark}, weight {r.weight}] {r.text}   quote: \"{r.jd_quote}\"")
        for f in (f for f in flags if f["req_id"] == r.id):
            print(f"      {f['level'].upper()}: {f['message']}")
    for f in (f for f in flags if f["req_id"] is None or f["req_id"].startswith("k")):
        print(f"  {f['level'].upper()}: {f['message']}")
    if any(f["level"] == "error" for f in flags):
        print("\nFix the errors first: edit the draft in the dashboard's Jobs tab (the CLI only confirms clean drafts).")
        return
    if yes("\nConfirm this job and open it for applications? [y/N] ", args.decision):
        job = confirm_job(draft, confirmed_by=S.RECRUITER)
        print(f"Open: {job.id} (version {job.version}). Applicants write: {S.TAG} {job.title} - <name>")


def cmd_jobs(args):
    from scout.jobs import all_jobs, close_job, reopen_job
    if args.close:
        close_job(args.close)
    if args.reopen:
        reopen_job(args.reopen)
    for j in all_jobs():
        print(f"  {j.id}: {j.title} [{j.status}, v{j.version}] {len(j.must_haves)} must-haves, "
              f"{len(j.nice_to_haves)} nice-to-haves")


def cmd_purge(args):
    from scout.intake import purge_live
    if not args.live:
        sys.exit("Say what to purge: --live (every application from Gmail or uploaded)")
    gone = purge_live()
    print(f"purged {len(gone)} live application(s): {', '.join(gone) or '-'}")


def cmd_status(args):
    from scout.guardrails import load_drafts
    from scout.jobs import load_jobs
    index, evals = storage.load_index(), storage.load_evaluations_raw()
    print(f"data: {S.DATA}\nworkspace: {S.WORK}\nmodel: {S.MODEL_NAME}; send mode: {S.SEND_MODE}; tag: {S.TAG}")
    for j in load_jobs():
        print(f"  job {j.id}: {j.title} ({sum(a['job_id'] == j.id for a in index)} applications)")
    live = sum(a.get("source") in ("gmail", "upload") for a in index)
    drafts = load_drafts()
    print(f"applications: {len(index)} ({live} live); evaluated: {len(evals)}; "
          f"emails pending: {sum(d['status'] == 'pending' for d in drafts)}, sent: {sum(d['status'] == 'sent' for d in drafts)}")
    for name in ("token_read.json", "token_send.json"):
        print(f"  {name}: {'present' if (S.SECRETS / name).exists() else 'missing'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("login", help="sign in to Gmail for ONE permission")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--read", action="store_true", help="gmail.readonly -> token_read.json")
    g.add_argument("--send", action="store_true", help="gmail.send -> token_send.json")
    p = sub.add_parser("check-inbox", help="take in new applications once")
    p.add_argument("--folder", default="mailbox", help="a folder of saved emails: mailbox, late (in the data) or a path")
    p.add_argument("--gmail", action="store_true", help="read Gmail ([TT-APPLY] only, read-only)")
    p.add_argument("--extra", default="", help="extra Gmail search terms; they can only narrow the search")
    p.add_argument("--no-index", action="store_true", help="don't add the new ones to the resume store (no embedding call)")
    p.add_argument("--decision", choices=["approve", "reject"], help="answer approvals without asking")
    p = sub.add_parser("watch", help="the live trigger: poll and screen until Ctrl+C")
    p.add_argument("--folder", help="watch a folder of saved emails instead of Gmail")
    p.add_argument("--every", type=float, help=f"seconds between checks (default {S.POLL_SECONDS:g})")
    p.add_argument("--rounds", type=int, help="stop after this many checks")
    p = sub.add_parser("screen", help="evaluate what is new, then rank every job")
    p.add_argument("--redo", help="evaluate these ids again, e.g. A-12,A-13")
    p = sub.add_parser("rank", help="the code ranking from the saved evaluations (0 model calls)")
    p.add_argument("--job", help="a job id or title (default: every job)")
    p = sub.add_parser("compare", help="questions about one job's candidates (1 model call each)")
    p.add_argument("question", nargs="*", help="one or more questions (none: an interactive chat, 'quit' ends)")
    p.add_argument("--job", required=True, help="a job id or title")
    p = sub.add_parser("approvals", help="decide every pending email")
    p.add_argument("--decision", choices=["approve", "reject"])
    p = sub.add_parser("email", help="draft one email from a template, then decide")
    p.add_argument("app_id")
    p.add_argument("kind", choices=["invite", "reject", "resend"])
    p.add_argument("--decision", choices=["approve", "reject"])
    p = sub.add_parser("ask", help="a free-form question for Scout the agent")
    p.add_argument("question")
    p.add_argument("--thread", default="recruiter")
    p.add_argument("--decision", choices=["approve", "reject"])
    p = sub.add_parser("profile", help="a LaTeX profile of one applicant (1 model call, then cached)")
    p.add_argument("app_id")
    sub.add_parser("export", help="shortlist CSV + Markdown per job (no contact details)")
    p = sub.add_parser("add-job", help="draft a job from a JD file (1 model call), check it, confirm it")
    p.add_argument("--file", required=True, help="the job description: .pdf, .docx, .txt or .md")
    p.add_argument("--decision", choices=["approve", "reject"], help="confirm (approve) without asking")
    p = sub.add_parser("jobs", help="list every job; --close / --reopen one")
    p.add_argument("--close")
    p.add_argument("--reopen")
    p = sub.add_parser("purge", help="delete live applications")
    p.add_argument("--live", action="store_true", help="every application from Gmail or uploaded, and all made from it")
    sub.add_parser("status")
    args = ap.parse_args()
    globals()["cmd_" + args.cmd.replace("-", "_")](args)
    if S.CallCounter.calls:
        print(f"[model calls this command: {S.CallCounter.calls}]")


if __name__ == "__main__":
    main()
