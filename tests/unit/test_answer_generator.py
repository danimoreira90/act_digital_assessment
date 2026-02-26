"""Unit tests for AnswerGenerator. Mock LLM client."""
import pytest

from src.services.answer_generator import AnswerGenerator
from src.services.prompt_registry import PromptRegistry
from tests.conftest import MockLLMClient


def test_generate_direct_returns_llm_response() -> None:
    """generate_direct calls LLM with system_prompt and query, returns response."""
    mock_llm = MockLLMClient(response="This is the direct answer.")
    registry = PromptRegistry(prompts_dir="src/prompts", version="v1")
    gen = AnswerGenerator(prompt_registry=registry, llm_client=mock_llm)
    result = gen.generate_direct("What is 2+2?", "You are a math tutor.")
    assert result == "This is the direct answer."
    assert len(mock_llm.calls) == 1
    assert mock_llm.calls[0]["system_prompt"] == "You are a math tutor."
    assert mock_llm.calls[0]["user_message"] == "What is 2+2?"


def test_generate_grounded_uses_rag_template_and_returns_response() -> None:
    """generate_grounded builds user message from rag_user_template and calls LLM."""
    mock_llm = MockLLMClient(response="Based on the context, employees get 15 days leave.")
    registry = PromptRegistry(prompts_dir="src/prompts", version="v1")
    gen = AnswerGenerator(prompt_registry=registry, llm_client=mock_llm)
    context = "[1] Source: handbook.md\nLeave: 15 days."
    citations: list[dict] = []
    result = gen.generate_grounded(
        "How much leave?",
        context_blob=context,
        citation_map=citations,
        system_prompt="Answer from context only.",
    )
    assert "15 days" in result
    assert len(mock_llm.calls) == 1
    user_msg = mock_llm.calls[0]["user_message"]
    assert context in user_msg
    assert "How much leave?" in user_msg
