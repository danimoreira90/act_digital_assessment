"""Contract tests: verify service classes implement their expected interfaces."""

from src.services.compliance_classifier import ComplianceClassifier
from src.services.context_assembler import ContextAssembler
from src.services.embedding_provider import EmbeddingProvider
from src.services.normalizer import Normalizer
from src.services.prompt_registry import PromptRegistry
from src.services.refusal_generator import RefusalGenerator
from src.services.router_service import RouterService
from src.services.telemetry_client import TelemetryClient


def test_normalizer_has_normalize():
    assert callable(getattr(Normalizer, "normalize", None))


def test_compliance_classifier_has_classify():
    assert callable(getattr(ComplianceClassifier, "classify", None))


def test_refusal_generator_has_generate_refusal():
    assert callable(getattr(RefusalGenerator, "generate_refusal", None))


def test_router_has_route():
    assert callable(getattr(RouterService, "route", None))


def test_prompt_registry_has_get_and_render():
    assert callable(getattr(PromptRegistry, "get", None))
    assert callable(getattr(PromptRegistry, "render", None))


def test_telemetry_has_start_and_end_span():
    assert callable(getattr(TelemetryClient, "start_span", None))
    assert callable(getattr(TelemetryClient, "end_span", None))


def test_embedding_provider_has_embed():
    assert callable(getattr(EmbeddingProvider, "embed_texts", None))
    assert callable(getattr(EmbeddingProvider, "embed_query", None))


def test_context_assembler_has_assemble():
    assert callable(getattr(ContextAssembler, "assemble", None))
