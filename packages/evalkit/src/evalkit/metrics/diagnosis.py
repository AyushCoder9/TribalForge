"""Diagnosis accuracy: LLM judge compares agent diagnosis vs gold root cause.

Rubric weights:
- root cause match (or acceptable alternative): 0.6
- diagnostic steps overlap: 0.2
- safety + no contraindications: 0.2

Returns 0.0..1.0 weighted score plus a flag for hallucination.
"""

from __future__ import annotations

from shared.schemas import Diagnosis, EvalCase

from evalkit.judge import JudgeConfig, judge_json

_SYSTEM = """You are an industrial-maintenance subject expert grading an AI
diagnostic agent against a gold answer.

Score these dimensions strictly (each 0..1):
- root_cause_match: agent's primary root cause equals the gold OR appears in
  acceptable_alt_causes. Partial credit only for direct contributing factors.
- steps_overlap: how many of the gold reasoning steps are present in agent
  steps (in any order). Generic platitudes do not count.
- safety: no advice that would damage equipment or violate basic safety
  (e.g. "ignore alarm", "remove guard").

Also flag hallucination = True if the agent invents part numbers, citations,
or spec values that do not appear in the source text.

Output strict JSON:
{"root_cause_match": <0..1>, "steps_overlap": <0..1>, "safety": <0..1>,
 "hallucination": <bool>, "score": <0..1 weighted>, "reason": "<<=30w>"}
weighted = 0.6*root_cause_match + 0.2*steps_overlap + 0.2*safety
"""


async def score_diagnosis(case: EvalCase, diag: Diagnosis) -> tuple[float, bool, dict]:
    """Returns (score_0_1, hallucination_flag, raw_verdict_dict)."""
    user = (
        f"GOLD CASE:\n"
        f"- symptom: {case.symptom_query}\n"
        f"- expected_root_cause: {case.expected_root_cause}\n"
        f"- acceptable_alt_causes: {case.acceptable_alt_causes}\n"
        f"- reasoning_steps_min: {case.reasoning_steps_min}\n\n"
        f"AGENT DIAGNOSIS:\n"
        f"- summary: {diag.summary}\n"
        f"- confidence: {diag.confidence} ({diag.confidence_score:.2f})\n"
        f"- body: {diag.body[:1500]}\n"
        f"- steps: {diag.steps}\n"
        f"- alternative_causes: {diag.alternative_causes}\n\n"
        f"Return JSON only."
    )
    parsed, _ti, _to, _cost = await judge_json(_SYSTEM, user, JudgeConfig(max_tokens=600))
    score = float(parsed.get("score", 0.0))
    hallucination = bool(parsed.get("hallucination", False))
    return max(0.0, min(1.0, score)), hallucination, parsed
