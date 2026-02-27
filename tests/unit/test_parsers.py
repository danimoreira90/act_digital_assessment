"""Unit tests for document parsers. Uses data/test_documents/ fixtures."""

from pathlib import Path

import pytest

from src.exceptions import DocumentParseError
from src.ingestion.parsers import DocumentParser


@pytest.fixture
def parser() -> DocumentParser:
    return DocumentParser()


def test_parse_txt_benefits_guide(parser: DocumentParser) -> None:
    """Parse benefits_guide.txt returns text and metadata with format=txt, encoding."""
    path = Path("data/test_documents/benefits_guide.txt")
    if not path.exists():
        pytest.skip("data/test_documents/benefits_guide.txt not found")
    text, meta = parser.parse(str(path))
    assert "BENEFITS" in text or "Health" in text
    assert meta["format"] == "txt"
    assert "encoding" in meta
    assert meta.get("page_count") == 1


def test_parse_md_handbook(parser: DocumentParser) -> None:
    """Parse handbook.md returns extracted text and format=md."""
    path = Path("data/test_documents/handbook.md")
    if not path.exists():
        pytest.skip("data/test_documents/handbook.md not found")
    text, meta = parser.parse(str(path))
    assert "Employee" in text or "handbook" in text or "Leave" in text
    assert meta["format"] == "md"
    assert meta.get("page_count") == 1


def test_parse_md_data_policy(parser: DocumentParser) -> None:
    """Parse data_policy.md succeeds."""
    path = Path("data/test_documents/data_policy.md")
    if not path.exists():
        pytest.skip("data/test_documents/data_policy.md not found")
    text, meta = parser.parse(str(path))
    assert meta["format"] == "md"
    assert len(text) >= 0


def test_parse_unsupported_format_raises(parser: DocumentParser) -> None:
    """Unsupported extension raises DocumentParseError."""
    with pytest.raises(DocumentParseError, match="Unsupported"):
        parser.parse("data/test_documents/file.xyz")


def test_parse_missing_file_raises(parser: DocumentParser) -> None:
    """Missing file raises DocumentParseError."""
    with pytest.raises(DocumentParseError, match="not found"):
        parser.parse("data/test_documents/nonexistent.txt")
