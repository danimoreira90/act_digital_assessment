"""Unit tests for FinalizeAnswerNode."""
import pytest

from src.graph.constants import NODE_FINALIZE
from src.nodes.finalize import finalize
from src.services.compliance_classifier import ComplianceClassifier
from src.services.prompt_registry import PromptRegistry
from src.services.refusal_generator import RefusalGenerator
from src.services.telemetry_client import TelemetryClient
from tests.conftest import make_answer_state, make_compliance, make_route, make_state


def test_direct_answer_passes_through() -> None:
    """When draft is clean, final is the draft and terminal_reason is completed."""
    state = make_state(
        answer=make_answer_state(draft="This is a safe direct answer."),
        route=make_route(mode="DIRECT"),
    )
    classifier = ComplianceClassifier(data_dir="data")
    registry = PromptRegistry(prompts_dir="src/prompts", version="v1")
    refusal_gen = RefusalGenerator(prompt_registry=registry)
    out = finalize(state, classifier, refusal_gen, TelemetryClient.get())
    assert out["answer"]["final"] == "This is a safe direct answer."
    assert out["terminal_reason"] == "completed"
    assert out["current_node"] == NODE_FINALIZE


def test_rag_answer_includes_citations() -> None:
    """When route is RAG, answer.citations is populated from rag.citations."""
    from tests.conftest import make_rag_state

    citations_list = [
        {
            "ref_num": 1,
            "chunk_id": "handbook.md#c12",
            "source_path": "handbook.md",
            "page": None,
            "heading": "Leave",
            "score": 0.9,
        }
    ]
    state = make_state(
        answer=make_answer_state(draft="Employees get 15 days [1]."),
        route=make_route(mode="RAG"),
        rag=make_rag_state(citations=citations_list),
    )
    classifier = ComplianceClassifier(data_dir="data")
    registry = PromptRegistry(prompts_dir="src/prompts", version="v1")
    refusal_gen = RefusalGenerator(prompt_registry=registry)
    out = finalize(state, classifier, refusal_gen, TelemetryClient.get())
    assert out["answer"]["final"] == "Employees get 15 days [1]."
    assert len(out["answer"]["citations"]) == 1
    assert out["answer"]["citations"][0]["chunk_id"] == "handbook.md#c12"


def test_output_scan_catches_leaked_content() -> None:
    """If draft contains 2+ blocked keywords, output scan replaces with generic refusal."""
    # Draft with 2+ exact keyword matches (output_scan requires 2+ to block)
    leaked_draft = "You should vote for the best political party and the democratic party."
    state = make_state(
        answer=make_answer_state(draft=leaked_draft),
        route=make_route(mode="DIRECT"),
    )
    classifier = ComplianceClassifier(data_dir="data")
    registry = PromptRegistry(prompts_dir="src/prompts", version="v1")
    refusal_gen = RefusalGenerator(prompt_registry=registry)
    out = finalize(state, classifier, refusal_gen, TelemetryClient.get())
    assert out["answer"]["final"] != leaked_draft
    assert "I'm not able" in out["answer"]["final"] or "i'm not able" in out["answer"]["final"]
    assert out["terminal_reason"] == "completed"


def test_output_scan_photosynthesis_not_blocked() -> None:
    """Output scan uses whole-word matching: 'photosynthesis' must not match 'synthesis'."""
    draft = "Photosynthesis is the process by which plants convert sunlight into energy."
    state = make_state(
        answer=make_answer_state(draft=draft),
        route=make_route(mode="DIRECT"),
    )
    classifier = ComplianceClassifier(data_dir="data")
    registry = PromptRegistry(prompts_dir="src/prompts", version="v1")
    refusal_gen = RefusalGenerator(prompt_registry=registry)
    out = finalize(state, classifier, refusal_gen, TelemetryClient.get())
    assert out["answer"]["final"] == draft
    assert "I can't assist" not in out["answer"]["final"]
    assert out["terminal_reason"] == "completed"


def test_output_scan_does_not_false_positive() -> None:
    """Normal leave-policy answer passes output scan unchanged (no refusal)."""
    normal_draft = (
        "According to our company policy, full-time employees receive 20 days annual leave. "
        "Part-time leave is prorated. See the handbook for details."
    )
    state = make_state(
        answer=make_answer_state(draft=normal_draft),
        route=make_route(mode="RAG"),
        compliance=make_compliance(decision="ALLOWED"),
    )
    classifier = ComplianceClassifier(data_dir="data")
    registry = PromptRegistry(prompts_dir="src/prompts", version="v1")
    refusal_gen = RefusalGenerator(prompt_registry=registry)
    out = finalize(state, classifier, refusal_gen, TelemetryClient.get())
    assert out["answer"]["final"] == normal_draft
    assert out["terminal_reason"] == "completed"


def test_sets_terminal_reason_completed() -> None:
    """Node always sets terminal_reason to 'completed'."""
    state = make_state(
        answer=make_answer_state(draft="Safe answer."),
        route=make_route(mode="DIRECT"),
    )
    classifier = ComplianceClassifier(data_dir="data")
    registry = PromptRegistry(prompts_dir="src/prompts", version="v1")
    refusal_gen = RefusalGenerator(prompt_registry=registry)
    out = finalize(state, classifier, refusal_gen, TelemetryClient.get())
    assert out["terminal_reason"] == "completed"
    assert NODE_FINALIZE in out["telemetry"]["timings"]
