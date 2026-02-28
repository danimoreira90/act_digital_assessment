"""Edge guard functions — pure, no side effects. Return node name constants only (P13)."""

from typing import cast

from src.graph.constants import (
    NODE_ABSTAIN,
    NODE_ANSWER_DRAFT,
    NODE_ASK_CLARIFYING,
    NODE_CONTEXT_ASSEMBLE,
    NODE_FINALIZE,
    NODE_GROUNDING_CHECK,
    NODE_RAG_RETRIEVE,
    NODE_REFUSAL,
    NODE_ROUTER,
    NODE_SPECIALIST,
)
from src.graph.state import GraphState

# Read-only constants for pure guards (no config import).
RETRIEVAL_LOW_CONFIDENCE_THRESHOLD = 0.35
MAX_GROUNDING_RETRIES = 1


def is_blocked(state: GraphState) -> str:
    """After compliance: route to refusal or router. Pure (read-only)."""
    compliance = state.get("compliance") or {}
    if compliance.get("decision") == "BLOCKED":
        return NODE_REFUSAL
    return NODE_ROUTER


def route_mode(state: GraphState) -> str:
    """After router: route to answer_draft, rag_retrieve, or specialist. Pure."""
    route = state.get("route") or {}
    mode = (route.get("mode") or "DIRECT").upper()
    if mode == "RAG":
        return NODE_RAG_RETRIEVE
    if mode == "SPECIALIST":
        return NODE_SPECIALIST
    return NODE_ANSWER_DRAFT


def retrieval_confidence(state: GraphState) -> str:
    """After rag_retrieve: low confidence → ask_clarifying, else context_assemble. Pure."""
    rag = state.get("rag", {})
    chunks = rag.get("retrieved_chunks", [])

    if not chunks:
        return NODE_ASK_CLARIFYING

    scores = list(rag.get("retrieval_scores") or [])
    if not scores:
        scores = [float(cast("float", c.get("similarity", c.get("score", 0.0)))) for c in chunks]

    max_score = max(scores) if scores else 0.0

    if max_score < RETRIEVAL_LOW_CONFIDENCE_THRESHOLD:
        return NODE_ASK_CLARIFYING
    return NODE_CONTEXT_ASSEMBLE


def after_answer_draft(state: GraphState) -> str:
    """After answer_draft: RAG path → grounding_check; direct/specialist → finalize. Pure."""
    route = state.get("route") or {}
    if (route.get("mode") or "").upper() == "RAG":
        return NODE_GROUNDING_CHECK
    return NODE_FINALIZE


def grounding_result(state: GraphState) -> str:
    """After grounding_check: pass→finalize; fail+retries→answer_draft; else abstain. Pure."""
    answer = state.get("answer") or {}
    if answer.get("grounding_passed") is True:
        return NODE_FINALIZE
    retry_count = int(state.get("retry_count", 0))
    if retry_count <= MAX_GROUNDING_RETRIES:
        return NODE_ANSWER_DRAFT
    return NODE_ABSTAIN
