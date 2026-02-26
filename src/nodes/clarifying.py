"""AskClarifyingNode: asks user for clarification when retrieval confidence is low. terminal_reason='clarifying'."""
import time
from typing import Any

from src.graph.constants import NODE_ASK_CLARIFYING
from src.graph.state import GraphState


def ask_clarifying(
    state: GraphState,
    prompt_registry: Any,
    telemetry: Any,
) -> dict:
    """Reads: user_query_normalized. Writes: answer.final, terminal_reason='clarifying', current_node, telemetry."""
    request_id = state.get("request_id", "")
    span = telemetry.start_span(NODE_ASK_CLARIFYING, request_id)
    query = state.get("user_query_normalized", "") or ""
    final_text = prompt_registry.render("clarifying_question", user_query=query)

    duration_ms = (time.time() - span["start"]) * 1000
    telemetry.end_span(span, "SUCCESS")

    answer = dict(state.get("answer", {}) or {})
    answer["final"] = final_text

    timings = dict(state.get("telemetry", {}).get("timings", {}))
    timings[NODE_ASK_CLARIFYING] = round(duration_ms, 2)
    telemetry_state = dict(state.get("telemetry", {}))
    telemetry_state["timings"] = timings

    return {
        "answer": answer,
        "terminal_reason": "clarifying",
        "current_node": NODE_ASK_CLARIFYING,
        "telemetry": telemetry_state,
    }
