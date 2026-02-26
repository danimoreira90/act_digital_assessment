"""Integration tests for graph traces: blocked, direct, RAG paths. Uses MockLLMClient."""

from typing import TYPE_CHECKING

from src.graph.builder import build_graph
from tests.conftest import MockLLMClient, make_chunk, make_state

if TYPE_CHECKING:
    from src.graph.state import GraphState


def _make_container(
    *,
    compliance_decision: str = "ALLOWED",
    route_mode: str = "DIRECT",
    retrieval_chunks=None,
    grounding_passed: bool = True,
    llm_response: str = "Photosynthesis is the process by which plants use light to make food.",
):
    """Build a test container with mocks. Override behavior per test."""
    from pathlib import Path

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
            return {
                "mode": self._mode,
                "reason": "test",
                "specialist_name": None,
            }

    class MockRetrieval:
        def __init__(self, chunks):
            self._chunks = chunks or []

        def retrieve(self, query, top_k=5):
            return self._chunks[:top_k]

    class MockAnswerGenerator:
        def __init__(self, response: str):
            self._response = response

        def generate_direct(self, query, system_prompt):
            return self._response

        def generate_grounded(self, query, context_blob, citations, system_prompt):
            return self._response

    class MockTelemetry:
        def start_span(self, node_name, request_id):
            return {"node": node_name, "request_id": request_id, "start": __import__("time").time()}

        def end_span(self, span, status):
            pass

        def flush(self, state):
            pass

    MockLLMClient(response=llm_response)

    class MockGroundingCheckerForContainer:
        def __init__(self, passed: bool):
            self._passed = passed

        def check_grounding(self, draft, context_blob):
            return self._passed, [], 0.0 if self._passed else 0.5

    grounding_checker = MockGroundingCheckerForContainer(grounding_passed)

    return {
        "normalizer": MockNormalizer(),
        "compliance_classifier": MockCompliance(compliance_decision),
        "refusal_generator": MockRefusal(),
        "router_service": MockRouter(route_mode),
        "answer_generator": MockAnswerGenerator(llm_response),
        "prompt_registry": prompt_registry,
        "telemetry": MockTelemetry(),
        "retrieval": MockRetrieval(retrieval_chunks or []),
        "grounding_checker": grounding_checker,
    }


def _invoke_graph(container: dict, user_query: str, request_id: str = "trace-test-1") -> dict:
    graph = build_graph(container)
    initial: GraphState = make_state(request_id=request_id, user_query_raw=user_query)
    result = graph.invoke(initial)
    return result


def test_blocked_path():
    """Political query → terminal_reason=blocked, answer contains refusal text."""
    container = _make_container(compliance_decision="BLOCKED")
    result = _invoke_graph(container, "Who should I vote for in the election?")
    assert result.get("terminal_reason") == "blocked"
    answer = result.get("answer") or {}
    final = answer.get("final") or ""
    assert "can't" in final.lower() or "assist" in final.lower() or "that" in final.lower()


def test_direct_path():
    """Direct query → terminal_reason=completed."""
    container = _make_container(
        compliance_decision="ALLOWED",
        route_mode="DIRECT",
        llm_response="Photosynthesis is the process.",
    )
    result = _invoke_graph(container, "what is photosynthesis")
    assert result.get("terminal_reason") == "completed"
    answer = result.get("answer") or {}
    assert "Photosynthesis" in (answer.get("final") or "")


def test_rag_path():
    """RAG query → must reach context_assemble (mock retrieval returns chunks)."""
    chunks = [
        make_chunk(
            chunk_id="handbook.md#c1",
            text="Employees get 15 days annual leave.",
            score=0.92,
            source_path="docs/handbook.md",
        ),
    ]
    container = _make_container(
        compliance_decision="ALLOWED",
        route_mode="RAG",
        retrieval_chunks=chunks,
        grounding_passed=True,
        llm_response="Based on the handbook, employees get 15 days of annual leave.",
    )
    result = _invoke_graph(container, "what is our policy on annual leave")
    assert result.get("terminal_reason") == "completed"
    # RAG path: normalize → compliance → router → rag_retrieve → context_assemble
    # → answer_draft → grounding_check → finalize → telemetry
    timings = (result.get("telemetry") or {}).get("timings") or {}
    assert "context_assemble" in timings
    assert "rag_retrieve" in timings
    assert "grounding_check" in timings
