"""Unit tests for graph guard functions (pure, read-only)."""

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
from src.graph.guards import (
    after_answer_draft,
    grounding_result,
    is_blocked,
    retrieval_confidence,
    route_mode,
)
from tests.conftest import make_chunk, make_compliance, make_rag_state, make_route, make_state


def test_is_blocked_returns_refusal_when_blocked():
    state = make_state(compliance=make_compliance(decision="BLOCKED"))
    assert is_blocked(state) == NODE_REFUSAL


def test_is_blocked_returns_router_when_allowed():
    state = make_state(compliance=make_compliance(decision="ALLOWED"))
    assert is_blocked(state) == NODE_ROUTER


def test_route_mode_returns_rag_retrieve_for_rag():
    state = make_state(route=make_route(mode="RAG"))
    assert route_mode(state) == NODE_RAG_RETRIEVE


def test_route_mode_returns_answer_draft_for_direct():
    state = make_state(route=make_route(mode="DIRECT"))
    assert route_mode(state) == NODE_ANSWER_DRAFT


def test_route_mode_returns_specialist_for_specialist():
    state = make_state(route=make_route(mode="SPECIALIST"))
    assert route_mode(state) == NODE_SPECIALIST


def test_retrieval_confidence_returns_ask_clarifying_when_no_scores():
    state = make_state(rag=make_rag_state(retrieved_chunks=[]))
    assert retrieval_confidence(state) == NODE_ASK_CLARIFYING


def test_retrieval_confidence_returns_ask_clarifying_when_low_score():
    state = make_state(rag=make_rag_state(retrieved_chunks=[make_chunk(score=0.2)]))
    assert retrieval_confidence(state) == NODE_ASK_CLARIFYING


def test_retrieval_confidence_returns_context_assemble_when_above_threshold():
    state = make_state(rag=make_rag_state(retrieved_chunks=[make_chunk(score=0.9)]))
    assert retrieval_confidence(state) == NODE_CONTEXT_ASSEMBLE


def test_grounding_result_returns_finalize_when_passed():
    ans = {
        "draft": "x",
        "final": "",
        "safety_notes": [],
        "citations": [],
        "grounding_passed": True,
    }
    state = make_state(answer=ans, retry_count=0)
    assert grounding_result(state) == NODE_FINALIZE


def test_grounding_result_returns_answer_draft_on_fail_with_retries_left():
    ans = {
        "draft": "x",
        "final": "",
        "safety_notes": [],
        "citations": [],
        "grounding_passed": False,
    }
    state = make_state(answer=ans, retry_count=0)
    assert grounding_result(state) == NODE_ANSWER_DRAFT


def test_grounding_result_returns_abstain_when_no_retries_left():
    ans = {
        "draft": "x",
        "final": "",
        "safety_notes": [],
        "citations": [],
        "grounding_passed": False,
    }
    state = make_state(answer=ans, retry_count=2)
    assert grounding_result(state) == NODE_ABSTAIN


def test_after_answer_draft_returns_grounding_check_for_rag():
    state = make_state(route=make_route(mode="RAG"))
    assert after_answer_draft(state) == NODE_GROUNDING_CHECK


def test_after_answer_draft_returns_finalize_for_direct():
    state = make_state(route=make_route(mode="DIRECT"))
    assert after_answer_draft(state) == NODE_FINALIZE


def test_guards_do_not_mutate_state():
    state = make_state(compliance=make_compliance(decision="ALLOWED"))
    snap = dict(state)
    is_blocked(state)
    route_mode(state)
    assert state == snap
