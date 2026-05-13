"""BGE-M3 embedder wrapper. Lazily loads the model on first use.

We cache embeddings via Redis at the call site (Cache.get_embedding) to avoid
repeated GPU/CPU work on identical chunks at ingest time.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from functools import lru_cache

from apps.api.services.cache import Cache
from apps.api.settings import get_settings


@lru_cache
def _load_model():
    # Heavy import deferred so non-RAG paths (eval CLI on baseline) don't pay it.
    from sentence_transformers import SentenceTransformer

    s = get_settings()
    return SentenceTransformer(s.embed_model, trust_remote_code=True)


class Embedder:
    def __init__(self, cache: Cache | None = None) -> None:
        self.cache = cache
        self.settings = get_settings()

    async def encode(self, texts: Sequence[str]) -> list[list[float]]:
        """Returns one 1024-dim vector per input. Uses cache when available."""
        if not texts:
            return []

        result: list[list[float] | None] = [None] * len(texts)
        misses: list[tuple[int, str]] = []

        if self.cache is not None:
            for i, t in enumerate(texts):
                cached = await self.cache.get_embedding(t, self.settings.embed_model)
                if cached is not None:
                    result[i] = cached
                else:
                    misses.append((i, t))
        else:
            misses = list(enumerate(texts))

        if misses:
            miss_texts = [t for _, t in misses]
            vecs = await asyncio.to_thread(self._encode_batch, miss_texts)
            for (i, t), v in zip(misses, vecs, strict=True):
                result[i] = v
                if self.cache is not None:
                    await self.cache.set_embedding(t, self.settings.embed_model, v)

        # All slots filled.
        return [v for v in result if v is not None]  # type: ignore[misc]

    async def encode_one(self, text: str) -> list[float]:
        out = await self.encode([text])
        return out[0]

    def _encode_batch(self, texts: Sequence[str]) -> list[list[float]]:
        model = _load_model()
        vecs = model.encode(
            list(texts),
            batch_size=self.settings.embed_batch,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [v.tolist() for v in vecs]
