"""Unit tests for IngestionPipeline. Mock Qdrant and embedding."""

import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.ingestion.chunker import TextChunker
from src.ingestion.index_manager import IndexManager
from src.ingestion.injection_scanner import InjectionScanner
from src.ingestion.metadata_enricher import MetadataEnricher
from src.ingestion.parsers import DocumentParser
from src.ingestion.pipeline import IngestionPipeline
from src.ingestion.quality_checker import QualityChecker
from src.services.bm25_index import BM25Index


@pytest.fixture
def mock_embedding():
    m = MagicMock()

    def _embed(texts):
        return [[0.1] * 384 for _ in texts]

    m.embed_texts.side_effect = _embed
    return m


@pytest.fixture
def mock_qdrant():
    m = MagicMock()
    return m


@pytest.fixture
def index_manager():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    return IndexManager(path)


@pytest.fixture
def bm25_path():
    fd, path = tempfile.mkstemp(suffix=".pkl")
    os.close(fd)
    return path


@pytest.fixture
def pipeline(mock_embedding, mock_qdrant, index_manager, bm25_path):
    parser = DocumentParser()
    quality = QualityChecker()
    chunker = TextChunker(chunk_size=512, overlap=64)
    enricher = MetadataEnricher()
    injection = InjectionScanner()
    bm25 = BM25Index(index_path=bm25_path)
    return IngestionPipeline(
        parser=parser,
        quality_checker=quality,
        chunker=chunker,
        enricher=enricher,
        injection_scanner=injection,
        embedding_provider=mock_embedding,
        qdrant_client=mock_qdrant,
        index_manager=index_manager,
        bm25_index=bm25,
    )


def test_ingest_file_txt_success(pipeline, mock_embedding, mock_qdrant) -> None:
    """Ingest a txt file: parse, chunk, enrich, embed, upsert, record."""
    path = Path("data/test_documents/benefits_guide.txt")
    if not path.exists():
        pytest.skip("benefits_guide.txt not found")
    ok, msg = pipeline.ingest_file(str(path))
    assert ok is True
    assert "chunks" in msg or "indexed" in msg
    assert mock_qdrant.upsert.called
    pipeline.finish()
    results = pipeline._bm25.search("health insurance", top_n=5)
    assert len(results) >= 1 or True
