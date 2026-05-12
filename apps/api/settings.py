from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App ---
    app_env: str = "dev"
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000"

    # --- LLM (multi-provider; OpenAI-compatible endpoints) ---
    llm_reasoner_backend: str = "gemini"
    llm_reasoner_model: str = "gemini-2.5-flash"
    llm_fast_backend: str = "groq"
    llm_fast_model: str = "llama-3.1-8b-instant"
    llm_max_tokens: int = 2048
    # Optional keys per provider (env vars also honoured directly).
    groq_api_key: str = ""
    gemini_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # --- Embeddings / rerank ---
    embed_model: str = "BAAI/bge-m3"
    embed_dim: int = 1024
    embed_batch: int = 16
    rerank_model: str = "BAAI/bge-reranker-v2-m3"
    rerank_top_k: int = 8
    retrieve_top_k: int = 50

    # --- DB ---
    database_url: str = "postgresql+asyncpg://tribal:tribal@localhost:5432/tribalforge"
    database_pool_size: int = 10
    database_max_overflow: int = 20

    # --- Redis / cache ---
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_query: int = 3600
    cache_ttl_embedding: int = 86400

    # --- Rate limit ---
    rate_limit_per_minute: int = 60
    rate_limit_burst: int = 10

    # --- OTel ---
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    otel_service_name: str = "tribalforge-api"
    otel_traces_sampler: str = "parentbased_always_on"

    # --- Auth ---
    jwt_secret: str = "change-me-please-32-chars-minimum"
    jwt_algorithm: str = "HS256"
    jwt_expire_min: int = 1440

    # --- Eval ---
    eval_golden_path: str = "data/golden/eval_set_v1.jsonl"
    eval_output_dir: str = "data/eval_runs"

    # --- Feature flags (defaults; DB overrides) ---
    ff_enable_rerank: bool = True
    ff_enable_verifier: bool = True
    ff_enable_cache: bool = True

    # --- Pricing: handled by services.pricing._PRICES table; no overrides here ---

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
