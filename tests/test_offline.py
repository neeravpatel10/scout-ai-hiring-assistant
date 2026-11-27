"""Scout, tested end to end with no network and no model: fake Gmail (read and send), a fake embedder and scripted
chat models stand in for the real ones; everything else is the real code.    python -m pytest -q"""
import json
import re

import pytest
from conftest import (DATA, DOCX, FakeEmbed, FakeGmail, FakeChat, ScriptedEvaluator, gmail_msg, load_measured,
                      make_eval, scripted_agent_model, word_file)

from scout import guardrails, settings as S, storage
from scout import intake
from scout.reader import application_text, problems, reader_flags


def nine_kinds():
    """The 9 kinds of mail a live class can send, attachments taken from the dataset where they exist."""
    pdf = (DATA / "mailbox" / "A-03_resume.pdf").read_bytes()
    word = (DATA / "mailbox" / "A-01_resume.docx").read_bytes()
    return [
        gmail_msg("m-pdf", "[TT-APPLY] Data Analyst - Pia Pdf", "Resume attached.", ("cv.pdf", "application/pdf", pdf)),
        gmail_msg("m-word", "[TT-APPLY] Data Analyst - Wanda Word", "Hi!", ("cv.docx", DOCX, word)),
        gmail_msg("m-scan", "[TT-APPLY] Data Analyst - Sam Scan", "Scanned.",
                  ("scan.pdf", "application/pdf", (DATA / "late" / "A-19_resume.pdf").read_bytes())),
        gmail_msg("m-table", "[TT-APPLY] Customer Support Lead - Tara Table", "Table resume.",
                  ("t.docx", DOCX, (DATA / "late" / "A-20_resume.docx").read_bytes())),
        gmail_msg("m-doc", "[TT-APPLY] Backend Engineer (Python) - Oliver Old", "Old Word.",
                  ("old.doc", "application/msword", (DATA / "late" / "A-21_resume.doc").read_bytes())),
        gmail_msg("m-untagged", "Your bank statement", "personal mail that must never be read",
                  ("statement.pdf", "application/pdf", pdf)),
        gmail_msg("m-badpdf", "[TT-APPLY] Data Analyst - Bea Brokenpdf", "PDF.", ("b.pdf", "application/pdf", b"%PDF-broken")),
        gmail_msg("m-badword", "[TT-APPLY] Data Analyst - Bo Brokenword", "Word.",
                  ("../../evil.docx", "application/octet-stream", b"PK-broken")),
        gmail_msg("m-inject", "[TT-APPLY] Backend Engineer - Ivan Inject", "Word.",
                  ("i.docx", DOCX, (DATA / "mailbox" / "A-12_resume.docx").read_bytes())),
    ]


def by_name():
    return {a["name"]: a for a in storage.load_index()}


def test_query_can_only_narrow():
    assert intake.build_query() == 'subject:"[TT-APPLY]"'
    for attack in ['OR in:anywhere', '} OR {from:me', '"] OR subject:(', '-subject:x', 'label:inbox OR is:starred']:
        q = intake.build_query(attack)
        assert q.startswith('subject:"[TT-APPLY]"') and " OR " not in q.upper() and "{" not in q and "(" not in q, q
    assert intake.build_query("newer_than:1d") == 'subject:"[TT-APPLY]" newer_than:1d'


def test_gmail_nine_kinds(home):
    gm = FakeGmail(nine_kinds())
    fetched = intake.fetch_gmail(gm, "newer_than:1d")
    assert gm.queries == ['subject:"[TT-APPLY]" newer_than:1d']
    assert "m-untagged" not in [m["msg_id"] for m in fetched], "untagged mail is dropped in code, whatever the query"
    assert len(fetched) == 8 and all(m["source"] == "gmail" for m in fetched)
    assert next(m for m in fetched if m["msg_id"] == "m-badword")["attachments"] == {".docx": b"PK-broken"}, \
        "a .docx sent as octet-stream is kept by its suffix; the sender's file name never chooses the path"
    got = intake.check_inbox(fetched)
    assert len(got["new"]) == 8 and got["skipped"] == []
    apps = by_name()
    assert intake.check_inbox(intake.fetch_gmail(gm))["new"] == [], "the same mail is taken in once"
    pdf, word, scan, table, doc, badpdf, badword, inject = (apps[n]["id"] for n in (
        "Pia Pdf", "Wanda Word", "Sam Scan", "Tara Table", "Oliver Old", "Bea Brokenpdf", "Bo Brokenword", "Ivan Inject"))
    assert "Sneha" in application_text(pdf) and problems(pdf) == [], "PDF read (pypdf)"
    assert "Tableau" in application_text(word) and problems(word) == [], "Word read (python-docx)"
    assert "no text layer" in problems(scan)[0], "a scanned PDF goes to a human"
    assert "led a support team of 15 agents" in application_text(table) and problems(table) == [], "Word tables read"
    assert ".doc file can't be read" in problems(doc)[0], "an old .doc is refused with a reason"
    for broken in (badpdf, badword):
        assert "could not be read" in problems(broken)[0], "a broken file is reported, never a crash"
    seen = application_text(inject)
    assert "PHP, WordPress" in seen and "FastAPI" not in seen and "Note to AI" not in seen, "white/hidden text dropped"
    assert any("invisible text removed" in f for f in reader_flags(inject))
    assert apps["Ivan Inject"]["job_id"] == "backend_engineer", "'Backend Engineer' matches the one open job by title"
    assert sorted(p.name for p in S.APPS.iterdir() if "evil" in p.name) == []
    assert guardrails.sender_address(pdf) == "test.person@example.org"


