from __future__ import annotations

from collections.abc import AsyncGenerator
from functools import lru_cache

import redis.asyncio as aioredis
from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.db.session import get_session
from apps.api.settings import Settings, get_settings


async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async for s in get_session():
        yield s


@lru_cache
def _redis_pool() -> aioredis.Redis:
    s = get_settings()
    return aioredis.from_url(s.redis_url, encoding="utf-8", decode_responses=True)


async def redis_client() -> aioredis.Redis:
    return _redis_pool()


def settings_dep() -> Settings:
    return get_settings()


def request_id(request: Request) -> str:
    rid = getattr(request.state, "request_id", None)
    return rid or "unknown"


Settings_Dep = Depends(settings_dep)
DB = Depends(db_session)
Redis_Dep = Depends(redis_client)
ReqID = Depends(request_id)
