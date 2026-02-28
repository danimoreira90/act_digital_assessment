"""SQLite document index. Section 4. Implements IndexManagerProtocol."""

from __future__ import annotations

import sqlite3
from datetime import UTC
from pathlib import Path
from typing import Any

_SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id       TEXT PRIMARY KEY,
    source_path  TEXT NOT NULL UNIQUE,
    doc_hash     TEXT NOT NULL,
    chunk_count  INTEGER NOT NULL DEFAULT 0,
    status       TEXT NOT NULL DEFAULT 'indexed',
    format       TEXT NOT NULL,
    file_size    INTEGER,
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL,
    error_msg    TEXT
);
CREATE INDEX IF NOT EXISTS idx_documents_source_path ON documents(source_path);
CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status);
"""


class IndexManager:
    """SQLite-based document index. _ensure_schema on init."""

    def __init__(self, db_path: str) -> None:
        self._db_path = str(Path(db_path))
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        with sqlite3.connect(self._db_path) as conn:
            conn.executescript(_SCHEMA)

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self._db_path)

    def is_changed(self, source_path: str, doc_hash: str) -> bool:
        """True if document is new or hash differs from stored."""
        with self._conn() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT doc_hash FROM documents WHERE source_path = ?",
                (source_path,),
            ).fetchone()
        if row is None:
            return True
        return bool(row["doc_hash"] != doc_hash)

    def record_ingestion(
        self,
        doc_id: str,
        source_path: str,
        doc_hash: str,
        chunk_count: int,
        status: str,
        format: str = "txt",
        file_size: int | None = None,
        error_msg: str | None = None,
    ) -> None:
        """INSERT OR REPLACE into documents."""
        from datetime import datetime

        now = datetime.now(UTC).isoformat()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO documents
                (doc_id, source_path, doc_hash, chunk_count, status, format,
                 file_size, created_at, updated_at, error_msg)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc_id,
                    source_path,
                    doc_hash,
                    chunk_count,
                    status,
                    format,
                    file_size,
                    now,
                    now,
                    error_msg,
                ),
            )

    def get_all_indexed(self) -> list[dict[str, Any]]:
        """SELECT * FROM documents WHERE status = 'indexed'."""
        with self._conn() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM documents WHERE status = 'indexed'").fetchall()
        return [dict(r) for r in rows]

    def remove(self, doc_id: str) -> None:
        """DELETE FROM documents WHERE doc_id = ?."""
        with self._conn() as conn:
            conn.execute("DELETE FROM documents WHERE doc_id = ?", (doc_id,))
