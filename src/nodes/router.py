"""RouterNode: routes allowed queries to DIRECT, RAG, or SPECIALIST."""

import time
from typing import Any

from src.graph.constants import NODE_ROUTER
from src.graph.state import GraphState


def router(
    state: GraphState,
    router_service: Any,
    telemetry: Any,
) -> dict[str, Any]:
    """Reads: user_query_normalized, compliance. Writes: route, current_node, telemetry.timings.
    Returns partial dict only (P1).
    """
    request_id = state.get("request_id", "")
    span = telemetry.start_span(NODE_ROUTER, request_id)
    query = state.get("user_query_normalized", "") or ""
    compliance = state.get("compliance", {})
    available_specialists = ["Summarizer", "PolicyExplainer", "DocQA"]
    route = router_service.route(query, compliance, available_specialists)
    duration_ms = (time.time() - span["start"]) * 1000
    telemetry.end_span(span, "SUCCESS")

    timings = dict(state.get("telemetry", {}).get("timings", {}))
    timings[NODE_ROUTER] = round(duration_ms, 2)
    telemetry_state = dict(state.get("telemetry", {}))
    telemetry_state["timings"] = timings

    return {
        "route": route,
        "current_node": NODE_ROUTER,
        "telemetry": telemetry_state,
    }
