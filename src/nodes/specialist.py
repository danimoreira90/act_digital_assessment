"""SpecialistAgentNode: DocQA, PolicyExplainer, or Summarizer. MVP: uses direct answerer."""

import time
from datetime import UTC, datetime
from typing import Any

from src.graph.constants import NODE_SPECIALIST
from src.graph.state import GraphState


def specialist(
    state: GraphState,
    answer_generator: Any,
    prompt_registry: Any,
    telemetry: Any,
) -> dict[str, Any]:
    """Reads: user_query_normalized, route. Writes: draft, agent_calls, telemetry. MVP direct."""
    request_id = state.get("request_id", "")
    span = telemetry.start_span(NODE_SPECIALIST, request_id)
    query = state.get("user_query_normalized", "") or ""
    system_prompt = prompt_registry.get("direct_answerer")
    draft = answer_generator.generate_direct(query, system_prompt)

    duration_ms = (time.time() - span["start"]) * 1000
    telemetry.end_span(span, "SUCCESS")

    now = datetime.now(UTC).isoformat()
    agent_calls = list(state.get("agent_calls", []) or [])
    agent_calls.append(
        {
            "agent_name": "Specialist",
            "tool_name": "llm_generate",
            "inputs": {"query_len": len(query)},
            "outputs": {"draft_len": len(draft)},
            "started_at": now,
            "ended_at": now,
            "status": "SUCCESS",
        }
    )

    timings = dict(state.get("telemetry", {}).get("timings", {}))
    timings[NODE_SPECIALIST] = round(duration_ms, 2)
    telemetry_state = dict(state.get("telemetry", {}))
    telemetry_state["timings"] = timings

    answer = dict(state.get("answer", {}) or {})
    answer["draft"] = draft

    return {
        "answer": answer,
        "agent_calls": agent_calls,
        "current_node": NODE_SPECIALIST,
        "telemetry": telemetry_state,
    }
