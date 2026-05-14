from __future__ import annotations

from shared.enums import AgentStepKind, MachineKind
from shared.schemas import AgentPlan, PlanStep
from tracelib import step_span

from apps.api.agents.prompts import PLANNER_SYSTEM
from apps.api.agents.utils import parse_json_object
from apps.api.services.llm_client import call_messages


async def plan(
    symptom: str,
    machine_kind: MachineKind,
    machine_model: str | None,
    context: str | None,
) -> tuple[AgentPlan, str]:
    """Returns (plan, reformulated_query)."""
    user = (
        f"Machine: {machine_kind.value} | model={machine_model or '(unknown)'}\n"
        f"Symptom: {symptom}\n"
        f"What tech already tried: {context or '(none)'}\n\n"
        "Emit the diagnostic plan as JSON."
    )
    with step_span(AgentStepKind.PLAN, "llm_plan", input_preview=user) as sp:
        out = await call_messages(
            role="fast",
            system=PLANNER_SYSTEM,
            user=user,
            max_tokens=512,
            temperature=0.0,
            json_mode=True,
        )
        sp.attr(backend=out["backend"], model=out["model"])
        sp.usage(tokens_in=out["tokens_in"], tokens_out=out["tokens_out"], cost_usd=out["cost_usd"])
        sp.output(out["text"])

    parsed = parse_json_object(out["text"])
    refq: str = parsed.get("reformulated_query") or symptom

    steps = [
        PlanStep(
            kind=AgentStepKind(item["kind"]),
            rationale=item.get("rationale", ""),
            query=item.get("query"),
            expected_evidence=item.get("expected_evidence") or [],
        )
        for item in parsed.get("steps", [])
    ]
    return AgentPlan(steps=steps), refq
