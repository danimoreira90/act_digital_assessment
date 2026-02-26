"""RAGRetrieveNode: hybrid retrieval (dense + BM25 + RRF)."""
import time
from typing import Any

from src.graph.constants import NODE_RAG_RETRIEVE
from src.graph.state import GraphState


def rag_retrieve(
    state: GraphState,
    retrieval: Any,
    telemetry: Any,
    top_k: int = 5,
) -> dict:
    """Reads: user_query_normalized. Writes: rag (retrieved_chunks, retrieval_scores), current_node, telemetry."""
    request_id = state.get("request_id", "")
    span = telemetry.start_span(NODE_RAG_RETRIEVE, request_id)
    query = state.get("user_query_normalized", "") or ""
    chunks = retrieval.retrieve(query, top_k=top_k)
    # Use similarity (cosine from Qdrant) for confidence guard when present, else RRF score
    scores = [c.get("similarity", c.get("score", 0.0)) for c in chunks]
    duration_ms = (time.time() - span["start"]) * 1000
    telemetry.end_span(span, "SUCCESS")

    rag = dict(state.get("rag", {}) or {})
    rag["query"] = query
    rag["retrieved_chunks"] = chunks
    rag["retrieval_scores"] = scores
    if "context_blob" not in rag:
        rag["context_blob"] = ""
    if "citations" not in rag:
        rag["citations"] = []
    if "filters" not in rag:
        rag["filters"] = {}

    timings = dict(state.get("telemetry", {}).get("timings", {}))
    timings[NODE_RAG_RETRIEVE] = round(duration_ms, 2)
    telemetry_state = dict(state.get("telemetry", {}))
    telemetry_state["timings"] = timings

    return {
        "rag": rag,
        "current_node": NODE_RAG_RETRIEVE,
        "telemetry": telemetry_state,
    }
