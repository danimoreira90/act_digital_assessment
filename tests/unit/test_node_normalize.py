"""Unit tests for NormalizeInputNode."""
import pytest

from src.graph.constants import NODE_NORMALIZE
from src.nodes.normalize import normalize_input
from src.services.normalizer import Normalizer
from src.services.telemetry_client import TelemetryClient
from tests.conftest import make_state


def test_normalizes_raw_query() -> None:
    """Node normalizes user_query_raw and sets user_query_normalized and language_detected."""
    state = make_state(user_query_raw="  How do I onboard a new employee?  ")
    normalizer = Normalizer(data_dir="data")
    telemetry = TelemetryClient.get()
    out = normalize_input(state, normalizer, telemetry)
    assert "user_query_normalized" in out
    assert "onboard" in out["user_query_normalized"].lower()
    assert "language_detected" in out
    assert out["language_detected"] == "en"
    assert out["current_node"] == NODE_NORMALIZE


def test_detects_language() -> None:
    """Language is detected and written to state."""
    state = make_state(user_query_raw="What is our leave policy?")
    normalizer = Normalizer(data_dir="data")
    telemetry = TelemetryClient.get()
    out = normalize_input(state, normalizer, telemetry)
    assert out["language_detected"] in ("en", "en-US") or len(out["language_detected"]) == 2


def test_records_timing() -> None:
    """Telemetry timings include normalize node duration."""
    state = make_state(user_query_raw="test")
    normalizer = Normalizer(data_dir="data")
    telemetry = TelemetryClient.get()
    out = normalize_input(state, normalizer, telemetry)
    assert "telemetry" in out
    assert "timings" in out["telemetry"]
    assert NODE_NORMALIZE in out["telemetry"]["timings"]
    assert isinstance(out["telemetry"]["timings"][NODE_NORMALIZE], (int, float))


def test_empty_query_handled() -> None:
    """Empty or whitespace-only query yields empty normalized string."""
    state = make_state(user_query_raw="   ")
    normalizer = Normalizer(data_dir="data")
    telemetry = TelemetryClient.get()
    out = normalize_input(state, normalizer, telemetry)
    assert out["user_query_normalized"] == "" or not out["user_query_normalized"].strip()
