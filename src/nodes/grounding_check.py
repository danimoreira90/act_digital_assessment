"""GroundingCheckNode: validates answer claims against cited chunks. Pass → grounding_passed=True; fail → retry_count++."""
import time
from typing import Any

from src.graph.constants import NODE_GROUNDING_CHECK
from src.graph.state import GraphState


def grounding_check(
    state: GraphState,
    grounding_checker: Any,
    telemetry: Any,
) -> dict:
    """Reads: answer.draft, rag.context_blob, rag.citations. Writes: answer.grounding_passed, answer.safety_notes, retry_count, current_node, telemetry."""
    request_id = state.get("request_id", "")
    span = telemetry.start_span(NODE_GROUNDING_CHECK, request_id)
    answer = dict(state.get("answer", {}) or {})
    rag = state.get("rag", {}) or {}
    draft = answer.get("draft", "") or ""
    context_blob = rag.get("context_blob", "") or ""

    try:
        passed, safety_notes, _ = grounding_checker.check_grounding(draft, context_blob)
    except Exception:
        passed = False
        safety_notes = ["Grounding check error."]

    duration_ms = (time.time() - span["start"]) * 1000
    telemetry.end_span(span, "SUCCESS")

    answer["grounding_passed"] = passed
    answer["safety_notes"] = list(answer.get("safety_notes", []) or []) + list(safety_notes)

    retry_count = int(state.get("retry_count", 0))
    if not passed:
        retry_count += 1

    timings = dict(state.get("telemetry", {}).get("timings", {}))
    timings[NODE_GROUNDING_CHECK] = round(duration_ms, 2)
    telemetry_state = dict(state.get("telemetry", {}))
    telemetry_state["timings"] = timings

    return {
        "answer": answer,
        "retry_count": retry_count,
        "current_node": NODE_GROUNDING_CHECK,
        "telemetry": telemetry_state,
    }
