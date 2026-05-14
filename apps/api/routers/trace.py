from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, HTTPException
from shared.enums import AgentStepKind, SpanStatus
from shared.schemas import TraceDag, TraceNode

from apps.api.db.repos import TraceRepo
from apps.api.deps import DB

router = APIRouter(prefix="/trace", tags=["trace"])


@router.get("/{trace_id}", response_model=TraceDag)
async def get_trace(trace_id: UUID, session=DB) -> TraceDag:
    repo = TraceRepo(session)
    t = await repo.get_trace(trace_id)
    if t is None:
        raise HTTPException(status_code=404, detail="trace not found")

    spans = await repo.get_spans(trace_id)
    nodes = [
        TraceNode(
            id=s.id,
            parent_id=s.parent_span_id,
            kind=AgentStepKind(s.kind),
            name=s.name,
            status=SpanStatus(s.status),
            duration_ms=s.duration_ms,
            started_at=s.started_at,
            attrs=s.attrs or {},
            tokens_in=s.tokens_in,
            tokens_out=s.tokens_out,
            cost_usd=s.cost_usd,
        )
        for s in spans
    ]
    return TraceDag(
        trace_id=trace_id,
        query=t.query,
        diagnosis_id=t.diagnosis_id,
        nodes=nodes,
        total_duration_ms=t.total_duration_ms or 0,
        total_tokens=t.total_tokens or 0,
        total_cost_usd=t.total_cost_usd or 0.0,
    )
