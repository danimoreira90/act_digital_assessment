"""Shared test fixtures for the entire test suite."""

import pytest

from src.graph.state import (
    AnswerState,
    CitationEntry,
    ComplianceResult,
    GraphState,
    RAGState,
    RetrievedChunk,
    RouteDecision,
    TelemetryState,
)


def make_compliance(
    decision: str = "ALLOWED",
    categories: list[str] | None = None,
    confidence: float = 1.0,
    rationale: str = "",
    matched_signals: list[str] | None = None,
) -> ComplianceResult:
    """Factory for ComplianceResult."""
    return ComplianceResult(
        decision=decision,
        categories=categories or [],
        confidence=confidence,
        rationale=rationale,
        matched_signals=matched_signals or [],
    )


def make_route(
    mode: str = "DIRECT",
    reason: str = "",
    specialist_name: str | None = None,
) -> RouteDecision:
    """Factory for RouteDecision."""
    return RouteDecision(
        mode=mode,
        reason=reason,
        specialist_name=specialist_name,
    )


def make_chunk(
    chunk_id: str = "doc1.md#c1",
    text: str = "Sample chunk text.",
    score: float = 0.85,
    source_path: str = "docs/doc1.md",
    **kwargs: object,
) -> RetrievedChunk:
    """Factory for RetrievedChunk."""
    return RetrievedChunk(
        chunk_id=chunk_id,
        doc_id="doc1",
        source_path=source_path,
        page=kwargs.get("page"),
        heading=kwargs.get("heading", "Section 1"),
        text=text,
        score=score,
        metadata=kwargs.get("metadata", {}),
    )


def make_rag_state(
    query: str = "",
    retrieved_chunks: list[RetrievedChunk] | None = None,
    context_blob: str = "",
    citations: list[CitationEntry] | None = None,
) -> RAGState:
    """Factory for RAGState."""
    chunks = retrieved_chunks or []
    return RAGState(
        query=query,
        filters={},
        retrieved_chunks=chunks,
        retrieval_scores=[c["score"] for c in chunks],
        context_blob=context_blob,
        citations=citations or [],
    )


def make_answer_state(
    draft: str = "",
    final: str = "",
    grounding_passed: bool = False,
    safety_notes: list[str] | None = None,
) -> AnswerState:
    """Factory for AnswerState."""
    return AnswerState(
        draft=draft,
        final=final,
        safety_notes=safety_notes or [],
        citations=[],
        grounding_passed=grounding_passed,
    )


def make_telemetry() -> TelemetryState:
    """Factory for empty TelemetryState."""
    return TelemetryState(
        timings={},
        token_usage_est={"prompt_tokens": 0, "completion_tokens": 0},
        cost_est=0.0,
        errors=[],
    )


def make_state(
    request_id: str = "test-req-001",
    user_query_raw: str = "test question",
    user_query_normalized: str = "",
    language_detected: str = "en",
    compliance: ComplianceResult | None = None,
    route: RouteDecision | None = None,
    rag: RAGState | None = None,
    answer: AnswerState | None = None,
    retry_count: int = 0,
    terminal_reason: str = "completed",
) -> GraphState:
    """Factory for complete GraphState with sensible defaults.

    Use this in ALL tests to create state fixtures.
    Override only the fields relevant to your test.
    """
    return GraphState(
        request_id=request_id,
        user_query_raw=user_query_raw,
        user_query_normalized=user_query_normalized or user_query_raw.lower(),
        language_detected=language_detected,
        compliance=compliance or make_compliance(),
        route=route or make_route(),
        rag=rag or make_rag_state(),
        agent_calls=[],
        answer=answer or make_answer_state(),
        telemetry=make_telemetry(),
        current_node="",
        retry_count=retry_count,
        terminal_reason=terminal_reason,
    )


# ---- Mock Services ----


class MockLLMClient:
    """Deterministic LLM client for testing.

    Set `response` before calling chat_completion.
    Records calls for assertion.
    """

    def __init__(self, response: str = "mock response"):
        self.response = response
        self.calls: list[dict] = []

    def chat_completion(self, system_prompt: str, user_message: str, **kwargs: object) -> str:
        self.calls.append(
            {
                "system_prompt": system_prompt,
                "user_message": user_message,
                **kwargs,
            }
        )
        return self.response

    def estimate_tokens(self, text: str) -> int:
        return len(text) // 4


class MockEmbeddingProvider:
    """Deterministic embedding provider for testing."""

    def __init__(self, dimension: int = 384):
        self._dimension = dimension

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [[0.1] * self._dimension for _ in texts]

    def embed_query(self, query: str) -> list[float]:
        return [0.1] * self._dimension

    @property
    def dimension(self) -> int:
        return self._dimension


class MockQdrantClient:
    """Mock Qdrant client for testing retrieval."""

    def __init__(self, results: list[dict] | None = None):
        self._results = results or []

    def search(
        self,
        collection_name: str,
        query_vector: list[float],
        limit: int,
        **kwargs: object,
    ) -> list:
        return self._results[:limit]


@pytest.fixture
def mock_llm():
    return MockLLMClient()


@pytest.fixture
def mock_embeddings():
    return MockEmbeddingProvider()


@pytest.fixture
def frozen_state():
    """A fully populated state for contract testing."""
    return make_state(
        user_query_raw="What is our annual leave policy?",
        user_query_normalized="what is our annual leave policy?",
        compliance=make_compliance(decision="ALLOWED"),
        route=make_route(mode="RAG", reason="policy question"),
        rag=make_rag_state(
            query="annual leave policy",
            retrieved_chunks=[
                make_chunk(
                    chunk_id="handbook.md#c12",
                    text="Employees are entitled to 15 days of annual leave.",
                    score=0.92,
                    source_path="docs/handbook.md",
                    heading="Leave Policy",
                )
            ],
            context_blob=(
                "[1] Source: docs/handbook.md\nEmployees are entitled to 15 days of annual leave."
            ),
            citations=[
                CitationEntry(
                    ref_num=1,
                    chunk_id="handbook.md#c12",
                    source_path="docs/handbook.md",
                    page=None,
                    heading="Leave Policy",
                    score=0.92,
                )
            ],
        ),
    )
