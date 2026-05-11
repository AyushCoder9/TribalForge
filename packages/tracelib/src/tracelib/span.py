from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from opentelemetry import trace
from opentelemetry.trace import Span

from shared.enums import AgentStepKind, SpanStatus

from tracelib.collector import SpanCollector, get_collector

_tracer = trace.get_tracer("tribalforge")


def span_attrs(span: Span, **kwargs: Any) -> None:
    """Set OTel span attributes, stringifying complex values safely."""
    for k, v in kwargs.items():
        if v is None:
            continue
        if isinstance(v, str | int | float | bool):
            span.set_attribute(k, v)
        else:
            span.set_attribute(k, str(v))


class StepSpan:
    """Context manager that records to BOTH OTel AND the in-memory DAG collector."""

    def __init__(
        self,
        kind: AgentStepKind,
        name: str,
        input_preview: str | None = None,
    ) -> None:
        self.kind = kind
        self.name = name
        self.input_preview = input_preview
        self._otel_cm: Any | None = None
        self._otel_span: Span | None = None
        self._dag_span_id: Any = None
        self._collector: SpanCollector | None = None
        self._output_preview: str | None = None
        self._attrs: dict[str, Any] = {}
        self._tokens_in: int | None = None
        self._tokens_out: int | None = None
        self._cost_usd: float | None = None
        self._status: SpanStatus = SpanStatus.OK
        self._error: str | None = None

    def __enter__(self) -> StepSpan:
        self._otel_cm = _tracer.start_as_current_span(f"{self.kind}:{self.name}")
        self._otel_span = self._otel_cm.__enter__()
        if self.input_preview:
            span_attrs(self._otel_span, input_preview=self.input_preview[:500])
        self._collector = get_collector()
        if self._collector is not None:
            rec = self._collector.start_span(self.kind, self.name, self.input_preview)
            self._dag_span_id = rec.span_id
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        if exc is not None:
            self._status = SpanStatus.ERROR
            self._error = f"{exc_type.__name__}: {exc}"
            if self._otel_span is not None:
                self._otel_span.record_exception(exc)
                self._otel_span.set_status(trace.Status(trace.StatusCode.ERROR, str(exc)))

        if self._otel_span is not None and self._attrs:
            span_attrs(self._otel_span, **self._attrs)

        if self._collector is not None and self._dag_span_id is not None:
            self._collector.end_span(
                self._dag_span_id,
                status=self._status,
                output_preview=self._output_preview,
                attrs=self._attrs,
                tokens_in=self._tokens_in,
                tokens_out=self._tokens_out,
                cost_usd=self._cost_usd,
                error=self._error,
            )

        if self._otel_cm is not None:
            self._otel_cm.__exit__(exc_type, exc, tb)
        # Do not suppress exception.
        return False

    def attr(self, **kwargs: Any) -> None:
        self._attrs.update({k: v for k, v in kwargs.items() if v is not None})

    def output(self, preview: str) -> None:
        self._output_preview = preview[:500]

    def usage(
        self,
        tokens_in: int | None = None,
        tokens_out: int | None = None,
        cost_usd: float | None = None,
    ) -> None:
        if tokens_in is not None:
            self._tokens_in = tokens_in
        if tokens_out is not None:
            self._tokens_out = tokens_out
        if cost_usd is not None:
            self._cost_usd = cost_usd


@contextmanager
def step_span(
    kind: AgentStepKind,
    name: str,
    input_preview: str | None = None,
) -> Iterator[StepSpan]:
    """Yields a StepSpan recording to OTel + DAG collector."""
    with StepSpan(kind, name, input_preview) as s:
        yield s
