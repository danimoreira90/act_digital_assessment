"""Canonical GraphState TypedDict and state sub-types.

Mirrors docs/contracts/interfaces.py. All nodes read/write only their declared fields.
"""

from __future__ import annotations

from typing import Any, Literal, TypedDict


class ComplianceResult(TypedDict):
    """Result of the compliance classification pipeline."""

    decision: Literal["ALLOWED", "BLOCKED"]
    categories: list[str]
    confidence: float
    rationale: str
    matched_signals: list[str]


class RouteDecision(TypedDict):
    """Routing decision for an allowed query."""

    mode: Literal["DIRECT", "RAG", "SPECIALIST"]
    reason: str
    specialist_name: str | None


class RetrievedChunk(TypedDict):
    """A single retrieved document chunk with metadata."""

    chunk_id: str
    doc_id: str
    source_path: str
    page: int | None
    heading: str | None
    text: str
    score: float
    metadata: dict[str, Any]


class CitationEntry(TypedDict):
    """Maps a reference number to a source chunk."""

    ref_num: int
    chunk_id: str
    source_path: str
    page: int | None
    heading: str | None
    score: float


class RAGState(TypedDict):
    """RAG pipeline state accumulated across nodes."""

    query: str
    filters: dict[str, Any]
    retrieved_chunks: list[RetrievedChunk]
    retrieval_scores: list[float]
    context_blob: str
    citations: list[CitationEntry]


class AgentCall(TypedDict):
    """Record of a single agent/tool invocation."""

    agent_name: str
    tool_name: str
    inputs: dict[str, Any]
    outputs: dict[str, Any]
    started_at: str
    ended_at: str
    status: Literal["SUCCESS", "FAILURE", "TIMEOUT"]


class AnswerState(TypedDict):
    """Answer generation state."""

    draft: str
    final: str
    safety_notes: list[str]
    citations: list[dict[str, Any]]
    grounding_passed: bool


class TelemetryState(TypedDict):
    """Accumulated telemetry for the entire request."""

    timings: dict[str, float]
    token_usage_est: dict[str, int]
    cost_est: float
    errors: list[dict[str, Any]]


class GraphState(TypedDict):
    """The single canonical state object flowing through the LangGraph."""

    request_id: str
    user_query_raw: str
    user_query_normalized: str
    language_detected: str
    compliance: ComplianceResult
    route: RouteDecision
    rag: RAGState
    agent_calls: list[AgentCall]
    answer: AnswerState
    telemetry: TelemetryState
    current_node: str
    retry_count: int
    terminal_reason: Literal["completed", "blocked", "abstained", "clarifying", "error"]


def create_initial_state(request_id: str, user_query: str) -> GraphState:
    """Factory for initial graph state. API layer calls this before graph.invoke()."""
    return GraphState(
        request_id=request_id,
        user_query_raw=user_query,
        user_query_normalized="",
        language_detected="",
        compliance=ComplianceResult(
            decision="ALLOWED",
            categories=[],
            confidence=0.0,
            rationale="",
            matched_signals=[],
        ),
        route=RouteDecision(mode="DIRECT", reason="", specialist_name=None),
        rag=RAGState(
            query="",
            filters={},
            retrieved_chunks=[],
            retrieval_scores=[],
            context_blob="",
            citations=[],
        ),
        agent_calls=[],
        answer=AnswerState(
            draft="",
            final="",
            safety_notes=[],
            citations=[],
            grounding_passed=False,
        ),
        telemetry=TelemetryState(
            timings={},
            token_usage_est={"prompt_tokens": 0, "completion_tokens": 0},
            cost_est=0.0,
            errors=[],
        ),
        current_node="",
        retry_count=0,
        terminal_reason="completed",
    )
