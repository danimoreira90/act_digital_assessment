"""ContextAssembleNode: builds prompt-ready context blob from retrieved chunks."""

import time
from typing import Any

from src.graph.constants import NODE_CONTEXT_ASSEMBLE
from src.graph.state import GraphState
from src.services.context_assembler import assemble


def context_assemble(
    state: GraphState,
    telemetry: Any,
    max_tokens: int = 3000,
) -> dict[str, Any]:
    """Reads: rag.retrieved_chunks. Writes: rag.context_blob, rag.citations, node, telemetry."""
    request_id = state.get("request_id", "")
    span = telemetry.start_span(NODE_CONTEXT_ASSEMBLE, request_id)
    rag = state.get("rag", {}) or {}
    chunks = rag.get("retrieved_chunks", []) or []
    blob, citations = assemble(chunks, max_tokens=max_tokens)
    duration_ms = (time.time() - span["start"]) * 1000
    telemetry.end_span(span, "SUCCESS")

    rag_out: dict[str, Any] = dict(rag)
    rag_out["context_blob"] = blob
    rag_out["citations"] = citations

    timings = dict(state.get("telemetry", {}).get("timings", {}))
    timings[NODE_CONTEXT_ASSEMBLE] = round(duration_ms, 2)
    telemetry_state = dict(state.get("telemetry", {}))
    telemetry_state["timings"] = timings

    return {
        "rag": rag_out,
        "current_node": NODE_CONTEXT_ASSEMBLE,
        "telemetry": telemetry_state,
    }
