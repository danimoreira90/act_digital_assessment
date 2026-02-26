"""Unit tests for RouterService."""
import pytest

from src.services.router_service import RouterService
from tests.conftest import make_compliance


@pytest.fixture
def router() -> RouterService:
    return RouterService()


@pytest.fixture
def specialists() -> list[str]:
    return ["Summarizer", "PolicyExplainer", "DocQA"]


def test_routes_general_question_to_direct(
    router: RouterService, specialists: list[str]
) -> None:
    """General question with no RAG/specialist signals → DIRECT."""
    comp = make_compliance(decision="ALLOWED")
    decision = router.route("What is the capital of France?", comp, specialists)
    assert decision["mode"] == "DIRECT"
    assert decision["specialist_name"] is None


def test_routes_policy_question_to_rag(
    router: RouterService, specialists: list[str]
) -> None:
    """Query containing 'our policy' or 'handbook' → RAG."""
    comp = make_compliance(decision="ALLOWED")
    decision = router.route("What does our policy say about leave?", comp, specialists)
    assert decision["mode"] == "RAG"
    assert "policy" in decision["reason"].lower() or "rag" in decision["reason"].lower()


def test_rag_route_with_separated_keywords(
    router: RouterService, specialists: list[str]
) -> None:
    """Query with 'our' and 'policy' separated (e.g. 'our annual leave policy') → RAG."""
    comp = make_compliance(decision="ALLOWED")
    decision = router.route("what is our annual leave policy", comp, specialists)
    assert decision["mode"] == "RAG"
    assert "rag" in decision["reason"].lower()


def test_routes_summarize_to_specialist(
    router: RouterService, specialists: list[str]
) -> None:
    """Query containing 'summarize' → SPECIALIST Summarizer."""
    comp = make_compliance(decision="ALLOWED")
    decision = router.route("Summarize the Q3 report", comp, specialists)
    assert decision["mode"] == "SPECIALIST"
    assert decision["specialist_name"] == "Summarizer"


def test_routes_explain_policy_to_specialist(
    router: RouterService, specialists: list[str]
) -> None:
    """Query matching 'explain ... policy' → SPECIALIST PolicyExplainer."""
    comp = make_compliance(decision="ALLOWED")
    decision = router.route("Explain the vacation policy", comp, specialists)
    assert decision["mode"] == "SPECIALIST"
    assert decision["specialist_name"] == "PolicyExplainer"


def test_blocked_query_raises_valueerror(router: RouterService) -> None:
    """If compliance is BLOCKED, route() raises ValueError."""
    comp = make_compliance(decision="BLOCKED", categories=["politics"])
    with pytest.raises(ValueError, match="BLOCKED"):
        router.route("any query", comp, [])


def test_ambiguous_defaults_to_direct(
    router: RouterService, specialists: list[str]
) -> None:
    """Query with no clear signal defaults to DIRECT."""
    comp = make_compliance(decision="ALLOWED")
    decision = router.route("How do I reset my password?", comp, specialists)
    assert decision["mode"] == "DIRECT"
