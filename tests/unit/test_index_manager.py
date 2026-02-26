"""Unit tests for IndexManager."""
import tempfile
from pathlib import Path

import pytest

from src.ingestion.index_manager import IndexManager


@pytest.fixture
def db_path() -> str:
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        return f.name


@pytest.fixture
def manager(db_path: str) -> IndexManager:
    return IndexManager(db_path)


def test_is_changed_new_document(manager: IndexManager) -> None:
    """New document (no row) returns True."""
    assert manager.is_changed("docs/new.txt", "hash1") is True


def test_is_changed_unchanged(manager: IndexManager) -> None:
    """Same hash returns False."""
    manager.record_ingestion("id1", "docs/a.txt", "hash1", 5, "indexed")
    assert manager.is_changed("docs/a.txt", "hash1") is False


def test_is_changed_different_hash(manager: IndexManager) -> None:
    """Different hash returns True."""
    manager.record_ingestion("id1", "docs/a.txt", "hash1", 5, "indexed")
    assert manager.is_changed("docs/a.txt", "hash2") is True


def test_record_and_get_all_indexed(manager: IndexManager) -> None:
    """record_ingestion then get_all_indexed returns the record."""
    manager.record_ingestion("id1", "docs/handbook.md", "abc", 10, "indexed", format="md")
    rows = manager.get_all_indexed()
    assert len(rows) == 1
    assert rows[0]["doc_id"] == "id1"
    assert rows[0]["source_path"] == "docs/handbook.md"
    assert rows[0]["chunk_count"] == 10


def test_remove(manager: IndexManager) -> None:
    """remove deletes the record."""
    manager.record_ingestion("id1", "docs/a.txt", "h", 1, "indexed")
    manager.remove("id1")
    assert manager.get_all_indexed() == []
