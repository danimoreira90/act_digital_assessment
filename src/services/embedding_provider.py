"""Sentence-transformers embedding. Load model once. EmbeddingProviderProtocol."""

from __future__ import annotations

from typing import cast

from sentence_transformers import SentenceTransformer

from src.config import Settings


class EmbeddingProvider:
    """Load model once at init. embed_texts, embed_query, dimension."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or Settings()
        self._model: SentenceTransformer = SentenceTransformer(self._settings.EMBEDDING_MODEL)
        self._dimension = self._settings.EMBEDDING_DIMENSION

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts."""
        if not texts:
            return []
        vectors = self._model.encode(texts)
        return [v.tolist() for v in vectors]

    def embed_query(self, query: str) -> list[float]:
        """Embed a single query."""
        v = self._model.encode([query])
        return cast("list[float]", v[0].tolist())

    @property
    def dimension(self) -> int:
        """Vector dimensionality."""
        return self._dimension
