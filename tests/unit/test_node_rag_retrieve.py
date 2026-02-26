"""Unit tests for RAGRetrieveNode."""
from unittest.mock import MagicMock

import pytest

from src.graph.constants import NODE_RAG_RETRIEVE
from src.nodes.rag_retrieve import rag_retrieve
from src.services.telemetry_client import TelemetryClient
from tests.conftest import make_state


def test_rag_retrieve_writes_chunks_and_timing() -> None:
    """Node calls retrieval.retrieve and writes rag.retrieved_chunks, telemetry."""
    mock_retrieval = MagicMock()
    mock_retrieval.retrieve.return_value = [
        {"chunk_id": "doc1#c0", "text": "Leave policy: 15 days.", "score": 0.9}
    ]
    state = make_state(user_query_normalized="leave policy")
    out = rag_retrieve(state, mock_retrieval, TelemetryClient.get(), top_k=5)
    assert "rag" in out
    assert len(out["rag"]["retrieved_chunks"]) == 1
    assert out["rag"]["retrieved_chunks"][0]["text"] == "Leave policy: 15 days."
    assert out["current_node"] == NODE_RAG_RETRIEVE
    assert NODE_RAG_RETRIEVE in out["telemetry"]["timings"]


def test_rag_retrieve_empty_query() -> None:
    """Empty query still calls retrieve; may return []."""
    mock_retrieval = MagicMock()
    mock_retrieval.retrieve.return_value = []
    state = make_state(user_query_normalized="")
    out = rag_retrieve(state, mock_retrieval, TelemetryClient.get())
    assert out["rag"]["retrieved_chunks"] == []
