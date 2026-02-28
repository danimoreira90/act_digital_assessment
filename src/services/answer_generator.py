"""LLM-based answer generation. Uses PromptRegistry. Implements AnswerGeneratorProtocol."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.graph.state import CitationEntry


class AnswerGenerator:
    """Uses LLM client and prompt registry. Timeout/retry handled by LLM client."""

    def __init__(self, prompt_registry: Any, llm_client: Any) -> None:
        self._registry: Any = prompt_registry
        self._llm: Any = llm_client

    def generate_direct(self, query: str, system_prompt: str) -> str:
        """Generate direct answer (no RAG context)."""
        response = self._llm.chat_completion(system_prompt, query)
        return (response or "").strip()

    def generate_grounded(
        self,
        query: str,
        context_blob: str,
        citation_map: list[CitationEntry],
        system_prompt: str,
    ) -> str:
        """Generate grounded answer; user message built from rag_user_template."""
        user_message = self._registry.render(
            "rag_user_template",
            context_blob=context_blob or "",
            user_query=query or "",
        )
        response = self._llm.chat_completion(system_prompt, user_message)
        return (response or "").strip()