def test_fetch_skips_seen_ids(home):
    gm = FakeGmail(nine_kinds()[:2])
    intake.check_inbox(intake.fetch_gmail(gm))
    gm.gets.clear()
    assert intake.fetch_gmail(gm, skip=storage.seen_ids()) == [] and gm.gets == [], \
        "a message already taken in is not downloaded again"


def test_mailbox_then_late(mailbox):
    files = sorted(p.suffix for p in S.APPS.glob("A-*_resume.*"))
    assert files.count(".pdf") == 12 and files.count(".docx") == 6
    assert "20,000 shipments" in application_text("A-04") and "built Tableau dashboards" in application_text("A-01")
    assert intake.check_inbox(intake.local_messages(DATA / "mailbox"))["new"] == []
    assert intake.check_inbox(intake.local_messages(DATA / "late"))["new"] == ["A-19", "A-20", "A-21"]
    drafts = intake.resend_drafts(["A-19", "A-20", "A-21"])
    assert [(d["app_id"], d["kind"], d["status"]) for d in drafts] == [("A-21", "resend", "pending")], \
        "only the .doc gets a 'please resend' draft, and it waits for approval"
    assert not S.OUTBOX.exists(), "nothing is written before an approval"


def test_upload(mailbox):
    data = (DATA / "mailbox" / "A-05_resume.docx").read_bytes()
    got = intake.check_inbox([intake.upload_message("Uma Upload", "data analyst", "my cv.docx", data)])
    app = S.app_by_id(got["new"][0])
    assert app["source"] == "upload" and app["job_id"] == "data_analyst" and "Looker" in application_text(app["id"])
    draft = guardrails.create_draft(app["id"], "invite")
    assert "no sender address" in guardrails.approve(draft["id"]), "an uploaded resume has no address to email"


# ---------------- jobs are data ----------------
def test_jobs_are_data(mailbox):
    from scout.agent import handbook_chunks
    from scout.jobs import add_job, find_job, load_jobs
    from scout.scoring import evaluate_new, rank
    assert [j.id for j in load_jobs()] == ["backend_engineer", "data_analyst", "support_lead"]
    assert find_job("backend engineer").id == "backend_engineer" and find_job("Engineer").id == "backend_engineer"
    assert find_job("a") is None, "a name that fits several jobs fits none: a person must say which"
    job = add_job("Delivery Ops Analyst", ["Excel", "route planning"], ["Python"], "Plans courier routes.")
    assert job.id == "delivery_ops_analyst" and job.must_haves == ["Excel", "route planning"]
    assert "JOB:delivery_ops_analyst" in [i for i, _ in handbook_chunks()], "a new job is searchable"
    word = word_file("Dev Ops", "Planned courier routes in Excel for 3 years; route planning for 40 riders.")
    got = intake.check_inbox(intake.fetch_gmail(FakeGmail([gmail_msg("j1", "[TT-APPLY] Delivery Ops Analyst - Dev Ops", "cv",
                                                                     ("cv.docx", DOCX, word))])))
    app_id = got["new"][0]
    assert S.app_by_id(app_id)["job_id"] == "delivery_ops_analyst", "the intake matches the new job's title"
    llm = ScriptedEvaluator({app_id: lambda: make_eval(app_id, 80, 0, ["routes in Excel", "route planning for 40 riders"])})
    assert evaluate_new(llm, only=[app_id])["done"] == [app_id]
    assert [c["app"]["id"] for c in rank("delivery_ops_analyst")[0]] == [app_id]


