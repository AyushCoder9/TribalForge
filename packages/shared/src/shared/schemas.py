from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from shared.enums import (
    AgentStepKind,
    DiagnosisConfidence,
    DocumentKind,
    MachineKind,
    SourceTrust,
    SpanStatus,
)


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=False, str_strip_whitespace=True)


# ---------- Provenance ----------


class Provenance(_Base):
    """Where a chunk/incident came from. Always preserved end-to-end for audit."""

    source_type: DocumentKind
    source_url: str | None = None
    source_id: str | None = None  # forum thread id, OSHA report id, vendor doc id
    trust: SourceTrust
    is_synthetic: bool = False
    captured_at: datetime = Field(default_factory=datetime.utcnow)
    captured_by: str | None = None  # tech name or "auto"
    hash: str | None = None  # content hash for reproducibility


# ---------- Documents + chunks ----------


class Document(_Base):
    id: UUID = Field(default_factory=uuid4)
    title: str
    kind: DocumentKind
    machine_kind: MachineKind = MachineKind.UNKNOWN
    vendor: str | None = None
    model: str | None = None
    pages: int | None = None
    provenance: Provenance
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Chunk(_Base):
    id: UUID = Field(default_factory=uuid4)
    document_id: UUID
    parent_chunk_id: UUID | None = None
    section_path: list[str] = Field(default_factory=list)  # ["chapter 3", "section 3.2"]
    page: int | None = None
    text: str
    token_count: int
    embedding: list[float] | None = None  # dense vec (BGE-M3 → 1024)
    bm25_terms: list[str] | None = None
    machine_kind: MachineKind = MachineKind.UNKNOWN
    provenance: Provenance

    @field_validator("text")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip()


class ChunkRef(_Base):
    """Light-weight ref used inside Citation / RetrievalResult — no embedding."""

    chunk_id: UUID
    document_id: UUID
    document_title: str
    section_path: list[str]
    page: int | None
    text: str
    score: float
    trust: SourceTrust


# ---------- Incidents (tribal corpus row) ----------


class IncidentRecord(_Base):
    id: UUID = Field(default_factory=uuid4)
    machine_kind: MachineKind
    machine_model: str | None = None
    symptom: str
    root_cause: str
    fix: str
    page_refs: list[str] = Field(default_factory=list)
    duration_minutes: int | None = None
    promoted_to_corpus: bool = False
    captured_by: str | None = None
    provenance: Provenance
    created_at: datetime = Field(default_factory=datetime.utcnow)


# ---------- Agent ----------


class PlanStep(_Base):
    kind: AgentStepKind
    rationale: str
    query: str | None = None
    expected_evidence: list[str] = Field(default_factory=list)


class AgentPlan(_Base):
    steps: list[PlanStep]


class Citation(_Base):
    """Inline citation used in Diagnosis.body — supports manual or incident refs."""

    chunk: ChunkRef
    claim: str  # what the diagnosis is citing this chunk for
    supports: bool = True  # verifier may flip to False


class VerifierVerdict(_Base):
    hallucination_detected: bool
    unsupported_claims: list[str] = Field(default_factory=list)
    bad_citations: list[UUID] = Field(default_factory=list)  # citation chunk_ids
    notes: str | None = None


class Diagnosis(_Base):
    summary: str  # one-liner root cause
    confidence: DiagnosisConfidence
    confidence_score: float = Field(ge=0.0, le=1.0)
    body: str  # markdown w/ inline [^cite-N] refs
    steps: list[str]  # recommended diagnostic steps for tech
    citations: list[Citation]
    alternative_causes: list[str] = Field(default_factory=list)
    verifier: VerifierVerdict | None = None


# ---------- Retrieval ----------


class RetrievalResult(_Base):
    query: str
    candidates: list[ChunkRef]  # top-K (post-rerank)
    retrieved_total: int
    bm25_used: bool
    dense_used: bool
    rerank_used: bool
    cache_hit: bool = False


# ---------- Trace ----------


class SpanRecord(_Base):
    span_id: UUID
    parent_span_id: UUID | None
    trace_id: UUID
    kind: AgentStepKind
    name: str
    status: SpanStatus = SpanStatus.OK
    started_at: datetime
    ended_at: datetime | None = None
    duration_ms: int | None = None
    attrs: dict[str, str | int | float | bool | None] = Field(default_factory=dict)
    input_preview: str | None = None
    output_preview: str | None = None
    tokens_in: int | None = None
    tokens_out: int | None = None
    cost_usd: float | None = None
    error: str | None = None


class TraceNode(_Base):
    """One node in the trace DAG returned to clients (frontend renderable)."""

    id: UUID
    parent_id: UUID | None
    kind: AgentStepKind
    name: str
    status: SpanStatus
    duration_ms: int | None
    started_at: datetime
    attrs: dict[str, str | int | float | bool | None]
    tokens_in: int | None = None
    tokens_out: int | None = None
    cost_usd: float | None = None


class TraceDag(_Base):
    trace_id: UUID
    query: str | None
    diagnosis_id: UUID | None
    nodes: list[TraceNode]
    total_duration_ms: int
    total_tokens: int
    total_cost_usd: float


# ---------- API DTOs ----------


class DiagnoseRequest(_Base):
    machine_kind: MachineKind
    machine_model: str | None = None
    symptom: str
    context: str | None = None  # what they already tried
    stream: bool = True


class DiagnoseResponse(_Base):
    diagnosis: Diagnosis
    trace_id: UUID
    retrieval: RetrievalResult
    latency_ms: int
    cost_usd: float


# ---------- Eval ----------


class EvalCase(_Base):
    id: str
    machine_kind: MachineKind
    machine_model: str | None = None
    symptom_query: str
    expected_root_cause: str
    acceptable_alt_causes: list[str] = Field(default_factory=list)
    must_cite_doc_ids: list[str] = Field(default_factory=list)
    reasoning_steps_min: list[str] = Field(default_factory=list)
    difficulty: str = "medium"  # easy|medium|hard
    source: str | None = None


class EvalMetrics(_Base):
    retrieval_recall_at_5: float
    citation_precision: float
    diagnosis_accuracy: float
    hallucination_rate: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    mean_cost_usd: float
    n_cases: int
    n_passed: int


class EvalRunResult(_Base):
    run_id: UUID = Field(default_factory=uuid4)
    suite: str
    started_at: datetime
    finished_at: datetime
    git_sha: str | None = None
    model_reasoner: str
    model_fast: str
    metrics: EvalMetrics
    per_case: list[dict]  # raw per-case results; structured loosely
