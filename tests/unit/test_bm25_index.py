"""Unit tests for BM25Index."""
import tempfile
from pathlib import Path

import pytest

from src.services.bm25_index import BM25Index


@pytest.fixture
def index_path() -> str:
    fd, path = tempfile.mkstemp(suffix=".pkl")
    import os

    os.close(fd)
    return path


@pytest.fixture
def index(index_path: str) -> BM25Index:
    return BM25Index(index_path=index_path)


def test_rebuild_and_search(index: BM25Index) -> None:
    """rebuild then search returns (chunk_id, score)."""
    chunks = [
        {"text": "employee benefits health insurance", "metadata": {"chunk_id": "doc1#c0"}},
        {"text": "leave policy vacation days", "metadata": {"chunk_id": "doc1#c1"}},
    ]
    index.rebuild(chunks)
    results = index.search("employee benefits", top_n=5)
    assert len(results) == 2
    assert results[0][0] in ("doc1#c0", "doc1#c1")
    assert results[0][1] >= 0


def test_search_empty_index_returns_empty(index: BM25Index) -> None:
    """Search on never-rebuilt index returns []."""
    results = index.search("anything", top_n=5)
    assert results == []


def test_rebuild_empty_clears(index: BM25Index) -> None:
    """rebuild([]) clears index; search returns []."""
    index.rebuild([{"text": "x", "metadata": {"chunk_id": "c0"}}])
    index.rebuild([])
    assert index.search("x") == []
