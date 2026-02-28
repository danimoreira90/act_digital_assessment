"""AnswerDraftNode: generates draft answer via LLM (direct or grounded)."""

import time
from datetime import UTC, datetime
from typing import Any

from src.graph.constants import NODE_ANSWER_DRAFT
from src.graph.state import GraphState


def answer_draft(
    state: GraphState,
    answer_generator: Any,
    prompt_registry: Any,
    telemetry: Any,
) -> dict[str, Any]:
    """Reads: user_query_normalized, route, rag. Writes: answer.draft, agent_calls, telemetry.
    Returns partial dict only (P1).
    """
    request_id = state.get("request_id", "")
    span = telemetry.start_span(NODE_ANSWER_DRAFT, request_id)
    query = state.get("user_query_normalized", "") or ""
    route = state.get("route", {}) or {}
    mode = route.get("mode", "DIRECT")
    rag = state.get("rag", {}) or {}
    context_blob = rag.get("context_blob", "") or ""
    citations = rag.get("citations", []) or []

    if mode == "DIRECT":
        system_prompt = prompt_registry.get("direct_answerer")
        draft = answer_generator.generate_direct(query, system_prompt)
    elif mode == "RAG":
        system_prompt = prompt_registry.get("rag_answerer")
        draft = answer_generator.generate_grounded(query, context_blob, citations, system_prompt)
    else:
        # SPECIALIST: for MVP treat as direct with direct_answerer
        system_prompt = prompt_registry.get("direct_answerer")
        draft = answer_generator.generate_direct(query, system_prompt)

    duration_ms = (time.time() - span["start"]) * 1000
    telemetry.end_span(span, "SUCCESS")

    now = datetime.now(UTC).isoformat()
    agent_calls = list(state.get("agent_calls", []) or [])
    agent_calls.append(
        {
            "agent_name": "AnswerDraft",
            "tool_name": "llm_generate",
            "inputs": {"mode": mode, "query_len": len(query)},
            "outputs": {"draft_len": len(draft)},
            "started_at": now,
            "ended_at": now,
            "status": "SUCCESS",
        }
    )

    timings = dict(state.get("telemetry", {}).get("timings", {}))
    timings[NODE_ANSWER_DRAFT] = round(duration_ms, 2)
    telemetry_state = dict(state.get("telemetry", {}))
    telemetry_state["timings"] = timings

    answer = dict(state.get("answer", {}) or {})
    answer["draft"] = draft

    return {
        "answer": answer,
        "agent_calls": agent_calls,
        "telemetry": telemetry_state,
    }
