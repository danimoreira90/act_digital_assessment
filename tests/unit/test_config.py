"""Unit tests for application configuration."""

import pytest

from src.config import Settings


def test_defaults_are_set() -> None:
    """Instantiate Settings with no env vars and check defaults."""
    settings = Settings()
    assert settings.QDRANT_PORT == 6333
    assert settings.CHUNK_SIZE == 512
    assert settings.QDRANT_HOST == "localhost"
    assert settings.RETRIEVAL_LOW_CONFIDENCE_THRESHOLD == 0.35


def test_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set CHUNK_SIZE via env and verify it takes effect."""
    monkeypatch.setenv("CHUNK_SIZE", "256")
    settings = Settings()
    assert settings.CHUNK_SIZE == 256
