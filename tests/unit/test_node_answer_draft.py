"""Unit tests for AnswerDraftNode."""
import pytest

from src.graph.constants import NODE_ANSWER_DRAFT
from src.nodes.answer_draft import answer_draft
from src.services.answer_generator import AnswerGenerator
from src.services.prompt_registry import PromptRegistry
from src.services.telemetry_client import TelemetryClient
from tests.conftest import MockLLMClient, make_rag_state, make_route, make_state


def test_direct_mode_calls_generate_direct() -> None:
    """When route.mode is DIRECT, node calls generate_direct and sets answer.draft."""
    mock_llm = MockLLMClient(response="Direct answer here.")
    registry = PromptRegistry(prompts_dir="src/prompts", version="v1")
    gen = AnswerGenerator(prompt_registry=registry, llm_client=mock_llm)
    state = make_state(
        user_query_normalized="What is 2+2?",
        route=make_route(mode="DIRECT"),
    )
    out = answer_draft(state, gen, registry, TelemetryClient.get())
    assert out["answer"]["draft"] == "Direct answer here."
    assert mock_llm.calls[0]["user_message"] == "What is 2+2?"
    assert NODE_ANSWER_DRAFT in out["telemetry"]["timings"]


def test_rag_mode_calls_generate_grounded() -> None:
    """When route.mode is RAG, node calls generate_grounded with context."""
    mock_llm = MockLLMClient(response="From context: 15 days leave.")
    registry = PromptRegistry(prompts_dir="src/prompts", version="v1")
    gen = AnswerGenerator(prompt_registry=registry, llm_client=mock_llm)
    state = make_state(
        user_query_normalized="How much leave?",
        route=make_route(mode="RAG"),
        rag=make_rag_state(context_blob="[1] handbook: 15 days.", citations=[]),
    )
    out = answer_draft(state, gen, registry, TelemetryClient.get())
    assert "15 days" in out["answer"]["draft"]
    assert len(mock_llm.calls) == 1
    assert "[1] handbook" in mock_llm.calls[0]["user_message"]
