"""BM25 sparse index with pickle persistence. Section 12. P6: rebuild on ingestion."""

import pickle
from pathlib import Path
from typing import Any

from rank_bm25 import BM25Okapi


class BM25Index:
    """Persistent BM25 index. rebuild() after ingestion; search() at query time."""

    def __init__(self, index_path: str = "data/bm25_index.pkl") -> None:
        self._path = Path(index_path)
        self._bm25: BM25Okapi | None = None
        self._chunk_ids: list[str] = []
        self._load()

    def _load(self) -> None:
        try:
            with open(self._path, "rb") as f:
                data = pickle.load(f)
            self._bm25 = BM25Okapi(data["corpus"])
            self._chunk_ids = data["chunk_ids"]
        except (FileNotFoundError, KeyError, EOFError):
            self._bm25 = None
            self._chunk_ids = []

    def rebuild(self, chunks: list[dict[str, Any]]) -> None:
        """Rebuild index from all chunks. Persist to pickle."""
        if not chunks:
            self._bm25 = None
            self._chunk_ids = []
            return
        corpus = [c.get("text", "").lower().split() for c in chunks]
        self._chunk_ids = [
            c.get("metadata", {}).get("chunk_id", f"c{i}") for i, c in enumerate(chunks)
        ]
        self._bm25 = BM25Okapi(corpus)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._path, "wb") as f:
            pickle.dump({"corpus": corpus, "chunk_ids": self._chunk_ids}, f)

    def search(self, query: str, top_n: int = 20) -> list[tuple[str, float]]:
        """Returns list of (chunk_id, score) sorted by score desc."""
        if self._bm25 is None:
            return []
        tokenized = query.lower().split()
        scores = self._bm25.get_scores(tokenized)
        scored = list(zip(self._chunk_ids, scores, strict=False))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_n]