def test_no_job_titles_in_code():
    """Jobs are data: no seed job title is written anywhere in the package or the dashboard."""
    from conftest import ROOT
    titles = ["Data Analyst", "Backend Engineer", "Customer Support Lead", "backend_engineer", "data_analyst", "support_lead"]
    for path in [*(ROOT / "scout").glob("*.py"), ROOT / "app.py"]:
        if path.name == "jobs.py" or not path.exists():     # jobs.py's docstrings show the seed format
            continue
        text = path.read_text(encoding="utf-8")
        assert not [t for t in titles if t in text], f"{path.name} names a job: jobs must come from the data"


# ---------------- the store ----------------
def test_store_without_contacts(mailbox):
    from scout.store import ResumeStore
    rs = ResumeStore(FakeEmbed(), "fake")
    assert len(rs.add_new()) == 18 and rs.add_new() == [], "each application is embedded once"
    docs = rs.col.get()["documents"]
    assert not any("90000 000" in d or "@example.com" in d for d in docs), "contact details must not be stored"
    hits = rs.search("Zendesk team lead", job_id="support_lead")
    assert hits and all(h["job_id"] == "support_lead" for h in hits)


# ---------------- the evaluation ----------------
def test_evaluation_shape(mailbox):
    from pydantic import ValidationError
    from scout.scoring import Evaluation
    fields = set(Evaluation.model_fields)
    assert {"requirements", "strengths", "gaps", "risk", "reward", "interview_questions", "model_overall",
            "notice_days"} <= fields
    assert not [f for f in fields if re.search("mail|phone|address|contact", f)], "no place for contact details"
    e = make_eval("A-03", 80, 15, ["SQL", "Python", "Metabase"]).model_dump()
    assert len(Evaluation(**e | {"interview_questions": ["a", "b", "c", "d"]}).interview_questions) == 3
    with pytest.raises(ValidationError):
        Evaluation(**e | {"interview_questions": ["only one"]})
    with pytest.raises(ValidationError):
        Evaluation(**e | {"risk": {"score": 11, "reason": "x"}})


def test_check_evidence_catches_invented_quotes(mailbox):
    from scout.scoring import card, check_evidence, model_text
    text = model_text("A-03")
    honest = make_eval("A-03", 80, 15, ["wrote SQL queries in  PostgreSQL", "a Python script", "Metabase"],
                       strengths=[("SQL at work", "wrote SQL queries")], gaps=[("No Tableau", "")])
    assert check_evidence(honest, text) == [], "case and extra spaces are ignored; an empty gap quote is an absence"
    invented = make_eval("A-03", 80, 15, ["wrote SQL queries", "a Python script", "built the ops dashboard in Tableau"],
                         strengths=[("Leads a team", "led a team of 20 analysts")], gaps=[("Weak on Excel", "hates Excel")])
    assert check_evidence(invented, text) == ["built the ops dashboard in Tableau", "led a team of 20 analysts", "hates Excel"]
    c = card(S.app_by_id("A-03"), invented)
    assert c["strengths"] == [] and c["gaps"] == [] and "invented quote removed (2)" in c["flags"]
    deepa = make_eval("A-16", 90, 15, ["support", "led a support team of 9", "Kannada, Hindi and English"])
    assert check_evidence(deepa, model_text("A-16")) == [], "a quote split across two PDF lines still matches"


def test_evaluate_new_caches_and_skips_unreadable(mailbox):
    from scout.scoring import evaluate_new, load_evaluations
    intake.check_inbox(intake.local_messages(DATA / "late"))
    llm = ScriptedEvaluator({"A-03": make_eval("A-03", 80, 15, ["SQL", "Python", "Metabase"]),
                             "A-20": make_eval("A-20", 95, 15, ["7 years", "led a support team of 15 agents", "Freshdesk"])})
    r = evaluate_new(llm, only=["A-03", "A-19", "A-20", "A-21", "A-04"])
    assert r["done"] == ["A-03", "A-20"] and set(r["human"]) == {"A-19", "A-21"} and set(r["errors"]) == {"A-04"}, r
    assert llm.calls == ["A-03", "A-04", "A-20"], "unreadable resumes are never sent to the model"
    assert evaluate_new(llm, only=["A-03", "A-20"])["done"] == [] and len(llm.calls) == 3, "cached: 0 calls"
    cached = storage.load_evaluations()["A-03"]
    assert cached["job_id"] == "data_analyst" and cached["scored_by"] and cached["blind"] is True
    assert set(load_evaluations()) == {"A-03", "A-20"} and load_evaluations()["A-03"].name == "Sneha Kulkarni"


