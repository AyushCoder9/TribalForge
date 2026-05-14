"""End-to-end agent orchestrator. Composes planner -> retriever -> reasoner -> verifier
under a single trace, persists spans + diagnosis, and returns the final response.

Streaming: this orchestrator is the non-streaming variant. SSE endpoints wrap
the same steps and emit progress events between each step.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from uuid import UUID, uuid4

from shared.enums import AgentStepKind, MachineKind
from shared.schemas import (
    DiagnoseRequest,
    DiagnoseResponse,
    Diagnosis,
    RetrievalResult,
)
from tracelib import SpanCollector, reset_collector, set_trace_id, step_span

from apps.api.agents.planner import plan
from apps.api.agents.reasoner import reason
from apps.api.agents.verifier import verify
from apps.api.db.repos import (
    ChunkRepo,
    DiagnosisRepo,
    FeatureFlagRepo,
    TraceRepo,
)
from apps.api.rag.embedder import Embedder
from apps.api.rag.reranker import Reranker
from apps.api.rag.retriever import Retriever
from apps.api.services.cache import Cache
from apps.api.settings import get_settings
from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class AgentDeps:
    session: AsyncSession
    cache: Cache
    embedder: Embedder
    reranker: Reranker | None


class Agent:
    def __init__(self, deps: AgentDeps) -> None:
        self.deps = deps
        self.settings = get_settings()

    async def run(self, req: DiagnoseRequest, user_id: UUID | None = None) -> DiagnoseResponse:
        """Run the full diagnosis pipeline. Persists trace + diagnosis on commit."""
        t0 = time.perf_counter()
        trace_id = uuid4()
        set_trace_id(trace_id)
        collector = SpanCollector(trace_id=trace_id, query=req.symptom)
        reset_collector(collector)

        try:
            response = await self._inner(req, trace_id, user_id)
            return response
        finally:
            reset_collector(None)
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            await self._persist(collector, trace_id, elapsed_ms)

    async def _inner(
        self,
        req: DiagnoseRequest,
        trace_id: UUID,
        user_id: UUID | None,
    ) -> DiagnoseResponse:
        # Plan
        agent_plan, refq = await plan(
            symptom=req.symptom,
            machine_kind=req.machine_kind,
            machine_model=req.machine_model,
            context=req.context,
        )

        # Retrieve
        retriever = Retriever(
            chunk_repo=ChunkRepo(self.deps.session),
            embedder=self.deps.embedder,
            reranker=self.deps.reranker if self.settings.ff_enable_rerank else None,
        )
        retrieval: RetrievalResult = await retriever.search(
            query=refq,
            machine_kind=req.machine_kind,
        )

        if not retrieval.candidates:
            # Degenerate path: no chunks. Return low-confidence stub w/ trace.
            from shared.enums import DiagnosisConfidence

            diag = Diagnosis(
                summary="No matching documentation found.",
                confidence=DiagnosisConfidence.UNKNOWN,
                confidence_score=0.0,
                body=(
                    "The retrieval layer found no relevant manual or incident excerpts "
                    "for this machine and symptom. Ingest additional sources or broaden the query."
                ),
                steps=[],
                citations=[],
                alternative_causes=[],
            )
        else:
            # Reason
            diag = await reason(
                symptom=req.symptom,
                machine_kind=req.machine_kind.value,
                machine_model=req.machine_model,
                candidates=retrieval.candidates,
            )

            # Verify (gated by feature flag).
            if self.settings.ff_enable_verifier:
                verdict = await verify(
                    symptom=req.symptom,
                    diagnosis=diag,
                    candidates=retrieval.candidates,
                )
                diag.verifier = verdict
                # Drop bad citations
                if verdict.bad_citations:
                    diag.citations = [c for c in diag.citations if c.chunk.chunk_id not in verdict.bad_citations]
                if verdict.hallucination_detected and diag.confidence != "low":
                    # Demote confidence
                    diag.confidence_score = min(diag.confidence_score, 0.4)

        # Cost + tokens are accumulated in the collector via per-step usage().
        collector = self._collector_or_die()
        total_cost = round(sum(s.cost_usd or 0.0 for s in collector.all_spans()), 6)
        total_tokens = sum((s.tokens_in or 0) + (s.tokens_out or 0) for s in collector.all_spans())

        # Save Diagnosis row and link
        from apps.api.db.models import Diagnosis as DiagRow

        trace_repo = TraceRepo(self.deps.session)
        await trace_repo.create_trace(
            trace_id=trace_id,
            machine_kind=req.machine_kind.value,
            machine_model=req.machine_model,
            query=req.symptom,
        )

        diag_repo = DiagnosisRepo(self.deps.session)
        diag_row = DiagRow(
            trace_id=trace_id,
            machine_kind=req.machine_kind.value,
            machine_model=req.machine_model,
            symptom=req.symptom,
            summary=diag.summary,
            body=diag.body,
            confidence=diag.confidence.value,
            confidence_score=diag.confidence_score,
            steps=list(diag.steps),
            alternative_causes=list(diag.alternative_causes),
            citations=[
                {
                    "chunk_id": str(c.chunk.chunk_id),
                    "document_id": str(c.chunk.document_id),
                    "document_title": c.chunk.document_title,
                    "section_path": c.chunk.section_path,
                    "page": c.chunk.page,
                    "claim": c.claim,
                    "supports": c.supports,
                    "trust": c.chunk.trust.value if hasattr(c.chunk.trust, "value") else str(c.chunk.trust),
                }
                for c in diag.citations
            ],
            verifier=(diag.verifier.model_dump(mode="json") if diag.verifier else None),
        )
        await diag_repo.add(diag_row)

        # Update trace totals + diagnosis link.
        await trace_repo.finalize_trace(
            trace_id=trace_id,
            total_duration_ms=collector.to_dag().total_duration_ms,
            total_tokens=total_tokens,
            total_cost_usd=total_cost,
            diagnosis_id=diag_row.id,
        )

        await self.deps.session.commit()

        return DiagnoseResponse(
            diagnosis=diag,
            trace_id=trace_id,
            retrieval=retrieval,
            latency_ms=collector.to_dag().total_duration_ms,
            cost_usd=total_cost,
        )

    async def _persist(self, collector: SpanCollector, trace_id: UUID, elapsed_ms: int) -> None:
        from apps.api.db.models import AgentSpan as SpanRow

        # Best-effort: spans persist even when inner failed mid-way.
        try:
            spans = [
                SpanRow(
                    id=s.span_id,
                    trace_id=s.trace_id,
                    parent_span_id=s.parent_span_id,
                    kind=s.kind.value,
                    name=s.name,
                    status=s.status.value,
                    started_at=s.started_at,
                    ended_at=s.ended_at,
                    duration_ms=s.duration_ms,
                    attrs=s.attrs,
                    input_preview=s.input_preview,
                    output_preview=s.output_preview,
                    tokens_in=s.tokens_in,
                    tokens_out=s.tokens_out,
                    cost_usd=s.cost_usd,
                    error=s.error,
                )
                for s in collector.all_spans()
            ]
            if spans:
                self.deps.session.add_all(spans)
                await self.deps.session.commit()
        except Exception:
            await self.deps.session.rollback()

    def _collector_or_die(self) -> SpanCollector:
        from tracelib import get_collector

        c = get_collector()
        if c is None:
            raise RuntimeError("collector missing — orchestrator setup bug")
        return c
