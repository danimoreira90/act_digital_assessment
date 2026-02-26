"""Hybrid retrieval: dense (Qdrant) + BM25 + RRF. Filter injection_risk. Skip reranker (TODO)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.graph.state import RetrievedChunk

RRF_K = 60


def _rrf_score(rank: int) -> float:
    return 1.0 / (RRF_K + rank)


class RetrievalPipeline:
    """Dense + BM25 + RRF. Returns empty list on error (never raises)."""

    def __init__(
        self,
        embedding_provider: Any,
        qdrant_client: Any,
        bm25_index: Any,
        collection_name: str = "documents",
    ) -> None:
        self._embedding = embedding_provider
        self._qdrant = qdrant_client
        self._bm25 = bm25_index
        self._collection = collection_name

    def embed_query(self, query: str) -> list[float]:
        """Embed query for dense search."""
        return self._embedding.embed_query(query)

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filters: dict | None = None,
        min_score: float = 0.0,
    ) -> list[RetrievedChunk]:
        """Dense search + BM25 + RRF; filter injection_risk; return top_k."""
        try:
            query_vec = self.embed_query(query)
            dense_limit = 20
            bm25_limit = 20
            resp = self._qdrant.query_points(
                collection_name=self._collection,
                query=query_vec,
                limit=dense_limit,
                with_payload=True,
            )
            dense_results = getattr(resp, "points", []) or []
            bm25_results = self._bm25.search(query, top_n=bm25_limit)
            chunk_scores: dict[str, float] = {}
            for rank, point in enumerate(dense_results):
                payload = (
                    point.get("payload", {})
                    if isinstance(point, dict)
                    else getattr(point, "payload", {})
                )
                pid = point.get("id") if isinstance(point, dict) else getattr(point, "id", "")
                cid = payload.get("chunk_id") or str(pid)
                if cid:
                    chunk_scores[cid] = chunk_scores.get(cid, 0) + _rrf_score(rank)
            for rank, (cid, _) in enumerate(bm25_results):
                chunk_scores[cid] = chunk_scores.get(cid, 0) + _rrf_score(rank)
            chunk_map: dict[str, Any] = {}
            for point in dense_results:
                payload = (
                    point.get("payload", {})
                    if isinstance(point, dict)
                    else getattr(point, "payload", {})
                )
                if not payload:
                    continue
                pid = point.get("id", "") if isinstance(point, dict) else getattr(point, "id", "")
                cid = payload.get("chunk_id") or str(pid)
                if payload.get("injection_risk"):
                    continue
                similarity = (
                    point.get("score")
                    if isinstance(point, dict)
                    else getattr(point, "score", None)
                )
                if similarity is None:
                    similarity = 0.0
                chunk_map[cid] = {
                    "chunk_id": cid,
                    "doc_id": payload.get("doc_id", ""),
                    "source_path": payload.get("source_path", ""),
                    "page": payload.get("page"),
                    "heading": payload.get("heading"),
                    "text": payload.get("text", ""),
                    "score": chunk_scores.get(cid, 0),
                    "similarity": float(similarity),
                    "metadata": payload,
                }
            sorted_ids = sorted(chunk_scores.keys(), key=lambda x: chunk_scores[x], reverse=True)
            out = []
            for cid in sorted_ids:
                if cid in chunk_map and chunk_map[cid]["score"] >= min_score:
                    out.append(chunk_map[cid])
                    if len(out) >= top_k:
                        break
            return out
        except Exception:
            return []
