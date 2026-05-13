"""BGE reranker v2-m3. Cross-encoder scoring of (query, chunk) pairs.

Used after RRF fusion to pick the top-K most relevant chunks before passing to
the reasoner LLM. We bound to top-K so reasoner prompts stay tight.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from functools import lru_cache

from apps.api.settings import get_settings


@lru_cache
def _load_reranker():
    from FlagEmbedding import FlagReranker  # type: ignore[import-not-found]

    s = get_settings()
    return FlagReranker(s.rerank_model, use_fp16=True)


class Reranker:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def score(self, query: str, texts: Sequence[str]) -> list[float]:
        if not texts:
            return []
        pairs = [[query, t] for t in texts]
        scores = await asyncio.to_thread(self._score_batch, pairs)
        return scores

    def _score_batch(self, pairs: Sequence[list[str]]) -> list[float]:
        r = _load_reranker()
        s = r.compute_score(list(pairs), normalize=True)
        if isinstance(s, float):
            return [float(s)]
        return [float(x) for x in s]
