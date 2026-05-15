---
title: TribalForge API
emoji: 🛡️
colorFrom: blue
colorTo: gray
sdk: docker
app_port: 7860
pinned: true
---

# TribalForge — backend API

FastAPI + pgvector + BGE-M3 reasoning agent for industrial equipment diagnosis.

This Space hosts the `/diagnose`, `/trace/{id}`, `/eval/history`, and `/healthz` endpoints.

## Required Space secrets

| Key | Value |
|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://USER:PASS@HOST:PORT/DB` (Supabase / Neon) |
| `REDIS_URL` | `rediss://USER:PASS@HOST:PORT` (Upstash) |
| `GROQ_API_KEY` | Free at https://console.groq.com/keys |
| `GEMINI_API_KEY` | Free at https://aistudio.google.com/apikey (optional) |
| `CORS_ORIGINS` | `https://<your-vercel-domain>.vercel.app` |
| `FF_ENABLE_RERANK` | `true` if you want cross-encoder rerank (uses ~2 GB extra RAM) |

## Push to deploy

```bash
git remote add hf https://huggingface.co/spaces/<user>/tribalforge-api
git subtree push --prefix . hf main
```

Or use the `infra/spaces/Dockerfile` as the Space's root Dockerfile.
