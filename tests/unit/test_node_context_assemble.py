"""Unit tests for ContextAssembleNode."""

from src.graph.constants import NODE_CONTEXT_ASSEMBLE
from src.nodes.context_assemble import context_assemble
from src.services.telemetry_client import TelemetryClient
from tests.conftest import make_chunk, make_rag_state, make_state


def test_context_assemble_builds_blob_and_citations() -> None:
    """Node reads rag.retrieved_chunks and writes context_blob and citations."""
    chunks = [
        make_chunk(
            chunk_id="doc1#c0",
            text="15 days leave.",
            source_path="handbook.md",
            heading="Leave",
        ),
    ]
    state = make_state(rag=make_rag_state(retrieved_chunks=chunks))
    out = context_assemble(state, TelemetryClient.get(), max_tokens=3000)
    assert "rag" in out
    assert "15 days" in out["rag"]["context_blob"]
    assert len(out["rag"]["citations"]) == 1
    assert out["current_node"] == NODE_CONTEXT_ASSEMBLE


def test_context_assemble_empty_chunks() -> None:
    """Empty retrieved_chunks yields empty blob and citations."""
    state = make_state(rag=make_rag_state(retrieved_chunks=[]))
    out = context_assemble(state, TelemetryClient.get())
    assert out["rag"]["context_blob"] == "" or "<retrieved_context>" in out["rag"]["context_blob"]
    assert out["rag"]["citations"] == []