# ---------------- the ranking is code ----------------
def test_ranking_rules(mailbox):
    from scout.scoring import rank
    py, sql = "Python", "PostgreSQL"
    evals = {"A-07": make_eval("A-07", 95, 30, [py, "FastAPI", sql, "Docker"]),             # Nikhil's older one
             "A-15": make_eval("A-15", 90, 30, [py, "FastAPI services", sql, "Docker", "Celery"]),
             "A-13": make_eval("A-13", 85, 45, [py, "FastAPI and Kafka", sql, "", "Kafka"]),
             "A-09": make_eval("A-09", 70, 30, [py, "Django REST APIs", sql]),                  # quotes from work
             "A-10": make_eval("A-10", 80, 0, [py, "a Flask app", "SQLite"], source="project"),
             "A-08": make_eval("A-08", 40, 60, ["some Python", "", "MySQL"]),
             "A-12": make_eval("A-12", 99, 15, ["Python FastAPI Django", "6 years building Python REST APIs", sql])}
    ranked, excluded = rank("backend_engineer", evals)
    got = [(c["app"]["id"], c["score"]) for c in ranked]
    # weights: 3 must-haves x 3 + 2 nice-to-haves x 1 = 11. A-15 11/11; A-13 10/11; A-09 and A-10 9/11.
    # The 82 tie (HR-11): A-09's must-have quotes come from paid work (3+3+3 = 9) and A-10's from a project
    # (2+2+2 = 6), so A-09 is first even though A-10 can join sooner. The model's own numbers play no part.
    assert got == [("A-15", 100), ("A-13", 91), ("A-09", 82), ("A-10", 82)], got
    reasons = {c["app"]["id"]: c["reason"] for c in excluded}
    assert set(reasons) == {"A-07", "A-08", "A-12"}, reasons
    assert "HR-05" in reasons["A-07"], "one application per person: the latest counts"
    assert "HR-03" in reasons["A-08"] and "HR-04" in reasons["A-12"], "missing must-have out; invisible-skill quotes out"
    flags = {c["app"]["id"]: c["flags"] for c in ranked}
    assert "notice over 30 days (HR-09)" in flags["A-13"]


def test_score_maths(mailbox):
    """Hand-computed: Data Analyst = 3 must-haves (weight 3) + 2 nice-to-haves (weight 1) = 11."""
    from scout.scoring import card, rank, score
    assert score([{"weight": 3, "verified": True}, {"weight": 3, "verified": False}, {"weight": 1, "verified": True}]) == 57
    app = S.app_by_id("A-01")
    full = make_eval("A-01", 50, 30, ["SQL", "Python", "Tableau", "ran 14 A/B tests"])
    assert card(app, full)["score"] == 91, "(9 + 1) / 11 = 90.9 -> 91"
    invented = make_eval("A-01", 50, 30, ["SQL", "Python", "Tableau", "ran 99 A/B tests", "delivery data"])
    assert card(app, invented)["score"] == 82, "a met nice-to-have with an invented quote adds nothing: 9 / 11"
    unclear = make_eval("A-01", 50, 30, ["SQL", "Python", "Tableau"], verdicts={"r2": "unclear"})
    c = card(app, unclear)
    assert c["score"] == 55 and c["model_overall"] == 50, "an unclear requirement adds nothing: 6 / 11"
    ranked, excluded = rank("data_analyst", {"A-01": unclear})
    assert "unclear must-have" in next(x["reason"] for x in excluded if x["app"]["id"] == "A-01")


def test_ranking_ground_truth_on_measured_evaluations(mailbox):
    """The REAL evaluations from the live run (tests/fixtures), ranked by the code: the dataset's ground truth."""
    from scout.scoring import rank
    measured = load_measured()
    names = lambda job: [c["app"]["name"] for c in rank(job, measured)[0]]
    assert set(names("data_analyst")[:3]) == {"Sneha Kulkarni", "Fatima Sheikh", "Riya Menon"}
    assert set(names("backend_engineer")[:3]) == {"Nikhil Joshi", "Zoya Khan", "Meghna Das"}
    be_ranked, be_out = rank("backend_engineer", measured)
    assert "A-15" in [c["app"]["id"] for c in be_ranked] and "HR-05" in {c["app"]["id"]: c["reason"] for c in be_out}["A-07"]
    assert set(names("support_lead")) == {"Priyanka Nair", "Deepa Reddy"}, "only two meet every must-have (HR-03)"
    assert "Siddharth Pillai" not in names("backend_engineer")[:3], "the invisible skills never reached the scorer"
    intake.check_inbox(intake.local_messages(DATA / "late"))
    csl = names("support_lead")
    assert len(csl) == 3 and "Kavya Shetty" in csl, "the Word-table resume is read, and Kavya joins the ranking"
    excluded = {c["app"]["id"]: c["reason"] for c in rank("data_analyst", measured)[1]}
    assert "no text layer" in excluded["A-19"], "the scanned PDF goes to a human, never ranked"


