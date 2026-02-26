"""Unit tests for RefusalNode."""
import pytest

from src.graph.constants import NODE_REFUSAL
from src.nodes.refusal import refusal_node
from src.services.prompt_registry import PromptRegistry
from src.services.refusal_generator import RefusalGenerator
from src.services.telemetry_client import TelemetryClient
from tests.conftest import make_compliance, make_state


def test_generates_politics_refusal() -> None:
    """Refusal node uses compliance.categories and sets answer.final with politics refusal text."""
    state = make_state(
        compliance=make_compliance(decision="BLOCKED", categories=["politics"]),
        user_query_normalized="Which party is best?",
    )
    registry = PromptRegistry(prompts_dir="src/prompts", version="v1")
    refusal_gen = RefusalGenerator(prompt_registry=registry)
    telemetry = TelemetryClient.get()
    out = refusal_node(state, refusal_gen, telemetry)
    assert "answer" in out
    assert "final" in out["answer"]
    assert "political" in out["answer"]["final"].lower()
    assert out["terminal_reason"] == "blocked"
    assert out["current_node"] == NODE_REFUSAL


def test_sets_terminal_reason_blocked() -> None:
    """Node sets terminal_reason to 'blocked' and records timing."""
    state = make_state(
        compliance=make_compliance(decision="BLOCKED", categories=["religion"]),
    )
    registry = PromptRegistry(prompts_dir="src/prompts", version="v1")
    refusal_gen = RefusalGenerator(prompt_registry=registry)
    telemetry = TelemetryClient.get()
    out = refusal_node(state, refusal_gen, telemetry)
    assert out["terminal_reason"] == "blocked"
    assert "religious" in out["answer"]["final"].lower()
    assert NODE_REFUSAL in out["telemetry"]["timings"]
