"""Unit tests for RefusalGenerator."""

import pytest

from src.services.prompt_registry import PromptRegistry
from src.services.refusal_generator import RefusalGenerator


@pytest.fixture
def prompt_registry() -> PromptRegistry:
    return PromptRegistry(prompts_dir="src/prompts", version="v1")


@pytest.fixture
def refusal_generator(prompt_registry: PromptRegistry) -> RefusalGenerator:
    return RefusalGenerator(prompt_registry=prompt_registry)


def test_politics_refusal(refusal_generator: RefusalGenerator) -> None:
    """Politics category returns text containing 'political'."""
    result = refusal_generator.generate_refusal(["politics"])
    assert "political" in result.lower()


def test_religion_refusal(refusal_generator: RefusalGenerator) -> None:
    """Religion category returns text containing 'religious'."""
    result = refusal_generator.generate_refusal(["religion"])
    assert "religious" in result.lower()


def test_violence_refusal(refusal_generator: RefusalGenerator) -> None:
    """Violence category returns text containing 'violence'."""
    result = refusal_generator.generate_refusal(["violence"])
    assert "violence" in result.lower()


def test_drugs_refusal(refusal_generator: RefusalGenerator) -> None:
    """Drugs category returns text containing 'drug' or 'substance'."""
    result = refusal_generator.generate_refusal(["drugs"])
    assert "drug" in result.lower() or "substance" in result.lower()


def test_layoffs_refusal(refusal_generator: RefusalGenerator) -> None:
    """Layoffs category returns text containing 'termination' or 'layoff'."""
    result = refusal_generator.generate_refusal(["layoffs"])
    assert "termination" in result.lower() or "layoff" in result.lower()


def test_unknown_category_uses_generic(refusal_generator: RefusalGenerator) -> None:
    """Unknown category (e.g. 'aliens') uses generic template."""
    result = refusal_generator.generate_refusal(["aliens"])
    # Generic template talks about "topic" / "scope" / "assist"
    assert "scope" in result.lower() or "topic" in result.lower() or "assist" in result.lower()
    # Should not be the politics-specific message
    assert "political" not in result.lower()


def test_multiple_categories_uses_first(refusal_generator: RefusalGenerator) -> None:
    """Multiple categories: first one is used (politics over religion)."""
    result = refusal_generator.generate_refusal(["politics", "religion"])
    assert "political" in result.lower()
    assert "religious" not in result.lower()