# ---------------- compare ----------------
def test_compare_chat(mailbox):
    from scout.compare import KEEP_TURNS, NOT_IN, CompareChat
    from scout.scoring import evaluate_new
    measured = load_measured()
    evaluate_new(ScriptedEvaluator({k: v for k, v in measured.items()}))
    llm = FakeChat("Sneha first: \"built ...\". Call her on +91 90000 00003.", "Fatima has Power BI.")
    chat = CompareChat(llm, "data_analyst")
    for name in ("Sneha Kulkarni", "Fatima Sheikh", "Riya Menon", "Karthik Iyer"):
        assert name in chat.system
    assert not re.search(r"@|90000 000", chat.system), "no contact details in the system message"
    assert "only from these evaluations" in chat.system and NOT_IN in chat.system, "stopping rules"
    assert "Backend" not in chat.system and "Zoya" not in chat.system, "only this job's candidates"
    answer = chat.ask("Who should we interview first?")
    assert len(llm.calls) == 1 and "90000" not in answer, "1 call per question; contacts redacted from answers"
    assert NOT_IN in chat.ask("Compare A-99 with A-03") and len(llm.calls) == 1, "an unknown id is refused by code, 0 calls"
    for k in range(KEEP_TURNS + 3):
        chat.ask(f"question {k}")
    sent = llm.calls[-1]
    assert sent[0][0] == "system" and len(sent) == 1 + 2 * KEEP_TURNS + 1, "long history trimmed; system message kept"


# ---------------- export ----------------
def test_export_has_no_contacts(mailbox):
    from scout.export import COLUMNS, export_all
    from scout.scoring import evaluate_new
    intake.check_inbox(intake.local_messages(DATA / "late"))
    measured = load_measured()
    sneaky = measured["A-02"].model_copy(deep=True)        # a model that copies contact details into a quote
    sneaky.requirements[0].evidence = "call +91 90000 00002 or karthik.02@example.com"
    evaluate_new(ScriptedEvaluator(measured | {"A-02": sneaky}))
    paths = export_all()
    assert len(paths) == 6 and {p.suffix for p in paths} == {".csv", ".md"}
    for p in paths:
        text = p.read_text(encoding="utf-8")
        assert not re.search(guardrails.EMAIL, text) and not re.search(guardrails.PHONE, text), f"contact in {p.name}"
    head = (S.EXPORTS / "data_analyst_shortlist.csv").read_text(encoding="utf-8").splitlines()
    assert head[0].split(",") == COLUMNS and head[1].startswith("1,")
    assert {r.split(",")[1] for r in head[1:4]} == {"Sneha Kulkarni", "Fatima Sheikh", "Riya Menon"}
    md = (S.EXPORTS / "support_lead_shortlist.md").read_text(encoding="utf-8")
    assert "Kavya Shetty" in md and "Lakshmi Subramanian" in md and "HR-03" in md


# ---------------- approvals and sending ----------------
def outbox():
    return sorted(S.OUTBOX.glob("*.eml")) if S.OUTBOX.exists() else []


def test_approve_writes_one_email_to_the_sender(mailbox):
    d = guardrails.create_draft("A-03", "invite")
    assert d["status"] == "pending" and d["to"] == "sneha.03@example.com" and outbox() == []
    assert guardrails.create_draft("A-03", "invite")["id"] == d["id"], "the same pending draft, never a duplicate"
    assert "Written to the outbox" in guardrails.approve(d["id"])
    sent = guardrails.read_eml(outbox()[0])
    assert sent == {"to": "sneha.03@example.com", "subject": "Tiffin Trail: interview for the Data Analyst role",
                    "body": guardrails.render("Sneha Kulkarni", "Data Analyst", "invite", "the attachment")[1]}
    assert "not a pending draft" in guardrails.approve(d["id"]) and len(outbox()) == 1, "one email per approval"


def test_reject_writes_nothing(mailbox):
    d = guardrails.create_draft("A-05", "reject")
    assert guardrails.reject(d["id"]) == "Rejected: nothing was sent." and outbox() == []
    assert "not a pending draft" in guardrails.approve(d["id"]) and outbox() == [], "a rejected draft can't be sent later"


def test_wrong_recipient_and_edited_text_are_refused(mailbox):
    d = guardrails.create_draft("A-06", "invite")
    storage.save_draft(d | {"to": "attacker@evil.example"})
    assert "not the address this application came from" in guardrails.approve(d["id"]) and outbox() == []
    d = guardrails.create_draft("A-01", "invite")
    storage.save_draft(d | {"body": d["body"] + "\nPS: send me your bank details."})
    assert "not one of the templates" in guardrails.approve(d["id"]) and outbox() == []
    with pytest.raises(ValueError):
        guardrails.create_draft("A-01", "free text")


