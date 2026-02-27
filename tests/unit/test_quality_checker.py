"""Unit tests for QualityChecker."""

import pytest

from src.ingestion.quality_checker import QualityChecker


@pytest.fixture
def checker() -> QualityChecker:
    return QualityChecker()


def test_good_text_returns_good(checker: QualityChecker) -> None:
    """Normal English text returns good."""
    text = "This is a valid document with enough content and proper words for quality check."
    assert checker.check(text, {"format": "txt", "page_count": 1}) == "good"


def test_short_text_returns_poor(checker: QualityChecker) -> None:
    """Text under 50 chars returns poor."""
    assert checker.check("Hi", {"format": "txt"}) == "poor"


def test_pdf_low_chars_per_page_returns_poor(checker: QualityChecker) -> None:
    """PDF with very low chars per page returns poor (scanned)."""
    text = "a" * 50
    assert checker.check(text, {"format": "pdf", "page_count": 10}) == "poor"


def test_mojibake_returns_poor(checker: QualityChecker) -> None:
    """Mojibake pattern returns poor."""
    text = "Hello world " + "Ã©" + " more text enough to pass length"
    assert checker.check(text, {"format": "txt"}) == "poor"


def test_gibberish_returns_marginal(checker: QualityChecker) -> None:
    """Mostly non-word tokens (single letters/numbers) returns marginal."""
    text = "x y z 1 2 a b c d e " * 5
    assert checker.check(text, {"format": "txt"}) == "marginal"
