"""Top-level pytest config + fixtures shared across unit + integration suites."""

from __future__ import annotations

import asyncio
import os
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

# Make src/ packages importable in tests without an editable install step.
ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "packages" / "shared" / "src", ROOT / "packages" / "tracelib" / "src", ROOT / "packages" / "evalkit" / "src"):
    sys.path.insert(0, str(p))

# Keep tests deterministic.
os.environ.setdefault("ANTHROPIC_API_KEY", "test-key")
os.environ.setdefault("OTEL_EXPORTER_OTLP_ENDPOINT", "")
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://tribal:tribal@localhost:5432/tribalforge")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")


@pytest.fixture(scope="session")
def event_loop() -> Iterator[asyncio.AbstractEventLoop]:
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()
