from __future__ import annotations

from fastapi import APIRouter, status
from pydantic import BaseModel
from sqlalchemy import text

from apps.api.deps import DB, Redis_Dep

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: str
    db: str
    redis: str


@router.get("/healthz", status_code=status.HTTP_200_OK, response_model=HealthResponse)
async def healthz(session=DB, r=Redis_Dep) -> HealthResponse:
    try:
        await session.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception as e:
        db_status = f"error: {e}"

    try:
        await r.ping()
        redis_status = "ok"
    except Exception as e:
        redis_status = f"error: {e}"

    overall = "ok" if db_status == "ok" and redis_status == "ok" else "degraded"
    return HealthResponse(status=overall, db=db_status, redis=redis_status)


@router.get("/readyz")
async def readyz() -> dict[str, str]:
    return {"status": "ready"}
