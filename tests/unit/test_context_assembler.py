"""Unit tests for ContextAssembler."""
import pytest

from src.services.context_assembler import ContextAssembler, assemble
from tests.conftest import make_chunk


def test_assemble_empty_returns_empty() -> None:
    """Empty chunks returns ('', [])."""
    blob, citations = assemble([], max_tokens=3000)
    assert blob == ""
    assert citations == []


def test_assemble_builds_numbered_refs() -> None:
    """Blob contains [1], [2] and Source/Page/Section."""
    chunks = [
        {
            "chunk_id": "doc1#c0",
            "source_path": "handbook.md",
            "page": 1,
            "heading": "Leave",
            "text": "15 days annual leave.",
            "score": 0.9,
        },
        {
            "chunk_id": "doc1#c1",
            "source_path": "handbook.md",
            "page": 2,
            "heading": "Benefits",
            "text": "Health insurance provided.",
            "score": 0.8,
        },
    ]
    blob, citations = assemble(chunks, max_tokens=3000)
    assert "[1]" in blob and "[2]" in blob
    assert "Source:" in blob and "handbook.md" in blob
    assert "15 days" in blob and "Health insurance" in blob
    assert len(citations) == 2
    assert citations[0]["ref_num"] == 1 and citations[1]["ref_num"] == 2


def test_assemble_respects_max_tokens() -> None:
    """Stops adding chunks when max_tokens would be exceeded."""
    long_text = "word " * 500
    chunks = [
        {"chunk_id": "a#c0", "source_path": "a", "page": None, "heading": "", "text": long_text, "score": 1.0},
        {"chunk_id": "a#c1", "source_path": "a", "page": None, "heading": "", "text": long_text, "score": 0.9},
    ]
    blob, citations = assemble(chunks, max_tokens=200)
    assert _approx_tokens(blob) <= 250
    assert len(citations) <= 2


def _approx_tokens(text: str) -> int:
    return len(text) // 4


def test_context_assembler_class() -> None:
    """ContextAssembler.assemble delegates to assemble()."""
    a = ContextAssembler()
    blob, cites = a.assemble([{"chunk_id": "x", "source_path": "p", "page": None, "heading": "H", "text": "Hi", "score": 0.5}])
    assert "Hi" in blob
    assert len(cites) == 1
