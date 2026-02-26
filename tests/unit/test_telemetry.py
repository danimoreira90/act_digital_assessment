"""Unit tests for TelemetryClient."""
import time

import pytest

from src.services.telemetry_client import TelemetryClient


def test_start_end_span_records_duration() -> None:
    """Start span, sleep briefly, end span — no exception."""
    client = TelemetryClient.get()
    span = client.start_span("test_node", "req-1")
    time.sleep(0.01)
    client.end_span(span, "SUCCESS")
    # No exception; span records duration internally and logs


def test_telemetry_failure_does_not_raise() -> None:
    """Pass invalid span to end_span — must not raise."""
    client = TelemetryClient.get()
    client.end_span({}, "FAILURE", "garbage")  # type: ignore[arg-type]
    client.end_span({"start": "not_a_number"}, "FAILURE")  # type: ignore[dict-item]
    # No exception


def test_singleton() -> None:
    """TelemetryClient.get() returns the same instance."""
    a = TelemetryClient.get()
    b = TelemetryClient.get()
    assert a is b
