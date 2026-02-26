"""RefusalNode: generates template-based refusal for blocked queries."""
import time
from typing import Any

from src.graph.constants import NODE_REFUSAL
from src.graph.state import GraphState


def refusal_node(
    state: GraphState,
    refusal_gen: Any,
    telemetry: Any,
) -> dict:
    """Reads: compliance.categories. Writes: answer.final, terminal_reason='blocked', current_node, telemetry (timings).
    Returns partial dict only (P1).
    """
    request_id = state.get("request_id", "")
    span = telemetry.start_span(NODE_REFUSAL, request_id)
    compliance = state.get("compliance", {})
    categories = compliance.get("categories", []) or []
    query_summary = (state.get("user_query_normalized") or "")[:200]
    final_text = refusal_gen.generate_refusal(categories, query_summary=query_summary)
    duration_ms = (time.time() - span["start"]) * 1000
    telemetry.end_span(span, "SUCCESS")

    timings = dict(state.get("telemetry", {}).get("timings", {}))
    timings[NODE_REFUSAL] = round(duration_ms, 2)
    telemetry_state = dict(state.get("telemetry", {}))
    telemetry_state["timings"] = timings

    answer = dict(state.get("answer", {}))
    answer["final"] = final_text

    return {
        "answer": answer,
        "terminal_reason": "blocked",
        "current_node": NODE_REFUSAL,
        "telemetry": telemetry_state,
    }
