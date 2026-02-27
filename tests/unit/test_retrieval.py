"""Unit tests for RetrievalPipeline. Mock Qdrant and BM25."""

from unittest.mock import MagicMock

import pytest

from src.services.retrieval import RetrievalPipeline


@pytest.fixture
def mock_embedding():
    m = MagicMock()
    m.embed_query.return_value = [0.1] * 384
    return m


@pytest.fixture
def mock_qdrant():
    m = MagicMock()
    # RetrievalPipeline uses query_points(), not search(); return value must have .points
    m.query_points.return_value = MagicMock(
        points=[
            {
                "id": "doc1#c0",
                "payload": {
                    "chunk_id": "doc1#c0",
                    "doc_id": "doc1",
                    "source_path": "handbook.md",
                    "page": 1,
                    "heading": "Leave",
                    "text": "Employees get 15 days leave.",
                    "injection_risk": False,
                },
                "score": 0.9,
            }
        ]
    )
    return m


@pytest.fixture
def mock_bm25():
    m = MagicMock()
    m.search.return_value = [("doc1#c0", 2.5)]
    return m


@pytest.fixture
def pipeline(mock_embedding, mock_qdrant, mock_bm25):
    return RetrievalPipeline(
        embedding_provider=mock_embedding,
        qdrant_client=mock_qdrant,
        bm25_index=mock_bm25,
    )


def test_retrieve_returns_chunks(pipeline) -> None:
    """retrieve returns list of RetrievedChunk."""
    results = pipeline.retrieve("leave policy", top_k=5)
    assert isinstance(results, list)
    assert len(results) >= 1
    c = results[0]
    assert "chunk_id" in c and "text" in c and "score" in c


def test_embed_query_called(pipeline, mock_embedding) -> None:
    """embed_query is called for the query."""
    pipeline.retrieve("test query", top_k=5)
    mock_embedding.embed_query.assert_called_with("test query")


def test_empty_on_exception(pipeline, mock_qdrant) -> None:
    """On exception, retrieve returns [] (never raises)."""
    mock_qdrant.query_points.side_effect = RuntimeError("mock")
    results = pipeline.retrieve("query", top_k=5)
    assert results == []
