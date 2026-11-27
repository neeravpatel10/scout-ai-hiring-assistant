"""Offline tests for scout/storage.py (SQLite) and scout/pipeline.py. Synthetic people only; each test gets its own
empty workspace from conftest's `home` fixture, so workspace/scout.db is a fresh file every time."""
import json
import threading

import pytest

from scout import settings as S, storage


def app(app_id, name="Test Person", job="backend_engineer", sender="", source="sample"):
    return {"id": app_id, "name": name, "job_id": job, "role": "Backend Engineer", "applied": "Tue 11:00",
            "source": source, "msg_id": f"m-{app_id}", "resume": f"{app_id}_resume.pdf", "sender": sender}


def test_dedupe_by_normalised_email(home):
    storage.save_application(app("A-01", "Sneha Rao", sender="Scout.Test.Applicant@gmail.com"))
    storage.save_application(app("A-02", "Sneha Rao", job="delivery_ops_analyst", sender="scouttestapplicant+jobs@GMAIL.com"))
    storage.save_application(app("A-03", "Ravi K", sender="ravi.k@example.com"))
    storage.save_application(app("A-04", "Ravi K", sender="ravik@example.com"))   # not Gmail: the dot matters
    ids = {a["id"]: a["candidate_id"] for a in storage.load_index()}
    assert ids["A-01"] == ids["A-02"], "Gmail dots and +tags name the same inbox"
    assert len({ids["A-01"], ids["A-03"], ids["A-04"]}) == 3
    assert storage.normalise_email("A.B+x@googlemail.com") == "ab@gmail.com"
    assert storage.normalise_email("") == ""


def test_sender_read_from_saved_email(home):
    """When the dict has no sender, the From line of workspace/applications/A-NN.md is used (what intake writes)."""
    S.APPS.mkdir(parents=True)
    for i in ("A-01", "A-02"):
        (S.APPS / f"{i}.md").write_text("From: Asha <asha.m@example.com>\nSubject: x\n\nhi", encoding="utf-8")
        storage.save_application(app(i, "Asha M"))
    a, b = storage.load_index()
    assert a["candidate_id"] == b["candidate_id"]


def test_same_shapes_as_the_json_files(home):
    a = app("A-01", sender="t@example.com")
    storage.save_index([a])
    got = storage.app_by_id("A-01")
    assert {k: got[k] for k in a} == a and got["stage"] == "new" and got["candidate_id"] == "C-0001"
    storage.save_application(got | {"name": "Renamed", "stage": "hired"})       # stage is never set here
    assert storage.app_by_id("A-01")["name"] == "Renamed" and storage.app_by_id("A-01")["stage"] == "new"
    ev = {"app_id": "A-01", "overall": 71, "must_haves": [{"skill": "Python", "met": True}], "job_id": "backend_engineer"}
    storage.save_evaluation("A-01", ev, job_version=2)
    assert storage.load_evaluations() == {"A-01": ev | {"job_version": 2}}
    d = {"id": "D-001", "app_id": "A-01", "kind": "invite", "subject": "s", "body": "b", "status": "pending"}
    storage.save_draft(d)
    storage.save_drafts([d | {"status": "approved", "decided": "now"}])
    assert storage.load_drafts() == [d | {"status": "approved", "decided": "now"}]
    storage.mark_seen(["m1", "m2"])
    storage.save_seen(["m2", "m3"])
    assert storage.seen_ids() == {"m1", "m2", "m3"} and storage.load_seen() == ["m1", "m2", "m3"]
    assert storage.app_by_id("nope") is None


def test_quotes_are_data_not_sql(home):
    storage.save_application(app("A-01", name="O'Brien'); DROP TABLE applications;--"))
    assert storage.load_index()[0]["name"].startswith("O'Brien")


def test_delete_cascades(home):
    storage.save_application(app("A-01", sender="x@example.com"))
    storage.save_evaluation("A-01", {"overall": 1})
    storage.save_draft({"id": "D-001", "app_id": "A-01", "kind": "reject", "status": "pending"})
    storage.delete_applications(["A-01"])
    assert storage.load_index() == [] and storage.load_evaluations() == {} and storage.load_drafts() == []
    assert storage.rows("SELECT * FROM candidates") == [], "a candidate with no application left is deleted"


def test_old_json_workspace_is_imported(home):
    S.WORK.mkdir(parents=True)
    S.INDEX.write_text(json.dumps([app("A-01", sender="a@example.com")]), encoding="utf-8")
    S.EVALS.write_text(json.dumps({"A-01": {"overall": 50}}), encoding="utf-8")
    S.SEEN.write_text(json.dumps(["m-A-01"]), encoding="utf-8")
    assert [a["id"] for a in storage.load_index()] == ["A-01"]
    assert storage.load_evaluations()["A-01"]["overall"] == 50 and storage.seen_ids() == {"m-A-01"}


def test_two_writers_do_not_lose_rows(home):
    """The watcher and a dashboard click write at the same time: every row from both threads must be there."""
    errors = []

    def writer(prefix):
        try:
            for k in range(25):
                storage.save_application(app(f"{prefix}-{k:02d}", sender="same.person@example.com"))
                storage.mark_seen([f"{prefix}{k}"])
        except Exception as e:          # noqa: BLE001 - reported by the assert below
            errors.append(e)
    threads = [threading.Thread(target=writer, args=(p,)) for p in ("A", "B")]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert len(storage.load_index()) == 50 and len(storage.seen_ids()) == 50
    assert len({a["candidate_id"] for a in storage.load_index()}) == 1, "one email, one candidate, even when racing"


