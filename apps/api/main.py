from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from tracelib import init_tracing, shutdown_tracing

from apps.api.log import configure_logging, get_logger
from apps.api.middleware import install_middleware
from apps.api.routers import admin as admin_router
from apps.api.routers import diagnose as diagnose_router
from apps.api.routers import eval as eval_router
from apps.api.routers import health as health_router
from apps.api.routers import incident as incident_router
from apps.api.routers import trace as trace_router
from apps.api.settings import get_settings

settings = get_settings()
configure_logging(settings.log_level, settings.app_env)
log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_tracing(
        service_name=settings.otel_service_name,
        otlp_endpoint=settings.otel_exporter_otlp_endpoint,
        env=settings.app_env,
    )
    log.info("startup", env=settings.app_env)
    try:
        yield
    finally:
        shutdown_tracing()
        log.info("shutdown")


limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[f"{settings.rate_limit_per_minute}/minute"],
)

app = FastAPI(
    title="TribalForge API",
    version="0.1.0",
    description="Domain-specific RAG agent for industrial equipment diagnosis.",
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-Response-Time-ms"],
)
install_middleware(app)


@app.exception_handler(RateLimitExceeded)
async def _rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"error": "rate_limit_exceeded", "detail": str(exc)},
    )


app.include_router(health_router.router)
app.include_router(diagnose_router.router)
app.include_router(trace_router.router)
app.include_router(incident_router.router)
app.include_router(eval_router.router)
app.include_router(admin_router.router)

FastAPIInstrumentor().instrument_app(app)