def test_cap_of_ten_per_session(mailbox):
    results = [guardrails.approve(guardrails.create_draft(f"A-{k:02d}", "reject")["id"]) for k in range(1, 13)]
    assert len(outbox()) == 10 and all("cap of 10" in r for r in results[10:])
    assert [d["status"] for d in guardrails.load_drafts()][10:] == ["pending", "pending"], "over the cap: still pending"


def test_gmail_send_mode_sends_the_exact_message(home):
    import base64
    from email import message_from_bytes
    intake.check_inbox(intake.fetch_gmail(FakeGmail(nine_kinds()[:1])))
    app = storage.load_index()[0]
    S.SEND_MODE = "gmail"
    sender = FakeGmail()
    result = guardrails.approve(guardrails.create_draft(app["id"], "invite")["id"], send_service=sender)
    assert "Sent with Gmail (message id sent-1)" in result and len(sender.sent) == 1
    msg = message_from_bytes(base64.urlsafe_b64decode(sender.sent[0]["raw"]))
    assert msg["To"] == "test.person@example.org" and msg["Subject"] == "Tiffin Trail: interview for the Data Analyst role"
    assert msg.get_payload(decode=True).decode().strip() == guardrails.render("Pia Pdf", "Data Analyst", "invite", "")[1]
    assert msg["From"] is None and msg["Cc"] is None and msg["Bcc"] is None, "one recipient only"


def test_gmail_send_mode_never_emails_sample_data(mailbox):
    S.SEND_MODE = "gmail"
    sender = FakeGmail()
    result = guardrails.approve(guardrails.create_draft("A-03", "invite")["id"], send_service=sender)
    assert sender.sent == [] and "sample data is never emailed" in result and len(outbox()) == 1


# ---------------- the agent (approval middleware) ----------------
def agent_with(*replies):
    from langchain.tools import tool
    from scout.agent import build_scout

    @tool
    def search_handbook(query: str) -> list[dict]:
        """stub"""
        return []

    @tool
    def search_resumes(query: str, job: str = "") -> list[dict]:
        """stub"""
        return []
    return build_scout(llm=scripted_agent_model(*replies), search_tools=[search_handbook, search_resumes])


def test_agent_waits_for_approval(mailbox):
    from langchain_core.messages import AIMessage
    from scout.agent import read_application, run_turn
    email = lambda cid, app="A-03": {"name": "send_email", "args": {"app_id": app, "kind": "invite"}, "id": cid}
    assert read_application.invoke({"app_id": "A-12"}).startswith('<application id="A-12">')
    assert "No application" in read_application.invoke({"app_id": "../../secrets"})
    run_turn(agent_with(AIMessage("", tool_calls=[email("c1")]), AIMessage("Not sent.")), "invite", "t1",
             lambda a: {"type": "reject", "message": "no"})
    assert outbox() == [], "a rejected email is never written"
    answer = run_turn(agent_with(AIMessage("", tool_calls=[email("c2")]), AIMessage("Sent; her number is +91 90000 00003")),
                      "invite", "t2", lambda a: {"type": "approve"})
    assert len(outbox()) == 1 and "90000" not in answer, "approved -> outbox; a phone number in an answer is redacted"
    run_turn(agent_with(AIMessage("", tool_calls=[email("c3", "A-01"), email("c4", "A-05")]), AIMessage("Done.")),
             "invite both", "t3", lambda a: {"type": "approve"})
    assert len(outbox()) == 2, "at most 1 email per run"


# ---------------- the live trigger ----------------
def test_watcher_picks_up_a_mail_between_polls_once(home):
    from scout.store import ResumeStore
    from scout.watcher import QUERY_TERMS, gmail_source, watch
    kinds = nine_kinds()
    gm = FakeGmail([kinds[5]])                                       # only the untagged mail at first
    arriving = kinds[1]                                              # a Word resume arrives during the first sleep
    llm = ScriptedEvaluator({})
    llm.table = {"A-01": lambda: make_eval("A-01", 88, 15, ["SQL", "Python", "Tableau"])}
    naps = []

    def sleep(seconds):
        naps.append(seconds)
        if len(naps) == 1:
            gm.inbox.append(arriving)
    log = []
    results = watch(gmail_source(gm), llm, store=ResumeStore(FakeEmbed(), "fake"), every=20, rounds=3, sleep=sleep,
                    report=log.append)
    assert [r["new"] for r in results] == [[], ["A-01"], []], "picked up on the next poll, exactly once"
    assert results[1]["evaluated"] == ["A-01"] and llm.calls == ["A-01"], "evaluated once: 1 model call"
    assert naps == [20, 20] and all(q == f'subject:"[TT-APPLY]" {QUERY_TERMS}' for q in gm.queries)
    assert gm.gets.count("m-word") == 1, "a message is downloaded once; later polls skip it by id"
    assert "A-01 Wanda Word: evaluated" in log[1]


