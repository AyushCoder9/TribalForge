"""In-memory span collector wired alongside OTel spans.

Why a parallel collector: OTel spans go to Jaeger for ops visibility. The same
spans, structured as a DAG with input/output previews + token counts + cost,
get persisted to Postgres for replay + diff in the UI and for eval-time
trace inspection. Single source of truth -> the collector wraps OTel.
"""

from __future__ import annotations

from contextvars import ContextVar
from uuid import UUID, uuid4

from shared.enums import AgentStepKind, SpanStatus
from shared.schemas import SpanRecord, TraceDag, TraceNode


class SpanCollector:
    """Records spans for the current trace into a flat list; serializes to DAG."""

    def __init__(self, trace_id: UUID, query: str | None = None) -> None:
        self.trace_id = trace_id
        self.query = query
        self._spans: dict[UUID, SpanRecord] = {}
        self._stack: list[UUID] = []  # current parent stack (LIFO)

    @property
    def current_parent_id(self) -> UUID | None:
        return self._stack[-1] if self._stack else None

    def start_span(
        self,
        kind: AgentStepKind,
        name: str,
        input_preview: str | None = None,
    ) -> SpanRecord:
        from datetime import datetime

        span_id = uuid4()
        rec = SpanRecord(
            span_id=span_id,
            parent_span_id=self.current_parent_id,
            trace_id=self.trace_id,
            kind=kind,
            name=name,
            status=SpanStatus.OK,
            started_at=datetime.utcnow(),
            input_preview=input_preview[:500] if input_preview else None,
        )
        self._spans[span_id] = rec
        self._stack.append(span_id)
        return rec

    def end_span(
        self,
        span_id: UUID,
        *,
        status: SpanStatus = SpanStatus.OK,
        output_preview: str | None = None,
        attrs: dict | None = None,
        tokens_in: int | None = None,
        tokens_out: int | None = None,
        cost_usd: float | None = None,
        error: str | None = None,
    ) -> None:
        from datetime import datetime

        rec = self._spans[span_id]
        rec.ended_at = datetime.utcnow()
        rec.duration_ms = int((rec.ended_at - rec.started_at).total_seconds() * 1000)
        rec.status = status
        if output_preview:
            rec.output_preview = output_preview[:500]
        if attrs:
            rec.attrs.update(attrs)
        if tokens_in is not None:
            rec.tokens_in = tokens_in
        if tokens_out is not None:
            rec.tokens_out = tokens_out
        if cost_usd is not None:
            rec.cost_usd = cost_usd
        if error:
            rec.error = error

        if self._stack and self._stack[-1] == span_id:
            self._stack.pop()

    def all_spans(self) -> list[SpanRecord]:
        return list(self._spans.values())

    def to_dag(self, diagnosis_id: UUID | None = None) -> TraceDag:
        nodes = [
            TraceNode(
                id=s.span_id,
                parent_id=s.parent_span_id,
                kind=s.kind,
                name=s.name,
                status=s.status,
                duration_ms=s.duration_ms,
                started_at=s.started_at,
                attrs=s.attrs,
                tokens_in=s.tokens_in,
                tokens_out=s.tokens_out,
                cost_usd=s.cost_usd,
            )
            for s in self._spans.values()
        ]
        return TraceDag(
            trace_id=self.trace_id,
            query=self.query,
            diagnosis_id=diagnosis_id,
            nodes=nodes,
            total_duration_ms=sum(n.duration_ms or 0 for n in nodes),
            total_tokens=sum((n.tokens_in or 0) + (n.tokens_out or 0) for n in nodes),
            total_cost_usd=round(sum(n.cost_usd or 0.0 for n in nodes), 6),
        )


_collector_var: ContextVar[SpanCollector | None] = ContextVar("collector", default=None)


def get_collector() -> SpanCollector | None:
    return _collector_var.get()


def reset_collector(collector: SpanCollector | None) -> None:
    _collector_var.set(collector)
