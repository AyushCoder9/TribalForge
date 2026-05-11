"""OpenTelemetry helpers + DAG span recording for TribalForge."""

from tracelib.collector import SpanCollector, get_collector, reset_collector
from tracelib.context import current_trace_id, set_trace_id
from tracelib.otel import init_tracing, shutdown_tracing
from tracelib.span import StepSpan, span_attrs, step_span

__all__ = [
    "SpanCollector",
    "StepSpan",
    "current_trace_id",
    "get_collector",
    "init_tracing",
    "reset_collector",
    "set_trace_id",
    "shutdown_tracing",
    "span_attrs",
    "step_span",
]
