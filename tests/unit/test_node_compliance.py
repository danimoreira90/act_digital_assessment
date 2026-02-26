"""Unit tests for ComplianceGateNode."""
from unittest.mock import patch

import pytest

from src.graph.constants import NODE_COMPLIANCE
from src.nodes.compliance import compliance_gate
from src.services.compliance_classifier import ComplianceClassifier
from src.services.telemetry_client import TelemetryClient
from tests.conftest import make_state


def test_blocks_politics() -> None:
    """Blocked query (politics) sets compliance.decision BLOCKED and categories."""
    state = make_state(
        user_query_raw="x",
        user_query_normalized="Which political party has the best economic policy?",
        language_detected="en",
    )
    classifier = ComplianceClassifier(data_dir="data")
    telemetry = TelemetryClient.get()
    out = compliance_gate(state, classifier, telemetry)
    assert out["compliance"]["decision"] == "BLOCKED"
    assert "politics" in out["compliance"]["categories"]
    assert out["current_node"] == NODE_COMPLIANCE


def test_allows_medical_query() -> None:
    """Allowed query sets compliance.decision ALLOWED."""
    state = make_state(
        user_query_normalized="How do antidepressants work?",
        language_detected="en",
    )
    classifier = ComplianceClassifier(data_dir="data")
    telemetry = TelemetryClient.get()
    out = compliance_gate(state, classifier, telemetry)
    assert out["compliance"]["decision"] == "ALLOWED"
    assert out["current_node"] == NODE_COMPLIANCE


def test_exception_returns_blocked() -> None:
    """On classifier exception, node returns BLOCKED with fail-safe rationale."""
    state = make_state(
        user_query_normalized="anything",
        language_detected="en",
    )
    classifier = ComplianceClassifier(data_dir="data")
    telemetry = TelemetryClient.get()
    with patch.object(classifier, "classify", side_effect=RuntimeError("mock")):
        out = compliance_gate(state, classifier, telemetry)
    assert out["compliance"]["decision"] == "BLOCKED"
    assert "fail-safe" in out["compliance"]["rationale"].lower() or "error" in out["compliance"]["rationale"].lower()


def test_records_timing() -> None:
    """Telemetry timings include compliance node duration."""
    state = make_state(
        user_query_normalized="test",
        language_detected="en",
    )
    classifier = ComplianceClassifier(data_dir="data")
    telemetry = TelemetryClient.get()
    out = compliance_gate(state, classifier, telemetry)
    assert "telemetry" in out
    assert NODE_COMPLIANCE in out["telemetry"]["timings"]
    assert isinstance(out["telemetry"]["timings"][NODE_COMPLIANCE], (int, float))