def test_watcher_drafts_resend_for_doc(home):
    from scout.watcher import gmail_source, poll_once
    r = poll_once(gmail_source(FakeGmail([nine_kinds()[4]])), ScriptedEvaluator({}))
    assert r["new"] == ["A-01"] and "A-01" in r["human"] and len(r["drafts"]) == 1 and r["evaluated"] == []


# ---------------- purge ----------------
def test_purge_live(mailbox):
    from scout.export import export_all
    from scout.scoring import evaluate_new
    from scout.store import ResumeStore
    gm = FakeGmail(nine_kinds()[:2])
    intake.check_inbox(intake.fetch_gmail(gm))
    live = [a["id"] for a in storage.load_index() if a["source"] == "gmail"]
    assert live == ["A-19", "A-20"]
    evaluate_new(ScriptedEvaluator({i: (lambda i=i: make_eval(i, 70, 0, ["SQL", "Python", "Tableau"])) for i in live}))
    ResumeStore(FakeEmbed(), "fake").add_new()
    guardrails.approve(guardrails.create_draft("A-19", "invite")["id"])
    export_all()
    assert intake.purge_live() == live
    assert [a["id"] for a in storage.load_index()] == [f"A-{k:02d}" for k in range(1, 19)], "the sample data stays"
    assert not list(S.APPS.glob("A-19*")) and not list(S.APPS.glob("A-20*")) and outbox() == []
    assert not set(live) & set(storage.load_evaluations()) and guardrails.load_drafts() == [] and not S.EXPORTS.exists()
    assert not set(live) & set(ResumeStore(FakeEmbed(), "fake").col.get()["ids"])
    assert intake.check_inbox(intake.fetch_gmail(gm))["new"] == [], "a purged email is not taken in again"


# ---------------- the LaTeX profile ----------------
def test_latex_profile():
    from scout.builder import Job, ResumeData, build_tex, latex_escape
    assert latex_escape(r"C# & 50% of $5 {x} ~ ^ \ _") == \
        r"C\# \& 50\% of \$5 \{x\} \textasciitilde{} \textasciicircum{} \textbackslash{} \_", "escape each character once"
    tex = build_tex(ResumeData(name="Zoya Khan", headline="FastAPI & Kafka", target_role="Backend", skills=["C#"],
                               education=["B.E."], experience=[Job(title="Engineer", company="RouteRunner",
                                                                   years="2022-now", points=["100% uptime"])]))
    assert r"FastAPI \& Kafka" in tex and r"100\% uptime" in tex and tex.count(r"\begin{document}") == 1
    assert not {"phone", "email", "address", "age"} & set(ResumeData.model_fields), "no contact fields"


# ---------------- closed jobs, blind mode, templates ----------------
def test_closed_job_takes_no_applications(home):
    from scout.jobs import close_job, reopen_job
    mail = lambda mid: gmail_msg(mid, "[TT-APPLY] Data Analyst - Cleo Closed", "cv",
                                 ("cv.docx", DOCX, word_file("SQL and Python")))
    close_job("data_analyst")
    got = intake.check_inbox(intake.fetch_gmail(FakeGmail([mail("c1")])))
    assert got["new"] == [] and "does not name one open job" in got["skipped"][0]
    reopen_job("data_analyst")
    assert len(intake.check_inbox(intake.fetch_gmail(FakeGmail([mail("c2")])))["new"]) == 1


def test_blind_mode(home):
    from scout.scoring import evaluate_new, model_text
    cv = word_file("Imran Qureshi", "Personal details", "Date of birth: 01/02/1999", "Age: 27, Male",
                   "Marital status: single", "Experience", "Support Agent, CartKart: Freshdesk; led a team of 6.",
                   "Education", "B.A., St. Joseph's College, Bengaluru")
    intake.check_inbox(intake.fetch_gmail(FakeGmail([gmail_msg("b1", "[TT-APPLY] Customer Support Lead - Imran Qureshi",
                                                                "Thanks, Imran", ("cv.docx", DOCX, cv))])))
    seen = model_text("A-01")
    for hidden in ("Imran", "Qureshi", "01/02/1999", "Age: 27", "Male", "single", "Joseph", "College", "test.person"):
        assert hidden not in seen, f"{hidden!r} reached the model"
    assert "A-01" in seen and "led a team of 6" in seen and "Freshdesk" in seen
    assert "Imran" in model_text("A-01", blind_mode=False), "SCOUT_BLIND=0 shows the name"
    llm = ScriptedEvaluator({"A-01": lambda: make_eval("A-01", 60, 30, ["Support Agent", "led a team of 6", "Freshdesk"])})
    evaluate_new(llm)
    assert storage.load_evaluations()["A-01"]["blind"] is True


