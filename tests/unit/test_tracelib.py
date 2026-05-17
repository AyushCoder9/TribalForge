from __future__ import annotations

from uuid import uuid4

from shared.enums import AgentStepKind, SpanStatus
from tracelib.collector import SpanCollector


def test_collector_dag_is_serializable() -> None:
    c = SpanCollector(trace_id=uuid4(), query="pump rattling")
    s1 = c.start_span(AgentStepKind.PLAN, "plan")
    c.end_span(s1.span_id, tokens_in=10, tokens_out=20, cost_usd=0.001)
    s2 = c.start_span(AgentStepKind.RETRIEVE, "bm25")
    c.end_span(s2.span_id, attrs={"n_results": 5})

    dag = c.to_dag()
    assert dag.trace_id == c.trace_id
    assert len(dag.nodes) == 2
    plan = next(n for n in dag.nodes if n.kind is AgentStepKind.PLAN)
    assert plan.tokens_in == 10
    assert plan.cost_usd == 0.001
    retrieve = next(n for n in dag.nodes if n.kind is AgentStepKind.RETRIEVE)
    assert retrieve.attrs["n_results"] == 5
    assert dag.total_cost_usd == 0.001


def test_collector_nested_parent_chain() -> None:
    c = SpanCollector(trace_id=uuid4())
    outer = c.start_span(AgentStepKind.REASON, "outer")
    inner = c.start_span(AgentStepKind.TOOL_CALL, "inner")
    c.end_span(inner.span_id, status=SpanStatus.OK)
    c.end_span(outer.span_id, status=SpanStatus.OK)

    dag = c.to_dag()
    inner_node = next(n for n in dag.nodes if n.name == "inner")
    outer_node = next(n for n in dag.nodes if n.name == "outer")
    assert inner_node.parent_id == outer_node.id
