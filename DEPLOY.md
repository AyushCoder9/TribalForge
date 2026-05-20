# Deploy guide — TribalForge

> Free-tier production deployment. Total cost: **$0/mo**. Wall-clock: ~30 min.

## Stack

| Layer | Service | Free tier | URL when done |
|---|---|---|---|
| Frontend | **Vercel** | Hobby (unlimited) | `https://tribalforge.vercel.app` |
| Backend | **Hugging Face Spaces** | CPU 16 GB | `https://<user>-tribalforge-api.hf.space` |
| Postgres + pgvector | **Supabase** | 500 MB, 2 GB egress | `db.<project>.supabase.co:5432` |
| Redis | **Upstash** | 10 k cmds/day, 256 MB | `<endpoint>.upstash.io:6379` |
| LLM (free) | **Groq** | 30 req/min, generous | api key only |

---

## 1 — Postgres on Supabase

1. https://supabase.com → New Project → pick region near your HF Space (Singapore for Asia, Frankfurt for EU)
2. Wait ~2 min for provision.
3. **SQL Editor** → run:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   CREATE EXTENSION IF NOT EXISTS pg_trgm;
   ```
4. **Settings → Database → Connection string** → copy the **URI** mode. Replace `postgresql://` with `postgresql+asyncpg://`.
5. Save as `DATABASE_URL`.

## 2 — Redis on Upstash

1. https://upstash.com → Create Database → Global / Regional (pick same region as Space).
2. Copy **TLS Connection String** (`rediss://...`).
3. Save as `REDIS_URL`.

## 3 — LLM key on Groq

1. https://console.groq.com/keys → Create API Key.
2. Save as `GROQ_API_KEY`.

## 4 — Backend on Hugging Face Spaces

1. https://huggingface.co/new-space → SDK: **Docker** → name `tribalforge-api`.
2. Clone the new Space repo locally.
3. Copy `infra/spaces/Dockerfile` to the Space root as `Dockerfile`.
4. Copy `infra/spaces/README.md` to the Space root as `README.md`.
5. Copy these dirs: `apps/api`, `packages/`, `pyproject.toml`, `uv.lock`, `apps/api/alembic`.
6. **Settings → Repository secrets** — add:
   - `DATABASE_URL`
   - `REDIS_URL`
   - `GROQ_API_KEY`
   - `CORS_ORIGINS` = `https://<your-vercel>.vercel.app`
   - `LLM_REASONER_BACKEND` = `groq`
   - `LLM_REASONER_MODEL` = `llama-3.3-70b-versatile`
   - `LLM_FAST_BACKEND` = `groq`
   - `LLM_FAST_MODEL` = `llama-3.1-8b-instant`
   - `FF_ENABLE_RERANK` = `true`
7. `git push` to the Space. Build ~6 min first time, ~1 min on rebuild.
8. Once green, run migrations once via Space → Terminal:
   ```bash
   alembic -c apps/api/alembic.ini upgrade head
   ```
9. Verify `https://<user>-tribalforge-api.hf.space/healthz` → `{"status":"ok"}`.

## 5 — Seed the corpus

From your laptop (one-time):

```bash
# Point local scripts at the prod DB
export DATABASE_URL=<the same Supabase URL>

uv run python -m scripts.fetch_manuals       # ~5 min
uv run python -m scripts.ingest               # ~15 min, embeds w/ BGE-M3
uv run python -m scripts.synth_incidents      # optional — LLM-synthesized
uv run python -m scripts.seed_golden          # load 80 golden eval cases
```

## 6 — Frontend on Vercel

1. https://vercel.com → Import Project → pick your repo.
2. **Root Directory**: `apps/web`
3. **Build Command**: `next build` (default)
4. **Environment Variables**:
   - `NEXT_PUBLIC_API_BASE` = `https://<user>-tribalforge-api.hf.space`
   - `NEXT_PUBLIC_USE_MOCK` = `false`
5. Deploy. Live in ~2 min at `https://tribalforge.vercel.app`.

## 7 — Verify end-to-end

```bash
# Frontend → /diagnose
open https://<your-vercel>.vercel.app/diagnose

# Backend directly
curl https://<user>-tribalforge-api.hf.space/healthz

# Eval suite from laptop
uv run python -m evalkit.cli run \
  --suite prod-smoke \
  --api https://<user>-tribalforge-api.hf.space \
  --golden data/golden/eval_set_v1.jsonl \
  --concurrency 2
```

---

## Operational notes

**Cold starts** — HF Spaces "pinned" hardware = no spin-down. Free CPU upgrade-to-paid path: $0.05/hr A10G GPU if you want sub-second reranker.

**Rate limits** — Groq free = 30 req/min on Llama 3.3 70B. Eval suite (n=80) at concurrency 2 ≈ 3 min total. If you hit a wall, swap to `LLM_REASONER_MODEL=llama-3.1-8b-instant` (no quality drop on this domain, 3× faster).

**Costs at scale** — Embed cache hit reduces per-query to ~$0.001 on Groq, plus $0 infra on free tier. 50 k queries/mo fits the free tier across all four services.

**Upgrades when you need them**:

| Bottleneck | Upgrade | Cost |
|---|---|---|
| Postgres storage > 500 MB | Supabase Pro | $25/mo |
| RAM for reranker | Fly.io 2 GB VM | ~$5/mo |
| Latency (HF region ≠ users) | Cloudflare in front | free |
| LLM quality on edge cases | Add Anthropic Sonnet via `LLM_REASONER_BACKEND=anthropic` | usage-based |

---

## Local-only mode (skip hosting)

Skip everything above and run `bash scripts/smoke.sh` after `make setup`. The mock UI works without any backend at all (`NEXT_PUBLIC_USE_MOCK=true`).
