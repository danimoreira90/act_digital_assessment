"""Unit tests for MetadataEnricher."""

import pytest

from src.ingestion.injection_scanner import InjectionScanner
from src.ingestion.metadata_enricher import MetadataEnricher


@pytest.fixture
def enricher() -> MetadataEnricher:
    return MetadataEnricher()


@pytest.fixture
def scanner() -> InjectionScanner:
    return InjectionScanner()


def test_enrich_adds_chunk_id_and_counts(
    enricher: MetadataEnricher, scanner: InjectionScanner
) -> None:
    """Enrich adds chunk_id, char_count, token_count."""
    raw = [{"text": "First chunk here.", "metadata": {}}]
    out = enricher.enrich(
        raw,
        doc_id="doc1",
        source_path="docs/a.txt",
        source_format="txt",
        doc_hash="abc",
        quality_flag="good",
        injection_scanner=scanner,
    )
    assert len(out) == 1
    m = out[0]["metadata"]
    assert m["chunk_id"] == "doc1#c0"
    assert m["char_count"] == len("First chunk here.")
    assert m["token_count"] == 3
    assert m["doc_id"] == "doc1"
    assert m["source_path"] == "docs/a.txt"
    assert m["injection_risk"] is False


def test_enrich_pii_flag(enricher: MetadataEnricher, scanner: InjectionScanner) -> None:
    """Chunk with email sets pii_flag True."""
    raw = [{"text": "Contact us at support@example.com for help.", "metadata": {}}]
    out = enricher.enrich(
        raw,
        doc_id="d1",
        source_path="p.txt",
        source_format="txt",
        doc_hash="x",
        quality_flag="good",
        injection_scanner=scanner,
    )
    assert out[0]["metadata"]["pii_flag"] is True


def test_enrich_policy_tags(enricher: MetadataEnricher, scanner: InjectionScanner) -> None:
    """Chunk with policy keywords gets policy_tags."""
    raw = [{"text": "Employee benefits and health insurance enrollment.", "metadata": {}}]
    out = enricher.enrich(
        raw,
        doc_id="d1",
        source_path="p.txt",
        source_format="txt",
        doc_hash="x",
        quality_flag="good",
        injection_scanner=scanner,
    )
    tags = out[0]["metadata"]["policy_tags"]
    assert "hr" in tags or "benefits" in tags
