"""Unit tests for AbstainNode."""

import pytest

from src.nodes.abstain import ABSTAIN_MESSAGE, abstain
from tests.conftest import make_state


@pytest.fixture
def mock_telemetry():
    class Mock:
        def start_span(self, node_name, request_id):
            return {"node": node_name, "request_id": request_id, "start": __import__("time").time()}

        def end_span(self, span, status): ...

    return Mock()


def test_abstain_sets_final_and_terminal_reason(mock_telemetry):
    state = make_state()
    out = abstain(state, mock_telemetry)
    assert out["answer"]["final"] == ABSTAIN_MESSAGE
    assert out["terminal_reason"] == "abstained"


def test_abstain_message_contains_expected_phrase():
    assert "don't have enough information" in ABSTAIN_MESSAGE
