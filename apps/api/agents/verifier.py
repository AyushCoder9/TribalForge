from __future__ import annotations

import re

from shared.enums import AgentStepKind
from shared.schemas import ChunkRef, Diagnosis, VerifierVerdict
from tracelib import step_span

from apps.api.agents.prompts import VERIFIER_SYSTEM
from apps.api.agents.utils import format_sources, parse_json_object
from apps.api.services.llm_client import call_messages


_INLINE_CITE_RE = re.compile(r"\[\^(\d+)\]")


async def verify(
    symptom: str,
    diagnosis: Diagnosis,
    candidates: list[ChunkRef],
) -> VerifierVerdict:
    """LLM verifier + cheap deterministic checks."""
    # Cheap deterministic check: every inline [^N] must be in cited_indices.
    inline_idx = {int(m.group(1)) for m in _INLINE_CITE_RE.finditer(diagnosis.body)}
    cited_idx = set()
    for c in diagnosis.citations:
        # We don't keep the original 1-based index in the citation; recover by chunk match.
        try:
            i = next(j for j, ch in enumerate(candidates, start=1) if ch.chunk_id == c.chunk.chunk_id)
            cited_idx.add(i)
        except StopIteration:
            pass

    bad_inline = sorted(inline_idx - cited_idx)
    out_of_range = sorted(i for i in inline_idx if i < 1 or i > len(candidates))

    sources_blob = format_sources(candidates)
    user = (
        f"SYMPTOM: {symptom}\n\nDIAGNOSIS JSON:\n"
        f"summary: {diagnosis.summary}\n"
        f"body: {diagnosis.body[:1800]}\n"
        f"steps: {diagnosis.steps}\n\n"
        f"SOURCES (numbered, same indices as agent saw):\n{sources_blob}\n\n"
        "Return JSON verdict."
    )
    with step_span(AgentStepKind.VERIFY, "llm_verify") as sp:
        out = await call_messages(
            role="fast",
            system=VERIFIER_SYSTEM,
            user=user,
            max_tokens=512,
            temperature=0.0,
            json_mode=True,
        )
        sp.attr(backend=out["backend"], model=out["model"])
        sp.usage(tokens_in=out["tokens_in"], tokens_out=out["tokens_out"], cost_usd=out["cost_usd"])

    parsed = parse_json_object(out["text"])

    halluc = bool(parsed.get("hallucination_detected", False))
    unsupported = [str(x) for x in (parsed.get("unsupported_claims") or [])]
    bad_judge = [int(x) for x in (parsed.get("bad_citation_indices") or [])]

    # Combine deterministic + judge bad indices.
    bad_indices_combined = sorted(set(bad_inline + out_of_range + bad_judge))
    bad_uuids = []
    for i in bad_indices_combined:
        if 1 <= i <= len(candidates):
            bad_uuids.append(candidates[i - 1].chunk_id)

    return VerifierVerdict(
        hallucination_detected=halluc or bool(bad_inline) or bool(out_of_range),
        unsupported_claims=unsupported,
        bad_citations=bad_uuids,
        notes=str(parsed.get("notes") or ""),
    )
