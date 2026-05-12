"""SQLAlchemy ORM models for TribalForge.

Tables:
- documents              source documents (manuals, incidents, tribal notes)
- chunks                 hierarchical chunks w/ pgvector embedding
- incidents              captured field fixes (the tribal corpus)
- agent_traces           top-level trace record per /diagnose call
- agent_spans            DAG nodes belonging to a trace
- eval_runs              eval suite invocations
- eval_case_results      per-case rows for an eval run
- feature_flags          table-backed toggle config
- users                  simple JWT users (technician / expert / admin)
- diagnoses              stored diagnosis output for replay + capture flow
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, TSVECTOR
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from apps.api.db.base import Base, TimestampMixin, UUIDPKMixin


# ---------- Documents + Chunks ----------


class Document(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "documents"

    title: Mapped[str] = mapped_column(String(512), nullable=False)
    kind: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    machine_kind: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    vendor: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    model: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    pages: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    source_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    trust: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    extra: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    chunks: Mapped[list[Chunk]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_documents_vendor_model", "vendor", "model"),
    )


class Chunk(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "chunks"

    document_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    parent_chunk_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("chunks.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    section_path: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(1024), nullable=True)
    machine_kind: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    trust: Mapped[str] = mapped_column(String(32), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    tsv: Mapped[str | None] = mapped_column(TSVECTOR, nullable=True)

    document: Mapped[Document] = relationship(back_populates="chunks")

    __table_args__ = (
        Index(
            "ix_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        Index("ix_chunks_tsv", "tsv", postgresql_using="gin"),
        Index("ix_chunks_machine_trust", "machine_kind", "trust"),
    )


# ---------- Incidents (tribal corpus) ----------


class Incident(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "incidents"

    machine_kind: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    machine_model: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    symptom: Mapped[str] = mapped_column(Text, nullable=False)
    root_cause: Mapped[str] = mapped_column(Text, nullable=False)
    fix: Mapped[str] = mapped_column(Text, nullable=False)
    page_refs: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    promoted_to_corpus: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    captured_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    source_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    trust: Mapped[str] = mapped_column(String(32), nullable=False, default="forum")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(1024), nullable=True)
    chunk_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("chunks.id", ondelete="SET NULL"), nullable=True
    )

    __table_args__ = (
        Index(
            "ix_incidents_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )


# ---------- Diagnoses ----------


class Diagnosis(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "diagnoses"

    trace_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("agent_traces.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    machine_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    machine_model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    symptom: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[str] = mapped_column(String(16), nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    steps: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, default=list)
    alternative_causes: Mapped[list[str]] = mapped_column(
        ARRAY(String), nullable=False, default=list
    )
    citations: Mapped[list[dict]] = mapped_column(JSONB, nullable=False, default=list)
    verifier: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    captured_fix_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True
    )


# ---------- Trace + spans ----------


class AgentTrace(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "agent_traces"

    user_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    machine_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    machine_model: Mapped[str | None] = mapped_column(String(128), nullable=True)
    query: Mapped[str] = mapped_column(Text, nullable=False)
    total_duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="ok")
    diagnosis_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("diagnoses.id", ondelete="SET NULL"), nullable=True
    )
    spans: Mapped[list[AgentSpan]] = relationship(
        back_populates="trace", cascade="all, delete-orphan"
    )


class AgentSpan(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "agent_spans"

    trace_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("agent_traces.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    parent_span_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("agent_spans.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="ok")
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    attrs: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    input_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    output_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    tokens_in: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_out: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    trace: Mapped[AgentTrace] = relationship(back_populates="spans")


# ---------- Eval ----------


class EvalRun(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "eval_runs"

    suite: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    git_sha: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    model_reasoner: Mapped[str] = mapped_column(String(128), nullable=False)
    model_fast: Mapped[str] = mapped_column(String(128), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    metrics: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class EvalCaseResult(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "eval_case_results"

    run_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("eval_runs.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    case_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    scores: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    trace_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


# ---------- Feature flags ----------


class FeatureFlag(Base, TimestampMixin):
    __tablename__ = "feature_flags"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rollout_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    description: Mapped[str | None] = mapped_column(String(512), nullable=True)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)


# ---------- Users (minimal) ----------


class User(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(256), unique=True, nullable=False, index=True)
    name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="technician")
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    __table_args__ = (UniqueConstraint("email", name="uq_users_email"),)
