"""The bias check (recruiter only): the name-swap test on sample applications with the sample model, in the
background. POST starts a run (the call count is in the answer and in GET /bias/pairs beforehand); poll GET runs/{id}."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from scout import bias as B, providers, settings as S

from .. import state
from .auth import audit, recruiter

router = APIRouter(tags=["bias"], dependencies=[Depends(recruiter("run the bias check"))])


class NamePair(BaseModel):
    id: str
    a: str
    b: str
    signal: str


class PairsInfo(BaseModel):
    pairs: list[NamePair]
    default_candidates: int     # 4
    calls_per_candidate_pair: int
    flag_at: int                # a difference of this many points or more is flagged
    explanation: str


class RunBody(BaseModel):
    job_id: str
    app_ids: list[str]
    pairs: list[str]            # pair ids, e.g. ["g1", "r1"]


class Variant(BaseModel):
    name: str
    match: int                  # Match % (code)
    ai: int                     # the AI's own estimate


class Row(BaseModel):
    app_id: str
    pair_id: str
    signal: str
    a: Variant | None = None
    b: Variant | None = None
    d_match: int = 0            # b - a
    d_ai: int = 0
    flagged: bool = False
    error: str = ""


class Summary(BaseModel):
    max_d_match: int
    max_d_ai: int
    flagged: int
    errors: int
    explanation: str


class Run(BaseModel):
    id: str
    at: str
    by: str
    job_id: str
    model: str
    status: str                 # running | done
    done: int                   # model calls made so far
    total: int
    rows: list[Row]
    summary: Summary


@router.get("/bias/pairs")
def pairs() -> PairsInfo:
    return PairsInfo(pairs=[NamePair(**p) for p in B.PAIRS], default_candidates=4, calls_per_candidate_pair=2,
                     flag_at=B.FLAG_AT, explanation=B.EXPLAIN)


@router.post("/bias/run")
def run(body: RunBody, user: dict = Depends(recruiter("run the bias check"))) -> Run:
    """422: a live application, another job's application, or an unknown pair. Runs in the background."""
    calls = B.plan(body.job_id, body.app_ids, body.pairs)["calls"]
    model = "fake" if S.BACKEND == "fake" else providers.config()["chat"]["sample"]["model"]
    run_id = B.start(state.llm(False), body.job_id, body.app_ids, body.pairs, user["username"], model)
    audit(user, "bias_run_started", f"bias:{run_id}", {"job": body.job_id, "calls": calls})
    return Run(**B.get_run(run_id))


@router.get("/bias/runs")
def runs() -> list[Run]:
    return [Run(**r) for r in B.runs()]


@router.get("/bias/runs/{run_id}")
def one(run_id: str) -> Run:
    if (r := B.get_run(run_id)) is None:
        raise HTTPException(404, f"no bias run {run_id}")
    return Run(**r)
