"""Unit tests for GroundingCheckNode."""

import pytest

from src.graph.state import CitationEntry
from src.nodes.grounding_check import grounding_check
from tests.conftest import make_chunk, make_state


@pytest.fixture
def state_with_draft_and_rag():
    answer = {
        "draft": "Employees get 15 days leave.",
        "final": "",
        "safety_notes": [],
        "citations": [],
        "grounding_passed": False,
    }
    cite = CitationEntry(
        ref_num=1,
        chunk_id="handbook.md#c12",
        source_path="docs/handbook.md",
        page=None,
        heading="Leave",
        score=0.9,
    )
    return make_state(
        answer=answer,
        rag={
            "query": "leave policy",
            "retrieved_chunks": [make_chunk(text="Employees get 15 days leave.", score=0.9)],
            "retrieval_scores": [0.9],
            "context_blob": "[1] Source: docs/handbook.md\nEmployees get 15 days leave.",
            "citations": [cite],
            "filters": {},
        },
        retry_count=0,
    )


@pytest.fixture
def mock_grounding_checker_pass():
    class Mock:
        def check_grounding(self, draft, context_blob):
            return True, [], 0.0

    return Mock()


@pytest.fixture
def mock_grounding_checker_fail():
    class Mock:
        def check_grounding(self, draft, context_blob):
            return False, ["Unsupported claim"], 0.5

    return Mock()


@pytest.fixture
def mock_telemetry():
    class Mock:
        def start_span(self, node_name, request_id):
            return {"node": node_name, "request_id": request_id, "start": __import__("time").time()}

        def end_span(self, span, status): ...

    return Mock()


def test_grounding_check_sets_grounding_passed_true(
    state_with_draft_and_rag, mock_grounding_checker_pass, mock_telemetry
):
    out = grounding_check(state_with_draft_and_rag, mock_grounding_checker_pass, mock_telemetry)
    assert out["answer"]["grounding_passed"] is True
    assert out.get("retry_count", 0) == 0


def test_grounding_check_increments_retry_count_on_fail(
    state_with_draft_and_rag, mock_grounding_checker_fail, mock_telemetry
):
    out = grounding_check(state_with_draft_and_rag, mock_grounding_checker_fail, mock_telemetry)
    assert out["answer"]["grounding_passed"] is False
    assert out["retry_count"] == 1
    assert "Unsupported claim" in (out["answer"].get("safety_notes") or [])


def test_grounding_check_appends_safety_notes(state_with_draft_and_rag, mock_telemetry):
    class Mock:
        def check_grounding(self, draft, context_blob):
            return False, ["Note A", "Note B"], 0.4

    out = grounding_check(state_with_draft_and_rag, Mock(), mock_telemetry)
    notes = out["answer"].get("safety_notes") or []
    assert "Note A" in notes and "Note B" in notes
