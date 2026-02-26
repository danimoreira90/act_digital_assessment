"""NormalizeInputNode: normalizes raw user query and detects language."""
import time
from typing import Any

from src.graph.constants import NODE_NORMALIZE
from src.graph.state import GraphState


def normalize_input(
    state: GraphState,
    normalizer: Any,
    telemetry: Any,
) -> dict:
    """Reads: user_query_raw. Writes: user_query_normalized, language_detected, current_node, telemetry (timings).
    Returns partial dict only (P1).
    """
    request_id = state.get("request_id", "")
    span = telemetry.start_span(NODE_NORMALIZE, request_id)
    try:
        raw = state.get("user_query_raw", "") or ""
        normalized, language = normalizer.normalize(raw)
        if not normalized.strip():
            normalized = ""
    except Exception:
        normalized = ""
        language = "en"
    finally:
        duration_ms = (time.time() - span["start"]) * 1000
        telemetry.end_span(span, "SUCCESS")

    timings = dict(state.get("telemetry", {}).get("timings", {}))
    timings[NODE_NORMALIZE] = round(duration_ms, 2)
    telemetry_state = dict(state.get("telemetry", {}))
    telemetry_state["timings"] = timings

    return {
        "user_query_normalized": normalized,
        "language_detected": language,
        "current_node": NODE_NORMALIZE,
        "telemetry": telemetry_state,
    }
