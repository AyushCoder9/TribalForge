"""Provider-agnostic LLM client.

Supports OpenAI-compatible HTTP endpoints exposed by:
- **Groq** at `https://api.groq.com/openai/v1` (free tier, ~30 RPM)
- **Google Gemini** at `https://generativelanguage.googleapis.com/v1beta/openai/`
  (free tier, ~15 RPM, 1M context)
- **OpenAI** native (paid)
- **Anthropic** native (paid) — kept as fallback when ANTHROPIC_API_KEY is set
  and `LLM_BACKEND_*=anthropic`

Why one client: every provider speaks `chat/completions` with the same `messages`
shape, so we route by `backend` env var and avoid maintaining four code paths.
JSON-mode (`response_format={"type": "json_object"}`) is honoured by Groq, Gemini,
and OpenAI; for Anthropic we fall back to instructing strict JSON in the system
prompt — agents already require strict JSON output.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Literal

from openai import APIError, APIStatusError, AsyncOpenAI
from tenacity import (
    AsyncRetrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from apps.api.services.pricing import estimate_cost
from apps.api.settings import get_settings


Backend = Literal["groq", "gemini", "openai", "anthropic"]


_GROQ_BASE = "https://api.groq.com/openai/v1"
_GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/openai/"
_OPENAI_BASE = "https://api.openai.com/v1"


@dataclass(frozen=True)
class LLMRole:
    """Bundle of (backend, model, api_key) for a logical role like 'reasoner'."""

    backend: Backend
    model: str
    api_key: str | None


@lru_cache
def _client_for(backend: Backend, api_key: str | None) -> AsyncOpenAI:
    if backend == "groq":
        return AsyncOpenAI(api_key=api_key or os.environ.get("GROQ_API_KEY", ""), base_url=_GROQ_BASE)
    if backend == "gemini":
        return AsyncOpenAI(
            api_key=api_key or os.environ.get("GEMINI_API_KEY", ""), base_url=_GEMINI_BASE
        )
    if backend == "openai":
        return AsyncOpenAI(api_key=api_key or os.environ.get("OPENAI_API_KEY", ""), base_url=_OPENAI_BASE)
    if backend == "anthropic":
        # Use Anthropic's OpenAI-compat shim if present, else fall back to direct SDK call later.
        # As of late 2025, Anthropic exposes /v1/messages — not chat/completions — so we keep
        # OpenAI-compat off here and require LLM_BACKEND_* != "anthropic" unless ANTHROPIC_BASE is set.
        anthro_base = os.environ.get("ANTHROPIC_BASE", "https://api.anthropic.com/v1")
        return AsyncOpenAI(
            api_key=api_key or os.environ.get("ANTHROPIC_API_KEY", ""), base_url=anthro_base
        )
    raise ValueError(f"unknown backend: {backend}")


def resolve_role(role: Literal["reasoner", "fast"]) -> LLMRole:
    s = get_settings()
    if role == "reasoner":
        backend = s.llm_reasoner_backend
        model = s.llm_reasoner_model
    else:
        backend = s.llm_fast_backend
        model = s.llm_fast_model

    key = _api_key_for(backend)
    return LLMRole(backend=backend, model=model, api_key=key)  # type: ignore[arg-type]


def _api_key_for(backend: str) -> str | None:
    if backend == "groq":
        return os.environ.get("GROQ_API_KEY") or None
    if backend == "gemini":
        return os.environ.get("GEMINI_API_KEY") or None
    if backend == "openai":
        return os.environ.get("OPENAI_API_KEY") or None
    if backend == "anthropic":
        return os.environ.get("ANTHROPIC_API_KEY") or None
    return None


async def call_messages(
    *,
    role: Literal["reasoner", "fast"] | None = None,
    backend: Backend | None = None,
    model: str | None = None,
    api_key: str | None = None,
    system: str,
    user: str,
    max_tokens: int | None = None,
    temperature: float = 0.2,
    json_mode: bool = True,
    extra_messages: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Single dispatch entry. Pass either `role` (auto-resolves from settings)
    or explicit `backend`+`model`. Returns dict { text, tokens_in, tokens_out,
    cost_usd, backend, model }.
    """
    if backend is None or model is None:
        if role is None:
            raise ValueError("Provide role or (backend, model).")
        r = resolve_role(role)
        backend = r.backend
        model = r.model
        api_key = api_key or r.api_key

    s = get_settings()
    client = _client_for(backend, api_key)

    messages: list[dict[str, Any]] = []
    if system:
        messages.append({"role": "system", "content": system})
    if extra_messages:
        messages.extend(extra_messages)
    messages.append({"role": "user", "content": user})

    # JSON mode supported by groq/gemini/openai chat-completions.
    response_format: dict[str, str] | None = None
    if json_mode and backend in {"groq", "gemini", "openai"}:
        response_format = {"type": "json_object"}

    async for attempt in AsyncRetrying(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=8.0),
        retry=retry_if_exception_type((APIError, APIStatusError)),
        reraise=True,
    ):
        with attempt:
            kwargs: dict[str, Any] = dict(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens or s.llm_max_tokens,
            )
            if response_format is not None:
                kwargs["response_format"] = response_format
            resp = await client.chat.completions.create(**kwargs)

            choice = resp.choices[0]
            text = choice.message.content or ""
            usage = resp.usage
            tokens_in = getattr(usage, "prompt_tokens", 0) if usage else 0
            tokens_out = getattr(usage, "completion_tokens", 0) if usage else 0
            return {
                "text": text,
                "tokens_in": tokens_in,
                "tokens_out": tokens_out,
                "cost_usd": estimate_cost(backend, model, tokens_in, tokens_out),
                "backend": backend,
                "model": model,
            }

    raise RuntimeError("unreachable")
