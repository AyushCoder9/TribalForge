from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from apps.api.db.models import EvalCaseResult, EvalRun
from apps.api.db.repos import EvalRepo
from apps.api.deps import DB

router = APIRouter(prefix="/evals", tags=["evals"])


class EvalRunOut(BaseModel):
    id: UUID
    suite: str
    git_sha: str | None
    model_reasoner: str
    model_fast: str
    started_at: datetime
    finished_at: datetime | None
    metrics: dict
    passed: bool


@router.get("/history", response_model=list[EvalRunOut])
async def history(suite: str = "golden", limit: int = 30, session=DB) -> list[EvalRunOut]:
    repo = EvalRepo(session)
    runs = await repo.history(suite=suite, limit=limit)
    return [
        EvalRunOut(
            id=r.id,
            suite=r.suite,
            git_sha=r.git_sha,
            model_reasoner=r.model_reasoner,
            model_fast=r.model_fast,
            started_at=r.started_at,
            finished_at=r.finished_at,
            metrics=r.metrics,
            passed=r.passed,
        )
        for r in runs
    ]


@router.get("/{run_id}", response_model=EvalRunOut)
async def get_run(run_id: UUID, session=DB) -> EvalRunOut:
    r = await session.get(EvalRun, run_id)
    if r is None:
        raise HTTPException(404, "eval run not found")
    return EvalRunOut(
        id=r.id,
        suite=r.suite,
        git_sha=r.git_sha,
        model_reasoner=r.model_reasoner,
        model_fast=r.model_fast,
        started_at=r.started_at,
        finished_at=r.finished_at,
        metrics=r.metrics,
        passed=r.passed,
    )
