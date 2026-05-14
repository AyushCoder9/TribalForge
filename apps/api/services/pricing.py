"""Estimate per-call cost for tracing + cost gates.

Pricing per million tokens. Free-tier providers (Groq Llama, Gemini Flash on
free tier) priced at zero so cost gates pass while still emitting tokens_in/out
attributes for visibility.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TokenPrice:
    in_per_mtok: float
    out_per_mtok: float


# Table key: (backend, model_prefix). Match by startswith on model name so we
# accept versioned variants (gemini-2.5-flash, gemini-2.5-flash-001, etc).
_PRICES: dict[tuple[str, str], TokenPrice] = {
    # ---- Groq (free tier — kept at zero) ----
    ("groq", "llama-3.1-8b"): TokenPrice(0.0, 0.0),
    ("groq", "llama-3.1-70b"): TokenPrice(0.0, 0.0),
    ("groq", "llama-3.3-70b"): TokenPrice(0.0, 0.0),
    ("groq", "llama-4"): TokenPrice(0.0, 0.0),
    ("groq", "mixtral"): TokenPrice(0.0, 0.0),
    # ---- Gemini (free tier — kept at zero) ----
    ("gemini", "gemini-2.5-flash"): TokenPrice(0.0, 0.0),
    ("gemini", "gemini-2.0-flash"): TokenPrice(0.0, 0.0),
    ("gemini", "gemini-1.5-flash"): TokenPrice(0.0, 0.0),
    ("gemini", "gemini-1.5-pro"): TokenPrice(0.0, 0.0),
    # ---- OpenAI (paid; nominal placeholders) ----
    ("openai", "gpt-4o-mini"): TokenPrice(0.15, 0.60),
    ("openai", "gpt-4o"): TokenPrice(2.50, 10.0),
    # ---- Anthropic (paid; placeholders) ----
    ("anthropic", "claude-haiku"): TokenPrice(0.80, 4.0),
    ("anthropic", "claude-sonnet"): TokenPrice(3.0, 15.0),
    ("anthropic", "claude-opus"): TokenPrice(15.0, 75.0),
}


def estimate_cost(backend: str, model: str, tokens_in: int, tokens_out: int) -> float:
    price = TokenPrice(0.0, 0.0)
    model_low = model.lower()
    for (bk, prefix), p in _PRICES.items():
        if bk == backend and model_low.startswith(prefix):
            price = p
            break
    return round(
        (tokens_in / 1_000_000) * price.in_per_mtok
        + (tokens_out / 1_000_000) * price.out_per_mtok,
        6,
    )
