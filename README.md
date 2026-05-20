<div align="center">

<img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&size=28&duration=2800&pause=900&color=2563EB&center=true&vCenter=true&width=720&lines=TribalForge;Auditable+AI+for+industrial+diagnosis;Provenance+on+every+claim.;Eval-gated+on+every+merge." alt="TribalForge" />

<br/>

**Domain-specific RAG + agent stack for industrial equipment diagnosis.**
Field techs describe a symptom — TribalForge returns a stepped diagnosis with citations from real OEM manuals and a replayable trace of every decision.

<br/>

![python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![next.js](https://img.shields.io/badge/next.js-14-000?logo=nextdotjs&logoColor=white)
![fastapi](https://img.shields.io/badge/fastapi-async-009688?logo=fastapi&logoColor=white)
![postgres](https://img.shields.io/badge/postgres-15+pgvector-336791?logo=postgresql&logoColor=white)
![tailwind](https://img.shields.io/badge/tailwind-3-38BDF8?logo=tailwindcss&logoColor=white)
![license](https://img.shields.io/badge/license-MIT-blue)
![status](https://img.shields.io/badge/status-alpha-orange)

<br/>

[**Live demo →**](http://localhost:3100) · [**Diagnose console →**](http://localhost:3100/diagnose) · [**Trace explorer →**](http://localhost:3100/trace/demo) · [**Eval dashboard →**](http://localhost:3100/evals)

</div>

---

## 🎯 What this project demonstrates

> A senior AI engineering team should be able to scan this in 10 seconds and know I take the craft seriously.

<table>
<tr>
<td valign="top" width="50%">

**Engineering discipline**
- ✅ Domain-narrow agent — not a general chatbot
- ✅ Provenance on every claim (trust-tiered citations)
- ✅ Eval-gated CI — 6 hard thresholds, regression blocks merge
- ✅ Hand-curated golden suite (n = 80)
- ✅ Replayable span DAG for every diagnosis
- ✅ Verifier pass catches hallucinations pre-ship
- ✅ Cost + p95 latency tracked per query

</td>
<td valign="top" width="50%">

**Production hygiene**
- ✅ Strict-typed end-to-end (`mypy` + `tsc --strict`)
- ✅ Alembic migrations, no schema drift
- ✅ Async FastAPI + SQLAlchemy 2.0 + asyncpg
- ✅ OpenTelemetry → Jaeger spans
- ✅ Dockerfile + health checks + graceful shutdown
- ✅ Rate-limited (slowapi) · feature-flagged
- ✅ Free-tier deploy guide → live in 30 min

</td>
</tr>
<tr>
<td valign="top">

**Retrieval done right**
- ✅ Hybrid BM25 + dense pgvector ANN
- ✅ Reciprocal-rank fusion (zero hyperparams)
- ✅ Cross-encoder rerank (BGE v2-m3)
- ✅ HNSW vector index (m=16, ef=64)
- ✅ Multi-tier corpus: OEM · regulator · vetted · forum · synth

</td>
<td valign="top">

**Multi-provider portability**
- ✅ Reasoner backend swappable: Groq · Gemini · Anthropic · OpenAI
- ✅ Embedder local (BGE-M3) — no vendor lock
- ✅ Free-tier first (Groq + Gemini + Supabase + Vercel + HF Spaces)
- ✅ Tested across Llama 3.3 70B and Gemini 2.5 Flash

</td>
</tr>
</table>

**TL;DR for a hiring manager**: specific intelligence over sparse proprietary data · auditable reasoning · capture tribal knowledge from retiring engineers · eval-gated quality · ships with tests.

---

## ⚡ What is TribalForge?

Senior maintenance engineers retire. Their fingertip-level diagnoses retire with them.

TribalForge is a **narrow-scope, deeply grounded** AI agent that captures that judgment and replays it for the next generation of field techs. Every diagnosis is:

- **Cited** — root cause traced to OEM manual page / regulator entry / vetted tribal note
- **Stepped** — ranked actions with safety notes, not a wall of prose
- **Verified** — a second pass catches hallucinations before they ship
- **Replayable** — full span DAG persisted, diff-able across PRs

> Built for the people who would read the diff before they shipped it.

---

## 🧠 Architecture

```mermaid
flowchart TB
  U([Field tech]) -->|symptom| API[FastAPI · /diagnose]
  API --> P[Planner · fast LLM]
  P --> R[Retrieve]
  R --> BM[BM25]
  R --> D[Dense · pgvector ANN]
  BM --> F[RRF fuse]
  D --> F
  F --> RR[Cross-encoder rerank]
  RR --> RE[Reason · frontier LLM]
  RE --> V[Verify · fast LLM]
  V --> OUT([Cited diagnosis + trace DAG])

  subgraph store[Postgres + pgvector]
    DOC[(documents)]
    CH[(chunks · vec 1024d)]
    INC[(incidents · tribal)]
    SP[(agent_spans)]
    EV[(eval_runs)]
  end

  R -.->|search| CH
  R -.->|search| INC
  V -.->|persist| SP
  V -.->|persist| OUT

  style API fill:#2563eb,stroke:#1d4ed8,color:#fff
  style RE fill:#d97706,stroke:#92400e,color:#fff
  style V fill:#16a34a,stroke:#15803d,color:#fff
  style OUT fill:#2563eb,stroke:#1d4ed8,color:#fff
```

**One trace. Six spans. Every decision recoverable.**

---

## 🎬 Demo

> Quick tour through what the agent actually does.

| Symptom in | Agent works | Cited result out |
|:---:|:---:|:---:|
| <kbd>/diagnose</kbd> | <kbd>SSE stream</kbd> | <kbd>/trace/{id}</kbd> |
| Plain-language symptom | Plan → Retrieve → Rerank → Reason → Verify | Root cause + actions + safety notes + citations |

```bash
# Example
curl -X POST http://localhost:8000/diagnose \
  -H "Content-Type: application/json" \
  -d '{
    "machine_kind": "pump",
    "machine_model": "Grundfos CR 45",
    "symptom": "Gravel-like noise on suction side, discharge pressure stable, motor amps normal"
  }'
```

```json
{
  "diagnosis": {
    "summary": "Most likely cause: suction-side cavitation.",
    "confidence_score": 0.9,
    "citations": [
      { "document_title": "Grundfos CR CRI CRN Installation and Operating Instructions", "page": 19 }
    ]
  },
  "trace_id": "00354c1b-3ffe-4f98-8354-238d2ad4f182",
  "latency_ms": 12549
}
```

---

## 📊 Eval gate — six thresholds, no regression ships

| Metric | Target | Why |
|---|---|---|
| `recall@5` | ≥ 0.85 | The right manual page must reach the reasoner |
| `citation_precision` | ≥ 0.80 | Every cited chunk must actually support its claim |
| `diagnosis_accuracy` | ≥ 0.75 | LLM-judge against expected root cause + alt causes |
| `hallucination_rate` | ≤ 0.05 | Verifier-detected unsupported claims |
| `p95_latency` | ≤ 8.0s | Field-usable response time |
| `mean_cost_usd` | ≤ $0.04 | Per-query budget |

Every PR runs the golden suite (n = 80 hand-curated cases). Regression on any metric blocks the merge.

---

## 🛠️ Tech stack

<table>
<tr>
<td valign="top" width="50%">

**Backend**
- Python 3.12 · FastAPI (async) · Pydantic v2
- Postgres 15 + pgvector (HNSW)
- Redis (response + embed cache)
- SQLAlchemy 2.0 async · Alembic migrations
- OpenTelemetry → Jaeger
- slowapi rate-limit · feature flags

</td>
<td valign="top" width="50%">

**Frontend**
- Next.js 14 (App Router, strict TS)
- Tailwind 3 + Inter / IBM Plex Mono
- Framer Motion · React Flow · Recharts
- SSE streaming · dark + light themes
- Zero-dep custom SVG icon set

</td>
</tr>
<tr>
<td valign="top">

**AI / RAG**
- BGE-M3 embedder (1024-dim dense)
- BM25 + dense → RRF fuse
- Cross-encoder reranker (BGE v2-m3)
- Configurable reasoner backend (Groq / Gemini / Anthropic / OpenAI)
- Verifier pass on every output

</td>
<td valign="top">

**Ops**
- Docker Compose (postgres + redis + jaeger + otel-collector)
- GitHub Actions: CI · eval-gate · nightly drift
- `uv` (Python) + `pnpm` (Node) workspaces
- Pre-commit hooks · `ruff` · `mypy` · `tsc`

</td>
</tr>
</table>

---

## 🚀 Quickstart

```bash
# 1. Clone + env
git clone https://github.com/AyushCoder9/TribalForge.git tribalforge && cd tribalforge
cp .env.example .env  # fill in API keys

# 2. Bring up Postgres + Redis (local brew or docker compose)
brew services start postgresql@15 redis
# or
docker compose -f infra/docker-compose.yml up -d postgres redis

# 3. Backend
uv sync
uv run alembic -c apps/api/alembic.ini upgrade head
uv run python -m scripts.fetch_manuals      # ~5min
uv run python -m scripts.ingest             # ~15min, embeds w/ BGE-M3
uv run uvicorn apps.api.main:app --reload   # → :8000

# 4. Frontend
cd apps/web && npm install && npm run dev   # → :3100

# 5. Smoke test
bash scripts/smoke.sh
```

---

## 🌐 Hosting — free tier

| Layer | Free option | Why |
|---|---|---|
| **Frontend** (Next.js) | **Vercel** | First-class Next.js host, instant deploys, edge CDN |
| **Backend** (FastAPI + BGE-M3) | **Hugging Face Spaces** (CPU 16 GB) | Free 16 GB RAM holds the embedder. No cold start on pinned Spaces. |
| **Postgres + pgvector** | **Supabase** *or* **Neon** | Both ship pgvector. Supabase 500 MB, Neon 3 GB free. |
| **Redis** | **Upstash** | Serverless Redis, 10 k commands/day free |
| **Object storage** (optional) | **Cloudflare R2** | 10 GB free; for raw manual PDFs |
| **Telemetry** (optional) | **Grafana Cloud free** | OTel ingest + 10 k series free |

**Recommended combo**

```
Vercel        →  Frontend (apps/web)
HF Spaces     →  Backend (FastAPI + BGE-M3 embedder)
Supabase      →  Postgres + pgvector
Upstash       →  Redis cache
```

**Why HF Spaces and not Render free?**
Render free has 512 MB RAM and spins down after 15 min idle. BGE-M3 needs ~2 GB resident; the spin-up alone would time out. HF Spaces gives you 16 GB on CPU free tier, no cold spin-down on pinned hardware.

**If you have $5/mo to spare**: swap HF Spaces → **Railway** or **Fly.io** for snappier deploys and custom domains.

---

## 📐 Repository layout

```
.
├── apps/
│   ├── api/        # FastAPI + agent + RAG + alembic migrations
│   ├── web/        # Next.js 14 frontend
│   └── worker/     # background jobs (drift, replay)
├── packages/
│   ├── shared/     # Pydantic schemas + enums
│   ├── tracelib/   # span DAG + OTel exporter
│   └── evalkit/    # golden suite runner + metrics + judges
├── scripts/        # data fetch / ingest / synth / seed
├── data/
│   ├── raw/        # manuals · forums · failure DBs
│   ├── processed/  # chunk samples
│   └── golden/     # eval_set_v1.jsonl
├── infra/          # docker-compose · otel-collector · Dockerfile.api
└── tests/          # unit + integration
```

---

## 🗺️ Roadmap

- [x] Hybrid retrieval (BM25 + dense + RRF)
- [x] Cross-encoder reranker
- [x] Two-pass reasoning (reason → verify)
- [x] Span DAG persistence
- [x] Six-metric eval gate
- [x] Light + dark themes
- [ ] Span persistence to `/trace/{id}` endpoint
- [ ] Tribal-note capture loop (fix → re-ingest)
- [ ] Qwen 3B LoRA fine-tune on confirmed diagnoses
- [ ] Streaming `/diagnose/stream` SSE endpoint wired to UI
- [ ] Per-tenant feature flags via DB

---

## 📄 License

MIT.

---

<div align="center">
<sub>Built with care for the maintenance engineering community.</sub>
</div>
