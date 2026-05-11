"""Citation precision: fraction of citations whose cited chunk actually supports
its accompanying claim. LLM judge with strict JSON rubric.
"""

from __future__ import annotations

from shared.schemas import Citation

from evalkit.judge import JudgeConfig, judge_json

_SYSTEM = """You are a strict citation auditor. For each (claim, source_excerpt)
pair, decide whether the source directly supports the claim.

Rules:
- "supports" = True only if the source text contains specific evidence for the claim.
- Tangential, generic, or off-topic excerpts -> False.
- Numeric / spec claims require matching numeric content in the source.

Output strict JSON: {"results": [{"i": <int>, "supports": <bool>, "reason": "<<=20w>"}]}
No prose outside JSON."""


async def score_citation_precision(citations: list[Citation]) -> tuple[float, list[dict]]:
    """Returns (precision_in_0_1, per_citation_verdicts)."""
    if not citations:
        return 1.0, []

    pairs = [
        {"i": i, "claim": c.claim, "source_excerpt": c.chunk.text[:500]}
        for i, c in enumerate(citations)
    ]
    user = (
        "Audit each pair. Decide if source_excerpt supports the claim.\n\n"
        f"Pairs:\n{pairs}\n\nReturn JSON only."
    )

    parsed, _ti, _to, _cost = await judge_json(_SYSTEM, user, JudgeConfig(max_tokens=600))
    results = parsed.get("results", [])
    if not results:
        return 0.0, []

    supports = sum(1 for r in results if r.get("supports") is True)
    precision = supports / len(citations)
    return precision, results