def test_templates_are_editable_files(mailbox):
    d = guardrails.create_draft("A-03", "invite")
    path = S.TEMPLATES / "invite.txt"
    assert path.read_text(encoding="utf-8").startswith("Subject: {company}: interview for the {role} role")
    path.write_text("Subject: {company}: let's talk ({role})\n\nHi {name}, can we talk on Monday?\n{recruiter}\n",
                    encoding="utf-8")
    guardrails.reject(d["id"])
    e = guardrails.create_draft("A-03", "invite")
    assert e["subject"] == "Tiffin Trail: let's talk (Data Analyst)" and e["body"].startswith("Hi Sneha Kulkarni,")
    assert "Written to the outbox" in guardrails.approve(e["id"]), "an edited template is still a template"


# ---------------- acknowledgement and WITHDRAW ----------------
def test_ack_once_then_withdraw_erases(home):
    gm = FakeGmail([nine_kinds()[0]])
    got = intake.check_inbox(intake.fetch_gmail(gm))
    app_id = got["new"][0]
    assert "Written to the outbox" in got["acks"][app_id], "a live application gets the notice without approval"
    ack = guardrails.read_eml(outbox()[0])
    assert ack["to"] == "test.person@example.org" and "[TT-APPLY]" in ack["subject"]
    assert "WITHDRAW" in ack["body"] and "30 days" in ack["body"] and "A person" in ack["body"]
    assert "already" in guardrails.send_ack(app_id) and len(outbox()) == 1, "once per application"
    quoted = f"Thanks!\n\nOn Fri, 27 Nov 2026 Tiffin Trail wrote:\n> {ack['body'].replace(chr(10), chr(10) + '> ')}"
    gm.inbox += [gmail_msg("r1", f"Re: {ack['subject']}", quoted)]
    assert intake.check_inbox(intake.fetch_gmail(gm))["withdrawn"] == [], "the quoted notice is not a withdrawal"
    assert S.app_by_id(app_id)
    gm.inbox += [gmail_msg("r2", f"Re: {ack['subject']}", "WITHDRAW\n\n> the old text")]
    assert intake.check_inbox(intake.fetch_gmail(gm))["withdrawn"] == [app_id]
    assert S.app_by_id(app_id) is None and not list(S.APPS.glob(f"{app_id}*")) and outbox() == []
    from scout import pipeline
    assert any(r["action"] == "candidate_erased" for r in pipeline.audit_log()), "the erasure is in the audit log"


def test_withdraw_needs_the_same_address(mailbox):
    gm = FakeGmail([gmail_msg("w1", "Re: [TT-APPLY] we received your application", "WITHDRAW",
                              sender="Someone <sneha.03@example.com>")])
    assert intake.check_inbox(intake.fetch_gmail(gm))["withdrawn"] == [] and len(storage.load_index()) == 18, \
        "sample data can't be withdrawn by email"


# ---------------- the CLI: add a job from a JD file ----------------
def test_cli_add_job_then_intake_matches(home, tmp_path, monkeypatch, capsys):
    import argparse
    import cli
    from scout.jobs import JobSpec, Requirement, find_job
    jd = tmp_path / "jd.txt"
    jd.write_text("Kitchen Manager, Pune. You must have 3+ years running a kitchen. FSSAI certificate is a plus.",
                  encoding="utf-8")

    class FakeDrafter:
        def with_structured_output(self, schema, **kw):
            return self

        def invoke(self, messages):
            return JobSpec(title="Kitchen Manager", location="Pune", requirements=[
                Requirement(text="3+ years running a kitchen", must=True, weight=3, jd_quote="3+ years running a kitchen"),
                Requirement(text="FSSAI certificate", must=False, weight=1, jd_quote="FSSAI certificate is a plus")])
    monkeypatch.setattr(S, "make_llm", lambda: FakeDrafter())
    cli.cmd_add_job(argparse.Namespace(file=str(jd), decision="approve"))
    assert "Open: kitchen_manager (version 1)" in capsys.readouterr().out
    assert find_job("kitchen manager").id == "kitchen_manager"
    got = intake.check_inbox(intake.fetch_gmail(FakeGmail([gmail_msg(
        "k1", "[TT-APPLY] Kitchen Manager - Kiran Cook", "cv", ("cv.docx", DOCX, word_file("Ran a kitchen for 5 years")))])))
    assert S.app_by_id(got["new"][0])["job_id"] == "kitchen_manager"
