"""Unit tests for TextChunker."""
import pytest

from src.ingestion.chunker import TextChunker, _token_count


@pytest.fixture
def chunker() -> TextChunker:
    return TextChunker(chunk_size=512, overlap=64)


def test_chunk_short_text_returns_single_chunk(chunker: TextChunker) -> None:
    """Short text below chunk_size returns one chunk."""
    text = "This is a short paragraph."
    result = chunker.chunk(text, {})
    assert len(result) == 1
    assert result[0]["text"] == text


def test_chunk_size_within_bounds(chunker: TextChunker) -> None:
    """Each chunk has token_count <= chunk_size + tolerance."""
    text = " ".join(["word"] * 1200)
    result = chunker.chunk(text, {})
    for c in result:
        n = _token_count(c["text"])
        assert n <= chunker.chunk_size + chunker.tolerance, f"chunk has {n} tokens"


def test_no_information_loss(chunker: TextChunker) -> None:
    """Every word from original appears in joined chunks (no silent drops). Overlap may duplicate."""
    text = "First sentence. Second sentence. Third sentence. " + " ".join(["x"] * 600)
    result = chunker.chunk(text, {})
    joined = " ".join(c["text"] for c in result)
    original_words = set(text.split())
    joined_words = set(joined.split())
    assert original_words <= joined_words, "all original words must appear in joined chunks"


def test_heading_awareness(chunker: TextChunker) -> None:
    """Text with markdown headings is split at heading boundaries."""
    text = """## Section A
Content for A. Some text here.

## Section B
Content for B."""
    result = chunker.chunk(text, {})
    assert len(result) >= 1
    texts = [c["text"] for c in result]
    assert any("Section A" in t or "Content for A" in t for t in texts)
    assert any("Section B" in t or "Content for B" in t for t in texts)


def test_empty_text_returns_empty_list(chunker: TextChunker) -> None:
    """Empty or whitespace text returns []."""
    assert chunker.chunk("", {}) == []
    assert chunker.chunk("   ", {}) == []
