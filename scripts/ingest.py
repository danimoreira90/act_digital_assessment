"""CLI script for document ingestion.

Usage:
  python scripts/ingest.py                          # Ingest from default dir (data/documents/)
  python scripts/ingest.py --documents-dir /path/to  # Custom directory
  python scripts/ingest.py --reindex                 # Force full re-index
  python scripts/ingest.py --file /path/to/doc.pdf   # Ingest single file

What it does:
  1. Load settings from .env
  2. Initialize services (embedding model, Qdrant client, index manager)
  3. Scan documents directory
  4. For each document:
     a. Check if changed (via IndexManager.is_changed)
     b. If changed or --reindex: parse -> quality check -> chunk -> embed -> upsert
     c. Record in SQLite index
  5. Rebuild BM25 index from all current chunks
  6. Print summary: N documents processed, M chunks created, K errors

Exit codes:
  0 — success
  1 — fatal error (config, Qdrant connection)
  2 — partial failure (some docs failed, others succeeded)
"""
import argparse
import hashlib
import sys
from pathlib import Path

# Add project root to path when running as script
_project_root = Path(__file__).resolve().parents[1]
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from src.config import Settings
from src.ingestion.chunker import TextChunker
from src.ingestion.index_manager import IndexManager
from src.ingestion.injection_scanner import InjectionScanner
from src.ingestion.metadata_enricher import MetadataEnricher
from src.ingestion.parsers import DocumentParser
from src.ingestion.pipeline import IngestionPipeline, _doc_hash
from src.ingestion.quality_checker import QualityChecker
from src.services.bm25_index import BM25Index
from src.services.embedding_provider import EmbeddingProvider
SUPPORTED_EXTENSIONS = (".txt", ".md", ".markdown", ".pdf")


def _ensure_qdrant_collection(qdrant_client, collection_name: str, dimension: int) -> None:
    """Create collection if it does not exist."""
    from qdrant_client.models import Distance, VectorParams

    try:
        collections = qdrant_client.get_collections().collections
        names = [c.name for c in collections]
    except Exception:
        names = []
    if collection_name not in names:
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=dimension, distance=Distance.COSINE),
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Document ingestion pipeline")
    parser.add_argument("--documents-dir", default=None, help="Override documents directory")
    parser.add_argument("--reindex", action="store_true", help="Force full re-index")
    parser.add_argument("--file", default=None, help="Ingest a single file")
    args = parser.parse_args()

    settings = Settings()
    documents_dir = Path(args.documents_dir or settings.DOCUMENTS_DIR)
    if args.file:
        documents_dir = Path(args.file).parent
        files_to_ingest = [Path(args.file)] if Path(args.file).exists() else []
    else:
        if not documents_dir.exists():
            print(f"Documents directory does not exist: {documents_dir}")
            return 1
        files_to_ingest = [
            f for f in documents_dir.rglob("*")
            if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
        ]
        files_to_ingest.sort()

    if not files_to_ingest:
        print("No documents to ingest.")
        return 0

    # Initialize services
    try:
        embedding_provider = EmbeddingProvider(settings=settings)
        dimension = embedding_provider.dimension
    except Exception as e:
        print(f"Fatal: Failed to load embedding model: {e}")
        return 1

    try:
        from qdrant_client import QdrantClient
        qdrant_client = QdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT,
            check_compatibility=False,
        )
    except Exception as e:
        print(f"Fatal: Failed to connect to Qdrant: {e}")
        return 1

    _ensure_qdrant_collection(qdrant_client, settings.QDRANT_COLLECTION, dimension)

    index_manager = IndexManager(settings.SQLITE_DB_PATH)
    bm25_index = BM25Index(index_path="data/bm25_index.pkl")

    parser_instance = DocumentParser()
    quality_checker = QualityChecker()
    chunker = TextChunker(chunk_size=settings.CHUNK_SIZE, overlap=settings.CHUNK_OVERLAP)
    enricher = MetadataEnricher()
    injection_scanner = InjectionScanner()

    pipeline = IngestionPipeline(
        parser=parser_instance,
        quality_checker=quality_checker,
        chunker=chunker,
        enricher=enricher,
        injection_scanner=injection_scanner,
        embedding_provider=embedding_provider,
        qdrant_client=qdrant_client,
        index_manager=index_manager,
        bm25_index=bm25_index,
        collection_name=settings.QDRANT_COLLECTION,
    )

    docs_ok = 0
    docs_fail = 0
    total_chunks = 0
    errors: list[str] = []

    for file_path in files_to_ingest:
        path = Path(file_path)
        path_str = str(path.resolve())
        ok, msg = pipeline.ingest_file(path_str)
        if ok:
            docs_ok += 1
            if msg.startswith("indexed"):
                parts = msg.split()
                if len(parts) >= 2:
                    try:
                        total_chunks += int(parts[1])
                    except ValueError:
                        pass
        else:
            docs_fail += 1
            errors.append(f"{path.name}: {msg}")

    pipeline.finish()

    print(f"{docs_ok} documents ingested, {total_chunks} chunks created.")
    if errors:
        for e in errors:
            print(f"  Error: {e}")
        return 2 if docs_ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
