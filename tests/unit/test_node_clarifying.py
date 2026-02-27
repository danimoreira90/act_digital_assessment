"""Unit tests for AskClarifyingNode."""

import pytest

from src.nodes.clarifying import ask_clarifying
from tests.conftest import make_state


@pytest.fixture
def mock_registry():
    class Mock:
        def render(self, name, **kwargs):
            assert name == "clarifying_question"
            q = kwargs.get("user_query", "")
            return f"Could you clarify: {q}"

    return Mock()


@pytest.fixture
def mock_telemetry():
    class Mock:
        def start_span(self, node_name, request_id):
            return {"node": node_name, "request_id": request_id, "start": __import__("time").time()}

        def end_span(self, span, status): ...

    return Mock()


def test_clarifying_sets_final_and_terminal_reason(mock_registry, mock_telemetry):
    state = make_state(user_query_normalized="what is the policy on X?")
    out = ask_clarifying(state, mock_registry, mock_telemetry)
    assert "clarify" in out["answer"]["final"].lower() or "policy" in out["answer"]["final"].lower()
    assert out["terminal_reason"] == "clarifying"
