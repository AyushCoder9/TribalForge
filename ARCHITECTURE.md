# Architecture

TribalForge is a domain-specific RAG + agent stack for industrial equipment diagnosis. Single repo, monorepo workspace (uv), Python 3.12 backend. Frontend is consumed via the HTTP API and is implemented in a separate effort.

## High-level flow

```
       ┌──────────────────────────────────────────────────────────────┐
       │                       Frontend (separate)                    │
       └─────────────────────────┬────────────────────────────────────┘
                                 │ HTTP (JSON / SSE)
                                 ▼
                         ┌────────────────┐
                         │   FastAPI API  │  apps/api
                         └──┬─────────────┘
                            │
       ┌────────────────────┼────────────────────────────────────┐
       │                    │                                    │
       ▼                    ▼                                    ▼
  Agent (planner →    Retrieval                          Trace + DAG persist
   retrieve → rerank   (BM25 + dense  ◄── pgvector ──► chunks
   → reason → verify)   + RRF + xenc)                        │
       │                                                     │
       ▼                                                     ▼
   Anthropic                                            agent_spans
   (Sonnet 4.6                                           agent_traces
    + Haiku 4.5)                                         diagnoses
```

## Components

| Component                     | Path                              | Why it exists |
| ----------------------------- | --------------------------------- | ------------- |
| FastAPI service               | `apps/api`                        | HTTP surface, lifecycle, middleware |
| Agent orchestrator            | `apps/api/agents`                 | Planner / reasoner / verifier composition |
| RAG layer                     | `apps/api/rag`                    | Chunker, embedder, reranker, hybrid retriever |
| DB layer                      | `apps/api/db`                     | SQLAlchemy models, async sessions, repos |
| Shared schemas                | `packages/shared`                 | Pydantic models reused by API + eval CLI + scripts |
| Tracelib                      | `packages/tracelib`               | OTel + in-memory DAG collector, persisted to PG |
| Evalkit                       | `packages/evalkit`                | Golden runner, metrics, regression gates, CLI |
| Worker                        | `apps/worker`                     | Stub for async ingest / RL jobs (future) |
| Scripts                       | `scripts/`                        | Data fetchers, ingest, synth, golden seed |
| Infra                         | `infra/`                          | Compose, Dockerfile, OTel collector config |

## Agent step graph

Each `/diagnose` request creates one **trace** and emits child spans:

```
trace (root)
└── plan          [Haiku, low temp, JSON]
└── retrieve
    ├── bm25      [Postgres ts_rank_cd]
    ├── dense     [pgvector cosine via HNSW]
    └── rrf-fuse  [Reciprocal Rank Fusion]
└── rerank        [BGE-reranker-v2-m3]   (skipped if flag off)
└── reason        [Sonnet, JSON, inline citations]
└── verify        [Haiku, hallucination + safety check] (skipped if flag off)
```

Every span carries: name, kind, status, started_at, ended_at, duration_ms, attrs, input/output preview, tokens_in/out, cost_usd. Persisted to `agent_spans` for replay and diff in the UI.

## Storage model

- `documents` — title, vendor/model, machine_kind, trust tier, hash, source URL
- `chunks` — hierarchical chunks of documents; columns include `embedding vector(1024)`, `tsv tsvector`, `machine_kind`, `trust`, `section_path` array, `page`
- `incidents` — captured tribal corpus rows; symptom + root_cause + fix + embedding
- `agent_traces`, `agent_spans` — execution graph
- `diagnoses` — final agent output, linked to trace
- `eval_runs`, `eval_case_results` — eval history
- `feature_flags` — runtime toggles (`enable_rerank`, `enable_verifier`, `enable_cache`)
- `users` — minimal JWT-backed identity

## Trust tiers

Citations are ranked + filtered by trust:

| Tier             | Example                                | Default behaviour |
|------------------|----------------------------------------|-------------------|
| `oem`            | Grundfos service manual                | Highest authority on specs |
| `regulator`      | OSHA / HSE / NTSB / NASA LLIS          | Authoritative for safety + failure modes |
| `vetted_expert`  | Captured tribal note, expert-promoted  | Trusted for procedure |
| `forum`          | Reddit / PracticalMachinist            | Useful but not sole citation |
| `synth`          | LLM-generated incidents (validated)    | Never sole citation; flagged as synthetic |

## Hybrid retrieval

1. BM25 against `chunks.tsv` (auto-maintained via trigger).
2. Dense ANN against `chunks.embedding` using HNSW + cosine ops.
3. RRF-fuse the two rank lists with `k=60`.
4. Optionally cross-encoder rerank top-50 → top-K via BGE-reranker-v2-m3.
5. Filter by `machine_kind` early when supplied; never relax `trust` filters at retrieval time.

## Tracing + observability

- OpenTelemetry SDK initialised in app lifespan, OTLP gRPC exporter to Jaeger (compose).
- FastAPI / SQLAlchemy / Redis / httpx instrumentors enabled.
- Parallel `SpanCollector` records the same spans as a DAG with token + cost attributes; persisted to `agent_spans` table for UI replay.
- Structured JSON logs via `structlog`, enriched with `otel_trace_id`/`otel_span_id` for correlation.

## Cost + latency control

- Cheap planner (Haiku 4.5) gates work before the expensive reasoner (Sonnet 4.6) runs.
- Reranker bounds reasoner prompt size to top-K (default 8).
- Redis caches embeddings (24h) + diagnoses (1h). Toggleable via `enable_cache` flag.
- Cost gates in evalkit fail PRs that spike `mean_cost_usd` past budget.

## Why these choices

- **Postgres + pgvector** rather than a separate vector DB: one container, one query plane, joinable to incidents + traces. Removes a moving part.
- **RRF over weighted fusion**: zero hyperparameters, robust to BM25/dense score-scale drift.
- **Trace DAG persisted to PG**: enables eval-time replay and prompt-diff analysis without external services.
- **Trust tiers as first-class data**: makes the auditable-reasoning story tangible.
- **Two-model setup (Sonnet + Haiku)**: explicit latency/cost tradeoff matches the "system design instincts" the company asks for.
