"""Redis cache wrappers for embeddings + agent answers.

Key schema:
- emb:{hash(text)}      -> JSON list[float] (TTL = embedding TTL)
- diag:{hash(payload)}  -> JSON DiagnoseResponse (TTL = query TTL)
- rerank:{hash(...)}    -> JSON rerank scores (TTL = embedding TTL)
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

import redis.asyncio as aioredis

from apps.api.settings import get_settings


def _hash(*parts: str) -> str:
    h = hashlib.blake2b(digest_size=16)
    for p in parts:
        h.update(p.encode("utf-8", errors="ignore"))
        h.update(b"\x00")
    return h.hexdigest()


class Cache:
    def __init__(self, client: aioredis.Redis) -> None:
        self.c = client
        self.settings = get_settings()

    # -- embedding cache --

    async def get_embedding(self, text: str, model: str) -> list[float] | None:
        if not self.settings.ff_enable_cache:
            return None
        raw = await self.c.get(f"emb:{model}:{_hash(text)}")
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    async def set_embedding(self, text: str, model: str, vec: list[float]) -> None:
        if not self.settings.ff_enable_cache:
            return
        await self.c.set(
            f"emb:{model}:{_hash(text)}",
            json.dumps(vec),
            ex=self.settings.cache_ttl_embedding,
        )

    # -- diagnosis cache (idempotent same-input replays) --

    @staticmethod
    def diag_key(payload: dict[str, Any]) -> str:
        canon = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return f"diag:{_hash(canon)}"

    async def get_diagnosis(self, key: str) -> dict[str, Any] | None:
        if not self.settings.ff_enable_cache:
            return None
        raw = await self.c.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    async def set_diagnosis(self, key: str, payload: dict[str, Any]) -> None:
        if not self.settings.ff_enable_cache:
            return
        await self.c.set(key, json.dumps(payload), ex=self.settings.cache_ttl_query)
