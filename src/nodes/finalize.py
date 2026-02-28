"""FinalizeAnswerNode: formats final answer, citations, and output compliance scan."""

import time
from typing import Any, cast

from src.graph.constants import NODE_FINALIZE
from src.graph.state import GraphState


def finalize(
    state: GraphState,
    compliance_classifier: Any,
    refusal_generator: Any,
    telemetry: Any,
) -> dict[str, Any]:
    """Reads: answer, rag.citations, route. Writes: answer.final, answer.citations,
    terminal_reason='completed', current_node, telemetry.
    Runs output compliance scan (Layer 1); if BLOCKED, replaces with generic refusal.
    Returns partial dict only (P1).
    """
    request_id = state.get("request_id", "")
    span = telemetry.start_span(NODE_FINALIZE, request_id)
    answer = dict(state.get("answer", {}) or {})
    draft = answer.get("draft", "") or ""
    route = state.get("route", {}) or {}
    rag = state.get("rag", {}) or {}
    citations = list(cast("list[Any]", rag.get("citations", []) or []))
    safety_notes = list(cast("list[str]", answer.get("safety_notes", []) or []))

    # 1) Base final text: draft (RAG citations formatted below if needed)
    final_text = draft
    final_citations = list(cast("list[Any]", answer.get("citations", []) or []))

    if route.get("mode") == "RAG" and citations:
        # Format citations in output (e.g. keep [1], [2] refs in text; citations list for metadata)
        final_citations = [
            {
                "ref_num": c.get("ref_num"),
                "chunk_id": c.get("chunk_id"),
                "source_path": c.get("source_path"),
                "page": c.get("page"),
                "heading": c.get("heading"),
                "score": c.get("score"),
            }
            for c in citations
        ]

    # 2) Output compliance scan: exact keywords only, 2+ matches (3+ if query passed)
    query_passed = (state.get("compliance") or {}).get("decision") == "ALLOWED"
    try:
        output_result = compliance_classifier.output_scan(
            draft, query_passed_compliance=query_passed
        )
    except Exception:
        output_result = {"decision": "BLOCKED", "categories": ["generic"]}

    # 3) If output scan blocks, replace with generic refusal only (no category-specific)
    if output_result.get("decision") == "BLOCKED":
        final_text = refusal_generator.generate_refusal(["generic"])
        final_citations = []

    # 4) Append safety_notes to response if any
    if safety_notes:
        final_text = (
            str(final_text).rstrip() + "\n\n" + "\n".join("- " + str(n) for n in safety_notes)
        )

    answer["final"] = final_text
    answer["citations"] = final_citations

    duration_ms = (time.time() - span["start"]) * 1000
    telemetry.end_span(span, "SUCCESS")

    timings = dict(state.get("telemetry", {}).get("timings", {}))
    timings[NODE_FINALIZE] = round(duration_ms, 2)
    telemetry_state = dict(state.get("telemetry", {}))
    telemetry_state["timings"] = timings

    return {
        "answer": answer,
        "terminal_reason": "completed",
        "current_node": NODE_FINALIZE,
        "telemetry": telemetry_state,
    }
