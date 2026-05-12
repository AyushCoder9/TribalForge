from __future__ import annotations

import time
import uuid

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Generate or accept X-Request-ID; attach to response headers + state."""

    async def dispatch(self, request: Request, call_next):
        rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.state.request_id = rid
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        return response


class TimingMiddleware(BaseHTTPMiddleware):
    """Adds X-Response-Time-ms response header."""

    async def dispatch(self, request: Request, call_next):
        t0 = time.perf_counter()
        response = await call_next(request)
        dt_ms = int((time.perf_counter() - t0) * 1000)
        response.headers["X-Response-Time-ms"] = str(dt_ms)
        return response


def install_middleware(app: FastAPI) -> None:
    app.add_middleware(TimingMiddleware)
    app.add_middleware(RequestIDMiddleware)
