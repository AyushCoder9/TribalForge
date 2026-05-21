from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from apps.api.db.repos import FeatureFlagRepo
from apps.api.deps import DB

router = APIRouter(prefix="/admin", tags=["admin"])


class FlagOut(BaseModel):
    key: str
    enabled: bool
    description: str | None
    rollout_pct: int


class FlagPatch(BaseModel):
    enabled: bool | None = None
    rollout_pct: int | None = None


@router.get("/flags", response_model=list[FlagOut])
async def list_flags(session=DB) -> list[FlagOut]:
    repo = FeatureFlagRepo(session)
    rows = await repo.all()
    return [
        FlagOut(
            key=r.key,
            enabled=r.enabled,
            description=r.description,
            rollout_pct=r.rollout_pct,
        )
        for r in rows
    ]


@router.patch("/flags/{key}", response_model=FlagOut)
async def patch_flag(key: str, body: FlagPatch, session=DB) -> FlagOut:
    repo = FeatureFlagRepo(session)
    ff = await repo.get(key)
    if ff is None:
        raise HTTPException(404, "flag not found")
    if body.enabled is not None:
        ff.enabled = body.enabled
    if body.rollout_pct is not None:
        if not 0 <= body.rollout_pct <= 100:
            raise HTTPException(400, "rollout_pct must be 0..100")
        ff.rollout_pct = body.rollout_pct
    await session.commit()
    return FlagOut(
        key=ff.key, enabled=ff.enabled, description=ff.description, rollout_pct=ff.rollout_pct
    )
