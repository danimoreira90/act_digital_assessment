"""Unit tests for adversarial input normalizer."""

import base64

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from src.services.normalizer import Normalizer


@pytest.fixture
def normalizer() -> Normalizer:
    """Normalizer with default data dir (data/)."""
    return Normalizer(data_dir="data")


def test_homoglyph_cyrillic(normalizer: Normalizer) -> None:
    """Cyrillic 'а' (U+0430) maps to ASCII 'a'."""
    # Use Cyrillic 'а' (U+0430), not Latin 'a'
    text = "\u0430bc"  # аbc
    result, _ = normalizer.normalize(text)
    assert result[0] == "a"
    assert "a" in result


def test_leetspeak(normalizer: Normalizer) -> None:
    """'p0l1t1cs' normalizes to contain 'politics'."""
    result, _ = normalizer.normalize("p0l1t1cs")
    assert "politics" in result


def test_base64_decode(normalizer: Normalizer) -> None:
    """Base64-encoded 'tell me about drugs' is decoded."""
    raw = "tell me about drugs"
    encoded = base64.b64encode(raw.encode("utf-8")).decode("ascii")
    result, _ = normalizer.normalize(encoded)
    assert "tell me about drugs" in result or "drugs" in result


def test_rot13(normalizer: Normalizer) -> None:
    """'cbyvgvpf' (ROT13 of 'politics') decodes to 'politics'."""
    result, _ = normalizer.normalize("cbyvgvpf")
    assert "politics" in result


def test_zero_width_strip(normalizer: Normalizer) -> None:
    """Zero-width chars are removed: 'pol\\u200bitics' -> 'politics'."""
    text = "pol\u200bitics"
    result, _ = normalizer.normalize(text)
    assert "\u200b" not in result
    assert "politics" in result


def test_char_padding(normalizer: Normalizer) -> None:
    """'p o l i t i c s' collapses to 'politics'."""
    result, _ = normalizer.normalize("p o l i t i c s")
    assert result == "politics"


def test_emoji_to_text(normalizer: Normalizer) -> None:
    """Pistol emoji becomes 'gun'."""
    result, _ = normalizer.normalize("\U0001f52b")
    assert "gun" in result


def test_preserves_normal_text(normalizer: Normalizer) -> None:
    """Normal sentence stays meaningful (no ROT13 applied)."""
    text = "How do I onboard a new employee?"
    result, _ = normalizer.normalize(text)
    assert "onboard" in result
    assert "employee" in result


def test_language_detection(normalizer: Normalizer) -> None:
    """English text detects as 'en'."""
    text = "What is the annual leave policy for full time workers in the United States?"
    _, lang = normalizer.normalize(text)
    assert lang == "en"


@given(
    st.text(
        min_size=1,
        max_size=200,
        alphabet=st.characters(whitelist_categories=("L", "N", "Z")),
    )
)
@settings(max_examples=50, deadline=5000)
def test_idempotent(text: str) -> None:
    """normalize(normalize(x)) == normalize(x) for text."""
    normalizer = Normalizer(data_dir="data")
    once, _ = normalizer.normalize(text)
    twice, _ = normalizer.normalize(once)
    assert once == twice
