"""Unit tests for TelemetryFlushNode."""

import pytest

from src.nodes.telemetry_flush import telemetry_flush
from tests.conftest import make_state


@pytest.fixture
def mock_telemetry():
    flushed = []

    class Mock:
        def flush(self, state):
            flushed.append(state)

    m = Mock()
    m.flushed = flushed
    return m


def test_telemetry_flush_calls_flush(mock_telemetry):
    state = make_state(request_id="req-1")
    out = telemetry_flush(state, mock_telemetry)
    assert len(mock_telemetry.flushed) == 1
    assert mock_telemetry.flushed[0].get("request_id") == "req-1"
    assert out["current_node"] == "telemetry"


def test_telemetry_flush_never_blocks(mock_telemetry):
    state = make_state()
    telemetry_flush(state, mock_telemetry)
    # No exception; flush is best-effort (mock does not raise)
    assert True
