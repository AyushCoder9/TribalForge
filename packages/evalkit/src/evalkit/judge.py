"""LLM judge wrappers with strict-JSON rubrics.

Provider-agnostic: routes to Groq / Gemini / OpenAI / Anthropic via the
OpenAI-compatible AsyncOpenAI SDK. Defaults to Gemini 2.5 Flash on the free
tier for grading. Override via env:

- EVAL_JUDGE_BACKEND   one of groq | gemini | openai | anthropic   (default: gemini)
- EVAL_JUDGE_MODEL     model id                                    (default: gemini-2.5-flash)
- GROQ_API_KEY / GEMINI_API_KEY / OPENAI_API_KEY / ANTHROPIC_API_KEY
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from openai import AsyncOpenAI


_GROQ_BASE = "https://api.groq.com/openai/v1"
_GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/openai/"
_OPENAI_BASE = "https://api.openai.com/v1"
_ANTHRO_BASE = os.environ.get("ANTHROPIC_BASE", "https://api.anthropic.com/v1")


@dataclass(frozen=True)
class JudgeConfig:
    backend: str = os.environ.get("EVAL_JUDGE_BACKEND", "gemini")
    model: str = os.environ.get("EVAL_JUDGE_MODEL", "gemini-2.5-flash")
    max_tokens: int = 600
    # Free-tier providers are zero-cost; keep placeholder for paid future use.
    price_in_per_mtok: float = 0.0
    price_out_per_mtok: float = 0.0


def _base_for(backend: str) -> str:
    return {
        "groq": _GROQ_BASE,
        "gemini": _GEMINI_BASE,
        "openai": _OPENAI_BASE,
        "anthropic": _ANTHRO_BASE,
    }[backend]


def _key_for(backend: str) -> str:
    return {
        "groq": os.environ.get("GROQ_API_KEY", ""),
        "gemini": os.environ.get("GEMINI_API_KEY", ""),
        "openai": os.environ.get("OPENAI_API_KEY", ""),
        "anthropic": os.environ.get("ANTHROPIC_API_KEY", ""),
    }[backend]


@lru_cache
def _client(backend: str) -> AsyncOpenAI:
    return AsyncOpenAI(api_key=_key_for(backend), base_url=_base_for(backend))


def estimate_cost(in_tokens: int, out_tokens: int, cfg: JudgeConfig) -> float:
    return round(
        (in_tokens / 1_000_000) * cfg.price_in_per_mtok
        + (out_tokens / 1_000_000) * cfg.price_out_per_mtok,
        6,
    )


async def judge_json(
    system: str,
    user: str,
    cfg: JudgeConfig | None = None,
) -> tuple[dict[str, Any], int, int, float]:
    """Call judge, parse JSON object from response.

    Returns (parsed, tokens_in, tokens_out, cost_usd).
    """
    cfg = cfg or JudgeConfig()
    client = _client(cfg.backend)

    resp = await client.chat.completions.create(
        model=cfg.model,
        max_tokens=cfg.max_tokens,
        temperature=0.0,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},
    )

    text = resp.choices[0].message.content or ""
    parsed = _extract_json(text)
    usage = resp.usage
    usage_in = getattr(usage, "prompt_tokens", 0) if usage else 0
    usage_out = getattr(usage, "completion_tokens", 0) if usage else 0
    return parsed, usage_in, usage_out, estimate_cost(usage_in, usage_out, cfg)


def _extract_json(text: str) -> dict[str, Any]:
    """Robust JSON extraction. Tries direct parse, then first {...} block."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError(f"no JSON object found in judge output: {text[:200]}")
    return json.loads(text[start : end + 1])
