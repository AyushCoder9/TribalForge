from __future__ import annotations

from shared.enums import AgentStepKind, DiagnosisConfidence
from shared.schemas import ChunkRef, Citation, Diagnosis
from tracelib import step_span

from apps.api.agents.prompts import REASONER_SYSTEM
from apps.api.agents.utils import format_sources, parse_json_object
from apps.api.services.llm_client import call_messages
from apps.api.settings import get_settings


async def reason(
    symptom: str,
    machine_kind: str,
    machine_model: str | None,
    candidates: list[ChunkRef],
) -> Diagnosis:
    s = get_settings()
    sources_blob = format_sources(candidates)
    user = (
        f"Machine: {machine_kind} | model={machine_model or '(unknown)'}\n"
        f"Symptom: {symptom}\n\n"
        f"SOURCES (numbered):\n{sources_blob}\n\n"
        "Produce the diagnosis JSON. Cite as [^N] inline."
    )
    with step_span(AgentStepKind.REASON, "llm_reason", input_preview=symptom) as sp:
        out = await call_messages(
            role="reasoner",
            system=REASONER_SYSTEM,
            user=user,
            max_tokens=s.llm_max_tokens,
            temperature=0.1,
            json_mode=True,
        )
        sp.attr(backend=out["backend"], model=out["model"])
        sp.usage(tokens_in=out["tokens_in"], tokens_out=out["tokens_out"], cost_usd=out["cost_usd"])
        sp.output(out["text"])

    parsed = parse_json_object(out["text"])

    # Map cited indices back to chunk refs.
    indices: list[int] = [int(i) for i in (parsed.get("cited_indices") or []) if 1 <= int(i) <= len(candidates)]
    claims_by_i = {int(c["i"]): c.get("claim", "") for c in (parsed.get("citation_claims") or [])}

    citations = [
        Citation(
            chunk=candidates[i - 1],
            claim=claims_by_i.get(i, ""),
            supports=True,
        )
        for i in dict.fromkeys(indices)  # de-dup, preserve order
    ]

    raw_conf = (parsed.get("confidence") or "unknown").lower()
    try:
        confidence = DiagnosisConfidence(raw_conf)
    except ValueError:
        confidence = DiagnosisConfidence.UNKNOWN

    confidence_score = float(parsed.get("confidence_score") or 0.5)
    confidence_score = max(0.0, min(1.0, confidence_score))

    return Diagnosis(
        summary=parsed.get("summary", "").strip() or "(no summary)",
        confidence=confidence,
        confidence_score=confidence_score,
        body=parsed.get("body", "").strip(),
        steps=[str(x) for x in (parsed.get("steps") or [])],
        citations=citations,
        alternative_causes=[str(x) for x in (parsed.get("alternative_causes") or [])],
    )
