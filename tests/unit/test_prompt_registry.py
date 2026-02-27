"""Unit tests for PromptRegistry."""

from pathlib import Path

import pytest
import yaml

from src.services.prompt_registry import PromptRegistry


@pytest.fixture
def prompts_dir() -> str:
    """Prompts directory path (project root relative)."""
    return "src/prompts"


@pytest.fixture
def registry(prompts_dir: str) -> PromptRegistry:
    return PromptRegistry(prompts_dir=prompts_dir, version="v1")


def test_get_existing_prompt(registry: PromptRegistry) -> None:
    """get('compliance_classifier') returns non-empty string."""
    text = registry.get("compliance_classifier")
    assert isinstance(text, str)
    assert len(text) > 0
    assert "content policy" in text or "BLOCKED" in text


def test_get_missing_raises(registry: PromptRegistry) -> None:
    """get('nonexistent') raises KeyError."""
    with pytest.raises(KeyError, match="nonexistent"):
        registry.get("nonexistent")


def test_render_substitutes(registry: PromptRegistry) -> None:
    """render() substitutes $variable placeholders (string.Template)."""
    result = registry.render("blocked_generic", category="custom_topic")
    assert "custom_topic" in result
    assert "$category" not in result


def test_all_registry_entries_have_files(prompts_dir: str) -> None:
    """Every entry in registry.yaml has a file that exists."""
    base = Path(prompts_dir)
    registry_path = base / "registry.yaml"
    with open(registry_path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    prompts = data.get("prompts") or {}
    for name, rel_path in prompts.items():
        path = base / rel_path
        assert path.exists(), f"Registry entry {name!r} points to missing file: {path}"
        assert path.is_file(), f"Registry entry {name!r} is not a file: {path}"


def test_version(registry: PromptRegistry, prompts_dir: str) -> None:
    """version property matches registry.yaml."""
    base = Path(prompts_dir)
    with open(base / "registry.yaml", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    expected = data.get("version", "")
    assert registry.version == expected
