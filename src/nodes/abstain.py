"""AbstainNode: terminal node when grounding fails after retry. terminal_reason='abstained'."""

import time
from typing import Any

from src.graph.constants import NODE_ABSTAIN
from src.graph.state import GraphState

ABSTAIN_MESSAGE = (
    "I don't have enough information to answer that question with confidence. "
    "Please try rephrasing or ask about a specific document or policy."
)


def abstain(
    state: GraphState,
    telemetry: Any,
) -> dict[str, Any]:
    """Writes: answer.final, terminal_reason='abstained', current_node, telemetry."""
    request_id = state.get("request_id", "")
    span = telemetry.start_span(NODE_ABSTAIN, request_id)

    duration_ms = (time.time() - span["start"]) * 1000
    telemetry.end_span(span, "SUCCESS")

    answer = dict(state.get("answer", {}) or {})
    answer["final"] = ABSTAIN_MESSAGE

    timings = dict(state.get("telemetry", {}).get("timings", {}))
    timings[NODE_ABSTAIN] = round(duration_ms, 2)
    telemetry_state = dict(state.get("telemetry", {}))
    telemetry_state["timings"] = timings

    return {
        "answer": answer,
        "terminal_reason": "abstained",
        "current_node": NODE_ABSTAIN,
        "telemetry": telemetry_state,
    }
