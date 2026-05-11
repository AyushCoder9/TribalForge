from __future__ import annotations

import logging
from typing import Any

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

logger = logging.getLogger(__name__)

_initialized = False


def init_tracing(
    service_name: str,
    otlp_endpoint: str | None,
    env: str = "dev",
    extra_attrs: dict[str, Any] | None = None,
) -> None:
    """Idempotent. Sets up an OTel tracer provider with OTLP gRPC exporter.

    Falls back to ConsoleSpanExporter when otlp_endpoint is empty/None.
    """
    global _initialized
    if _initialized:
        return

    resource_attrs = {
        "service.name": service_name,
        "deployment.environment": env,
    }
    if extra_attrs:
        resource_attrs.update(extra_attrs)
    resource = Resource.create(resource_attrs)

    provider = TracerProvider(resource=resource)
    if otlp_endpoint:
        provider.add_span_processor(
            BatchSpanProcessor(OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True))
        )
    else:
        logger.warning("OTLP endpoint unset; using ConsoleSpanExporter")
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))

    trace.set_tracer_provider(provider)
    _initialized = True


def shutdown_tracing() -> None:
    provider = trace.get_tracer_provider()
    if hasattr(provider, "shutdown"):
        provider.shutdown()
