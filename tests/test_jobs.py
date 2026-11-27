"""Jobs as structured data: seed conversion, the model draft (a fake model), the code checks, confirm/version/close.
No network: the fake model returns a prepared JobDraft. Each test gets its own workspace (the conftest `home` fixture)."""
from scout import jobs as J

JD = """Delivery Operations Lead, Tiffin Trail (Bengaluru, on-site).
You will run our evening delivery shift. Must have: 4+ years in last-mile delivery operations.
Must have experience with route planning software. Nice to have: SQL."""


class FakeDraftModel:
    """with_structured_output(...).invoke(...) returns the prepared draft; records the schema and the messages."""

    def __init__(self, draft):
        self.draft, self.schema, self.calls = draft, None, []

    def with_structured_output(self, schema, **kw):
        self.schema = schema
        return self

    def invoke(self, messages):
        self.calls.append(messages)
        return self.draft.model_copy(deep=True)


def req(text, must=True, quote=None, **kw):
    return J.Requirement(text=text, must=must, jd_quote=text if quote is None else quote, **kw)


def spec(*reqs, **kw):
    return J.JobSpec(title="Delivery Operations Lead", location="Bengaluru", requirements=list(reqs), **kw)


def messages(flags):
    return " | ".join(f["message"] for f in flags)


def test_seed_jobs_load_structured(home):
    jobs = {j.id: j for j in J.load_jobs()}
    assert list(jobs) == ["backend_engineer", "data_analyst", "support_lead"]
    be = jobs["backend_engineer"]
    assert be.title == "Backend Engineer (Python)" and be.location == "Bengaluru" and be.version == 1
    assert [(r.id, r.must, r.weight) for r in be.requirements] == [
        ("r1", True, 3), ("r2", True, 3), ("r3", True, 3), ("r4", False, 1), ("r5", False, 1)]
    assert be.requirements[1].synonyms == ["FastAPI", "Django", "Flask"]
    assert be.must_haves == ["Python", "a Python web framework (FastAPI, Django or Flask)", "a SQL database"]
    assert be.nice_to_haves[0] == "Docker"
    lead = jobs["support_lead"]
    assert lead.requirements[0].min_years == 3 and lead.requirements[0].kind == "experience" and lead.min_years == 3
    assert J.check_draft(be) == [], "the seed jobs pass every check"


def test_draft_job_one_call_and_ids(home):
    llm = FakeDraftModel(spec(req("4+ years in last-mile delivery operations"), req("SQL", must=False)))
    draft = J.draft_job(llm, JD)
    assert len(llm.calls) == 1 and llm.schema is J.JobSpec
    assert [r.id for r in draft.requirements] == ["r1", "r2"] and draft.source_text == JD
    assert "<jd>" in llm.calls[0][-1][1] and "protected attribute" in llm.calls[0][0][1]


def test_invented_quote_is_flagged(home):
    draft = J.JobDraft(**spec(req("SQL", must=False), req("Python", quote="5 years of Python")).model_dump())
    draft.requirements[1].id = "r2"
    flags = J.check_draft(draft, JD)
    assert [(f["req_id"], f["level"]) for f in flags if "not in the JD" in f["message"]] == [("r2", "error")]


def test_protected_attributes_are_flagged(home):
    for text in ("age 25-30", "native English speaker", "IIT graduates"):
        flags = J.check_draft(spec(req(text)), f"We want: {text}.")
        assert any(f["level"] == "error" and "protected" in f["message"] for f in flags), text
    assert not any("protected" in f["message"] for f in J.check_draft(spec(req("manages a team of 10")), "manages a team of 10"))


def test_compound_vague_and_counts(home):
    assert "split it" in messages(J.check_draft(spec(req("Python and AWS")), "Python and AWS"))
    assert "split it" not in messages(J.check_draft(spec(req("a helpdesk tool (Zendesk, Freshdesk)")),
                                                    "a helpdesk tool (Zendesk, Freshdesk)"))
    assert "vague" in messages(J.check_draft(spec(req("good communication")), "good communication"))
    many = spec(*[req(f"skill{i}") for i in range(7)])
    assert "7 must-haves" in messages(J.check_draft(many, " ".join(f"skill{i}" for i in range(7))))
    fresh = spec(req("4+ years in last-mile delivery operations", min_years=4), freshers_ok=True)
    assert "freshers" in messages(J.check_draft(fresh, JD))


def test_confirm_then_find_job(home):
    draft = J.draft_job(FakeDraftModel(spec(req("4+ years in last-mile delivery operations"))), JD)
    job = J.confirm_job(draft, confirmed_by="Ananya")
    assert (job.id, job.status, job.version, job.confirmed_by) == ("delivery_operations_lead", "open", 1, "Ananya")
    assert J.find_job("delivery operations lead").id == job.id and job.id in [j.id for j in J.load_jobs()]
    assert "## Must-have" in job.text and job.source_text == JD
    assert (home / "workspace" / "jobs" / "delivery_operations_lead.json").is_file()


def test_requirements_edit_bumps_version_and_stales(home):
    job = J.get_job("data_analyst")
    same = J.confirm_job(job.model_copy(update={"description": "New words, same requirements."}))
    assert same.version == 1 and not J.is_stale("data_analyst", 1)
    edited = same.model_copy(deep=True)
    edited.requirements[0].weight = 2
    assert J.confirm_job(edited).version == 2
    assert J.is_stale("data_analyst", 1) and not J.is_stale("data_analyst", 2)


def test_close_and_reopen(home):
    J.close_job("support_lead")
    assert "support_lead" not in [j.id for j in J.load_jobs()] and J.find_job("Customer Support Lead") is None
    assert J.get_job("support_lead").status == "closed", "a closed job is still there for its applications"
    J.reopen_job("support_lead")
    assert J.find_job("Customer Support Lead").id == "support_lead"
