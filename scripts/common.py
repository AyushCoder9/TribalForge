"""Shared helpers for data fetchers: polite HTTP, JSONL writers, file utils."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Iterable

import httpx

USER_AGENT = (
    "TribalForgeResearchBot/0.1 (+https://github.com/tribalforge; "
    "academic research use; respects robots.txt)"
)
DEFAULT_HEADERS = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip, deflate"}


class PoliteClient:
    """Thin httpx wrapper that enforces a per-host minimum interval (default 1s).

    Use as `async with PoliteClient() as c: r = await c.get(url)`.
    """

    def __init__(self, min_interval_s: float = 1.0, timeout: float = 30.0) -> None:
        self._client = httpx.AsyncClient(
            headers=DEFAULT_HEADERS,
            timeout=timeout,
            follow_redirects=True,
            http2=True,
        )
        self.min_interval_s = min_interval_s
        self._last_call_at: dict[str, float] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    async def __aenter__(self) -> "PoliteClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self._client.aclose()

    async def _gate(self, host: str) -> None:
        lock = self._locks.setdefault(host, asyncio.Lock())
        async with lock:
            now = asyncio.get_running_loop().time()
            last = self._last_call_at.get(host, 0.0)
            wait = self.min_interval_s - (now - last)
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_call_at[host] = asyncio.get_running_loop().time()

    async def get(self, url: str, **kwargs: Any) -> httpx.Response:
        host = httpx.URL(url).host
        await self._gate(host)
        return await self._client.get(url, **kwargs)

    async def stream_to_file(self, url: str, dest: Path) -> Path:
        host = httpx.URL(url).host
        await self._gate(host)
        dest.parent.mkdir(parents=True, exist_ok=True)
        async with self._client.stream("GET", url) as r:
            r.raise_for_status()
            with dest.open("wb") as fh:
                async for chunk in r.aiter_bytes(chunk_size=8192):
                    fh.write(chunk)
        return dest


def write_jsonl(path: str | Path, rows: Iterable[dict[str, Any]]) -> int:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with p.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, default=str, ensure_ascii=False) + "\n")
            n += 1
    return n


def append_jsonl(path: str | Path, rows: Iterable[dict[str, Any]]) -> int:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with p.open("a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, default=str, ensure_ascii=False) + "\n")
            n += 1
    return n


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    p = Path(path)
    if not p.exists():
        return []
    out: list[dict[str, Any]] = []
    with p.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            out.append(json.loads(line))
    return out
