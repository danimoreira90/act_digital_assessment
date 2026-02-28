"""Service container — dependency injection. Instantiates all services once at startup."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.config import Settings
from src.services.answer_generator import AnswerGenerator
from src.services.compliance_classifier import ComplianceClassifier
from src.services.context_assembler import ContextAssembler
from src.services.embedding_provider import EmbeddingProvider
from src.services.grounding_checker import GroundingChecker
from src.services.llm_client import LLMClient
from src.services.normalizer import Normalizer
from src.services.prompt_registry import PromptRegistry
from src.services.refusal_generator import RefusalGenerator
from src.services.router_service import RouterService
from src.services.telemetry_client import TelemetryClient


class _StubRetrieval:
    """Stub when Qdrant/Embedding unavailable. Returns empty list."""

    def retrieve(self, query: str, top_k: int = 5, **kwargs: object) -> list[dict[str, Any]]:
        return []


class ServiceContainer:
    """Holds all initialized services. Created once at startup. Optional overrides for testing."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        llm_client_override: Any = None,
        embedding_provider_override: Any = None,
        qdrant_client_override: Any = None,
        retrieval_override: Any = None,
    ) -> None:
        self._settings = settings or Settings()
        s = self._settings

        # --- Telemetry (no Settings in current TelemetryClient) ---
        self.telemetry = TelemetryClient.get()

        # --- Prompt registry ---
        prompts_dir = str(Path(__file__).resolve().parent / "prompts")
        self.prompt_registry = PromptRegistry(prompts_dir=prompts_dir, version=s.PROMPT_VERSION)

        # --- LLM ---
        if llm_client_override is not None:
            self.llm_client = llm_client_override
        else:
            self.llm_client = LLMClient(settings=s)

        # --- Normalizer ---
        self.normalizer = Normalizer()

        # --- Refusal ---
        self.refusal_generator = RefusalGenerator(prompt_registry=self.prompt_registry)

        # --- Compliance (rule-based; data_dir from settings or default) ---
        self.compliance_classifier = ComplianceClassifier(data_dir="data")

        # --- Router ---
        self.router_service = RouterService()

        # --- Embedding (allow startup without for testing) ---
        if embedding_provider_override is not None:
            self._embedding_provider = embedding_provider_override
        else:
            try:
                self._embedding_provider = EmbeddingProvider(settings=s)
            except Exception:
                self._embedding_provider = None

        # --- Qdrant (allow startup without for testing) ---
        if qdrant_client_override is not None:
            self._qdrant_client = qdrant_client_override
        else:
            try:
                from qdrant_client import QdrantClient

                self._qdrant_client = QdrantClient(host=s.QDRANT_HOST, port=s.QDRANT_PORT)
            except Exception:
                self._qdrant_client = None

        # --- Retrieval: real pipeline or stub ---
        if retrieval_override is not None:
            self.retrieval = retrieval_override
        elif self._embedding_provider is not None and self._qdrant_client is not None:
            try:
                from src.services.bm25_index import BM25Index

                bm25 = BM25Index(index_path="data/bm25_index.pkl")
                from src.services.retrieval import RetrievalPipeline

                self.retrieval = RetrievalPipeline(
                    embedding_provider=self._embedding_provider,
                    qdrant_client=self._qdrant_client,
                    bm25_index=bm25,
                    collection_name=s.QDRANT_COLLECTION,
                )
            except Exception:
                self.retrieval = _StubRetrieval()
        else:
            self.retrieval = _StubRetrieval()

        # --- Context assembler (node passes max_tokens) ---
        self.context_assembler = ContextAssembler()

        # --- Answer generation ---
        self.answer_generator = AnswerGenerator(
            prompt_registry=self.prompt_registry,
            llm_client=self.llm_client,
        )

        # --- Grounding checker ---
        self.grounding_checker = GroundingChecker(
            llm_client=self.llm_client,
            prompt_registry=self.prompt_registry,
            settings=s,
        )

    @property
    def settings(self) -> Settings:
        return self._settings
