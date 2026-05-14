from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from shared.schemas import DiagnoseRequest, DiagnoseResponse

from apps.api.agents import Agent
from apps.api.agents.orchestrator import AgentDeps
from apps.api.deps import DB, Redis_Dep
from apps.api.rag.embedder import Embedder
from apps.api.rag.reranker import Reranker
from apps.api.services.cache import Cache
from apps.api.settings import get_settings

router = APIRouter(tags=["diagnose"])


def _build_agent(session, cache: Cache) -> Agent:
    s = get_settings()
    deps = AgentDeps(
        session=session,
        cache=cache,
        embedder=Embedder(cache=cache),
        reranker=Reranker() if s.ff_enable_rerank else None,
    )
    return Agent(deps=deps)


@router.post("/diagnose", response_model=DiagnoseResponse)
async def diagnose(
    req: DiagnoseRequest,
    session=DB,
    r=Redis_Dep,
) -> DiagnoseResponse:
    cache = Cache(client=r)
    agent = _build_agent(session, cache)
    return await agent.run(req)


@router.post("/diagnose/stream")
async def diagnose_stream(
    req: DiagnoseRequest,
    session=DB,
    r=Redis_Dep,
) -> StreamingResponse:
    """SSE stream: emits a `started` event, then the final payload.

    Step-level progress is intentionally not streamed from this endpoint because
    the span collector lives in the agent's own task-local context. Clients
    that want per-step replay should fetch /trace/{trace_id} after `final`
    arrives — the DAG includes durations, tokens, and cost per node.
    """
    cache = Cache(client=r)
    agent = _build_agent(session, cache)

    async def event_stream() -> AsyncIterator[bytes]:
        yield _sse({"event": "started", "symptom": req.symptom})
        try:
            result: DiagnoseResponse = await agent.run(req)
        except Exception as e:  # noqa: BLE001
            yield _sse({"event": "error", "message": str(e)})
            return
        yield _sse({"event": "final", "payload": result.model_dump(mode="json")})

    return StreamingResponse(event_stream(), media_type="text/event-stream")


def _sse(payload: dict[str, Any]) -> bytes:
    return f"data: {json.dumps(payload, default=str)}\n\n".encode("utf-8")
