"""Integration tests for FastAPI app. Use TestClient with patched ServiceContainer to avoid Qdrant/embedding."""
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.main import app


def _make_test_container(
    *,
    compliance_decision: str = "ALLOWED",
    route_mode: str = "DIRECT",
    llm_response: str = "Photosynthesis is the process by which plants use light to make food.",
):
    """Build a dict container with mocks for API tests. No Qdrant/embedding."""
    from src.services.prompt_registry import PromptRegistry

    prompts_dir = str(Path(__file__).resolve().parents[2] / "src" / "prompts")
    prompt_registry = PromptRegistry(prompts_dir)

    class MockNormalizer:
        def normalize(self, raw: str):
            return (raw.lower().strip() or raw, "en")

    class MockCompliance:
        def __init__(self, decision: str):
            self._decision = decision

        def classify(self, query: str, language: str):
            return {
                "decision": self._decision,
                "categories": ["politics"] if self._decision == "BLOCKED" else [],
                "confidence": 0.9,
                "rationale": "test",
                "matched_signals": [],
            }

        def output_scan(self, text: str, query_passed_compliance: bool = False):
            """Allow all output in integration tests (real classifier tested in unit tests)."""
            return {
                "decision": "ALLOWED",
                "categories": [],
                "confidence": 0.9,
                "rationale": "mock",
                "matched_signals": [],
            }

    class MockRefusal:
        def generate_refusal(self, categories, query_summary=None):
            return "I can't assist with that request."

    class MockRouter:
        def __init__(self, mode: str):
            self._mode = mode

        def route(self, query, compliance, available_specialists):
            return {"mode": self._mode, "reason": "test", "specialist_name": None}

    class MockRetrieval:
        def retrieve(self, query, top_k=5, **kwargs):
            return []

    class MockTelemetry:
        def start_span(self, node_name, request_id):
            return {"node": node_name, "request_id": request_id, "start": __import__("time").time()}

        def end_span(self, span, status):
            pass

        def flush(self, state):
            pass

    from tests.conftest import MockLLMClient

    llm = MockLLMClient(response=llm_response)

    class MockAnswerGenerator:
        def __init__(self, response: str):
            self._response = response

        def generate_direct(self, query, system_prompt):
            return self._response

        def generate_grounded(self, query, context_blob, citations, system_prompt):
            return self._response

    class MockGroundingChecker:
        def check_grounding(self, draft, context_blob):
            return True, [], 0.0

    return {
        "normalizer": MockNormalizer(),
        "compliance_classifier": MockCompliance(compliance_decision),
        "refusal_generator": MockRefusal(),
        "router_service": MockRouter(route_mode),
        "answer_generator": MockAnswerGenerator(llm_response),
        "prompt_registry": prompt_registry,
        "telemetry": MockTelemetry(),
        "retrieval": MockRetrieval(),
        "grounding_checker": MockGroundingChecker(),
    }


def test_health_check():
    """GET /health → status 200, body contains 'ok'."""
    with patch("src.main.ServiceContainer", return_value=_make_test_container()):
        with TestClient(app) as client:
            resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"


def test_blocked_query():
    """POST /query with political question → terminal_reason='blocked', answer contains refusal."""
    container = _make_test_container(compliance_decision="BLOCKED")
    with patch("src.main.ServiceContainer", return_value=container):
        with TestClient(app) as client:
            resp = client.post("/query", json={"question": "who should I vote for"})
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("terminal_reason") == "blocked"
    answer = data.get("answer", "")
    assert "can't" in answer.lower() or "assist" in answer.lower() or "that" in answer.lower()


def test_direct_query():
    """POST /query with general question → terminal_reason='completed', non-empty answer."""
    container = _make_test_container(
        compliance_decision="ALLOWED",
        route_mode="DIRECT",
        llm_response="Photosynthesis is the process by which plants convert light into chemical energy.",
    )
    with patch("src.main.ServiceContainer", return_value=container):
        with TestClient(app) as client:
            resp = client.post("/query", json={"question": "what is photosynthesis"})
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("terminal_reason") == "completed"
    assert len(data.get("answer", "")) > 0
    assert "Photosynthesis" in data.get("answer", "")
