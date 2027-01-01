"""Embedding generation for RAG ingestion and similarity search."""

from __future__ import annotations

from functools import lru_cache
import hashlib
import math
import os
import re

from platform_db.models import EMBEDDING_DIM

_TOKEN_RE = re.compile(r"[a-z0-9_]{2,}")


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two equal-length vectors."""
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class LocalDeterministicEmbedder:
    """Zero-dependency 384-dim feature-hashed embedding generator.

    Produces stable, normalized vectors for unigrams and bigrams so local
    ingestion, retrieval, and CI tests work deterministically without API keys.
    """

    def __init__(self, dim: int = EMBEDDING_DIM) -> None:
        self.dim = dim

    def embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = _TOKEN_RE.findall(text.lower())
        if not tokens:
            return vec

        features = list(tokens) + [f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1)]
        for feat in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign

        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0.0:
            vec = [round(x / norm, 6) for x in vec]
        return vec


SEMANTIC_MODEL = "BAAI/bge-small-en-v1.5"  # 384 dimensions, same as the table


class FastEmbedEmbedder:
    """Embedding model that compares meaning rather than shared words.

    Optional: install requirements-search.txt and set RAG_EMBEDDER=fastembed.
    """

    name = f"fastembed:{SEMANTIC_MODEL}"

    def __init__(self) -> None:
        from fastembed import TextEmbedding

        self._model = TextEmbedding(SEMANTIC_MODEL)

    def embed(self, text: str) -> list[float]:
        return [float(value) for value in next(iter(self._model.embed([text])))]


@lru_cache(maxsize=1)
def _semantic_embedder() -> FastEmbedEmbedder:
    return FastEmbedEmbedder()


def get_embedder() -> "LocalDeterministicEmbedder | FastEmbedEmbedder":
    """Pick the embedder from RAG_EMBEDDER; word hashing stays the default."""
    if os.environ.get("RAG_EMBEDDER", "").lower() == "fastembed":
        return _semantic_embedder()
    return LocalDeterministicEmbedder()
