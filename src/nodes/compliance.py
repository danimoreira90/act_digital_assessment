"""ComplianceGateNode: classifies query against blocked-topic policy."""
import time
from typing import Any

from src.graph.constants import NODE_COMPLIANCE
from src.graph.state import ComplianceResult, GraphState


def _blocked_failsafe(rationale: str = "classifier error (fail-safe)") -> ComplianceResult:
    return {
        "decision": "BLOCKED",
        "categories": ["unknown"],
        "confidence": 0.0,
        "rationale": rationale,
        "matched_signals": [],
    }


def compliance_gate(
    state: GraphState,
    classifier: Any,
    telemetry: Any,
) -> dict:
    """Reads: user_query_normalized, language_detected. Writes: compliance, current_node, telemetry (timings).
    On exception → BLOCKED with rationale 'classifier error (fail-safe)'.
    Returns partial dict only (P1).
    """
    request_id = state.get("request_id", "")
    span = telemetry.start_span(NODE_COMPLIANCE, request_id)
    try:
        query = state.get("user_query_normalized", "") or ""
        language = state.get("language_detected", "en")
        compliance = classifier.classify(query, language)
    except Exception:
        compliance = _blocked_failsafe()
    finally:
        duration_ms = (time.time() - span["start"]) * 1000
        telemetry.end_span(span, "SUCCESS")

    timings = dict(state.get("telemetry", {}).get("timings", {}))
    timings[NODE_COMPLIANCE] = round(duration_ms, 2)
    telemetry_state = dict(state.get("telemetry", {}))
    telemetry_state["timings"] = timings

    return {
        "compliance": compliance,
        "current_node": NODE_COMPLIANCE,
        "telemetry": telemetry_state,
    }