# ---------------- pipeline ----------------
from scout import pipeline as P  # noqa: E402


@pytest.fixture
def three(home):
    """Three synthetic applications to one job (two from the same person) with files on disk."""
    S.APPS.mkdir(parents=True)
    S.OUTBOX.mkdir(parents=True)
    for i, (name, sender) in {"A-01": ("Meera Iyer", "scout.test.meera@gmail.com"), "A-02": ("Meera Iyer", "scouttestmeera@gmail.com"),
                              "A-03": ("Kabir Shah", "kabir@example.com")}.items():
        (S.APPS / f"{i}.md").write_text(f"From: {name} <{sender}>\n\nresume text of {name}", encoding="utf-8")
        (S.APPS / f"{i}_resume.pdf").write_bytes(b"%PDF fake")
        (S.OUTBOX / f"20261127_{i}_invite.eml").write_text("To: x", encoding="utf-8")
        storage.save_application(app(i, name, sender=sender))
    return home


def test_a_reject_needs_a_reason(three):
    with pytest.raises(ValueError):
        P.move("A-03", "rejected")
    with pytest.raises(ValueError):
        P.move("A-03", "rejected", reason="I just don't like it")      # not on the list, not "other: ..."
    with pytest.raises(ValueError):
        P.move("A-03", "withdrawn")
    with pytest.raises(ValueError):
        P.move("A-03", "nowhere")
    assert P.stage("A-03") == "new" and P.history("A-03") == []
    P.move("A-03", "rejected", reason="missing must-have")
    assert P.stage("A-03") == "rejected"


def test_history_in_order(three):
    for s in ("screened", "shortlisted", "interview"):
        P.move("A-03", s)
    P.move("A-03", "interview")                                       # same stage: nothing recorded
    h = P.history("A-03")
    assert [(e["from_stage"], e["to_stage"]) for e in h] == [("new", "screened"), ("screened", "shortlisted"),
                                                             ("shortlisted", "interview")]
    assert storage.app_by_id("A-03")["stage"] == "interview"


def test_a_note_is_redacted(three):
    P.add_note("A-01", "Call her on +91 90000 11111 or mail meera.iyer@example.com; DOB 01/02/1999. Strong SQL.")
    body = P.notes("A-01")[0]["body"]
    assert "11111" not in body and "@" not in body and "1999" not in body and "Strong SQL." in body


def test_the_audit_holds_no_names_or_emails(three):
    P.move("A-01", "screened")
    P.move("A-01", "rejected", reason="other: Meera Iyer meera.iyer@example.com said no")
    P.add_note("A-01", "Meera Iyer is great")
    P.audit("evaluated", "app:A-01", {"score": 71, "name": "Meera Iyer", "email": "meera.iyer@example.com",
                                      "text": "resume text of Meera Iyer", "ids": ["A-01", "A-02"]})
    log = P.audit_log()
    dump = json.dumps(log).lower()
    assert "meera" not in dump and "kabir" not in dump and "@" not in dump and "resume text" not in dump
    assert log[0]["detail"]["score"] == 71 and log[0]["detail"]["ids"] == ["A-01", "A-02"]
    assert {r["action"] for r in log} == {"stage_changed", "note_added", "evaluated"}


def test_erase_removes_everything_and_keeps_the_audit_row(three):
    cid = P.candidate_of("A-01")["id"]
    assert P.candidate_of("A-02")["id"] == cid and [a["id"] for a in P.applications_of(cid)] == ["A-01", "A-02"]
    storage.save_evaluation("A-01", {"overall": 60})
    storage.save_draft({"id": "D-001", "app_id": "A-02", "kind": "invite", "status": "pending"})
    P.move("A-01", "screened")
    P.add_note("A-02", "ok")
    got = P.erase_candidate(cid)
    assert got["applications"] == ["A-01", "A-02"] and got["files"] == 6
    assert [a["id"] for a in storage.load_index()] == ["A-03"], "the other candidate stays"
    assert storage.load_evaluations() == {} and storage.load_drafts() == [] and P.notes("A-02") == []
    assert P.history("A-01") == [] and storage.get_candidate(cid) is None
    assert sorted(p.name for p in S.APPS.iterdir()) == ["A-03.md", "A-03_resume.pdf"]
    assert [p.name for p in S.OUTBOX.iterdir()] == ["20261127_A-03_invite.eml"]
    erased = [r for r in P.audit_log() if r["action"] == "candidate_erased"]
    assert len(erased) == 1 and erased[0]["entity"] == f"candidate:{cid}"
    assert "meera" not in json.dumps(P.audit_log()).lower()
    with pytest.raises(ValueError):
        P.erase_candidate(cid)


def test_possible_duplicates(three):
    storage.save_application(app("A-04", "Kabir  Shah", sender="kabir.shah@example.com"))
    dups = P.possible_duplicates()
    assert ("A-01", "A-02", "same email") in dups and ("A-03", "A-04", "similar name") in dups
    assert not any({"A-01", "A-03"} <= {a, b} for a, b, _ in dups)


def test_funnel_counts(three):
    storage.save_application(app("A-09", "Other Job", job="delivery_ops_analyst", sender="o@example.com"))
    P.move("A-01", "screened")
    P.move("A-02", "rejected", reason="duplicate")
    f = P.funnel("backend_engineer")
    assert f["new"] == 1 and f["screened"] == 1 and f["rejected"] == 1 and sum(f.values()) == 3
    assert list(f) == P.STAGES and P.funnel("delivery_ops_analyst")["new"] == 1
