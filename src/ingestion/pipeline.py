"""Ingestion: parse → quality → chunk → metadata → inject scan → embed → Qdrant → SQLite → BM25."""

from __future__ import annotations

import hashlib
import uuid
from pathlib import Path
from typing import TYPE_CHECKING, Any

from src.exceptions import DocumentParseError

if TYPE_CHECKING:
    from src.ingestion.chunker import TextChunker
    from src.ingestion.index_manager import IndexManager
    from src.ingestion.injection_scanner import InjectionScanner
    from src.ingestion.metadata_enricher import MetadataEnricher
    from src.ingestion.parsers import DocumentParser
    from src.ingestion.quality_checker import QualityChecker


def _doc_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class IngestionPipeline:
    """Orchestrates parse → quality → chunk → enrich → embed → upsert → record → rebuild BM25."""

    def __init__(
        self,
        parser: DocumentParser,
        quality_checker: QualityChecker,
        chunker: TextChunker,
        enricher: MetadataEnricher,
        injection_scanner: InjectionScanner,
        embedding_provider: Any,
        qdrant_client: Any,
        index_manager: IndexManager,
        bm25_index: Any,
        collection_name: str = "documents",
    ) -> None:
        self._parser = parser
        self._quality = quality_checker
        self._chunker = chunker
        self._enricher = enricher
        self._injection = injection_scanner
        self._embedding = embedding_provider
        self._qdrant = qdrant_client
        self._index = index_manager
        self._bm25 = bm25_index
        self._collection = collection_name
        self._all_indexed_chunks: list[dict[str, Any]] = []

    def ingest_file(self, file_path: str) -> tuple[bool, str]:
        """Ingest one file. Returns (success, message)."""
        path = Path(file_path)
        try:
            text, meta = self._parser.parse(str(path))
        except DocumentParseError as e:
            return False, str(e)
        quality = self._quality.check(text, meta)
        if quality == "poor":
            return False, "quality poor"
        raw_chunks = self._chunker.chunk(text, meta)
        if not raw_chunks:
            return False, "no chunks"
        doc_id = str(uuid.uuid4())
        source_path = str(path)
        doc_hash = _doc_hash(path)
        enriched = self._enricher.enrich(
            raw_chunks,
            doc_id=doc_id,
            source_path=source_path,
            source_format=meta.get("format", "txt"),
            doc_hash=doc_hash,
            quality_flag=quality,
            injection_scanner=self._injection,
        )
        to_index = [c for c in enriched if not c["metadata"].get("injection_risk")]
        if not to_index:
            self._index.record_ingestion(doc_id, source_path, doc_hash, 0, "indexed")
            return True, "indexed 0 (all filtered)"
        vectors = self._embedding.embed_texts([c["text"] for c in to_index])
        points: list[Any] = []
        for chunk, vec in zip(to_index, vectors, strict=False):
            cid = chunk["metadata"]["chunk_id"]
            payload = {**chunk["metadata"], "text": chunk["text"]}
            # Qdrant 1.7 server often expects integer point ids; chunk_id stays in payload
            point_id = hash(cid) & 0x7FFFFFFFFFFFFFFF
            try:
                from qdrant_client.models import PointStruct

                points.append(PointStruct(id=point_id, vector=vec, payload=payload))
            except ImportError:
                points.append({"id": point_id, "vector": vec, "payload": payload})
        if points:
            self._qdrant.upsert(collection_name=self._collection, points=points)
        self._index.record_ingestion(
            doc_id,
            source_path,
            doc_hash,
            len(to_index),
            "indexed",
            format=meta.get("format", "txt"),
        )
        self._all_indexed_chunks.extend(to_index)
        return True, f"indexed {len(to_index)} chunks"

    def finish(self) -> None:
        """Call after all files; rebuilds BM25."""
        self._bm25.rebuild(self._all_indexed_chunks)
