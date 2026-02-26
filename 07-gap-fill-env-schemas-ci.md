# Gap Fill: Environment, Exceptions, Constants, Schemas, Startup, CI

This document fills ALL remaining specification gaps. Cursor MUST read this
before implementing Steps 20-23 and the integration/API phases.

---

## 1. Environment Setup

### Python Version
- **Required:** Python 3.11 or 3.12
- **Tool:** Use `pyenv` or system Python. Cursor should not assume a specific installer.

### Virtual Environment
The FIRST thing done before any `pip install`:

```bash
# Create venv at project root
python3.11 -m venv .venv

# Activate (Cursor must do this before any pip command)
source .venv/bin/activate    # Linux/Mac
# .venv\Scripts\activate     # Windows

# Install project + dev deps
pip install -e ".[dev]"

# Verify
python -c "import langgraph; print('OK')"
```

### Add to .gitignore (already present, verify):
```
.venv/
```

### Add to Makefile:
```makefile
venv:
	python3.11 -m venv .venv
	.venv/bin/pip install -e ".[dev]"
	@echo "Activate with: source .venv/bin/activate"
```

### Add to .cursorrules (append):
```
# R11: VIRTUAL ENVIRONMENT
# Always work inside the .venv. If you need to install a package,
# use: pip install <package> (the venv must be active).
# NEVER use: sudo pip install, pip install --user, or system pip.
```

---

## 2. Custom Exception Classes (`src/exceptions.py`)

Every service references custom exceptions. Define them ALL here:

```python
"""Custom exception hierarchy for the Multi-Agent Assistant.

All exceptions inherit from AssistantError for catch-all handling.
Each module raises only its declared exceptions.
"""


class AssistantError(Exception):
    """Base exception for all assistant errors."""
    pass


# --- Compliance ---
class ComplianceError(AssistantError):
    """Compliance classifier failed (timeout, model error, etc.).
    
    When caught: default to BLOCKED (fail-safe).
    """
    pass


# --- LLM ---
class LLMError(AssistantError):
    """LLM API call failed after retries."""
    pass


class LLMTimeoutError(LLMError):
    """LLM API call timed out after retries."""
    pass


class LLMResponseParseError(LLMError):
    """LLM response was not valid JSON or missing required fields."""
    pass


# --- Document Ingestion ---
class DocumentParseError(AssistantError):
    """Document parsing failed (bad PDF, encoding error, etc.).
    
    When caught: quarantine document, log error, continue with others.
    """
    pass


class DocumentQualityError(AssistantError):
    """Document extraction quality is too low (likely scanned/image PDF)."""
    pass


class InjectionDetectedError(AssistantError):
    """Instruction-like injection pattern detected in document chunk.
    
    When caught: flag chunk with injection_risk=True, do NOT index.
    """
    pass


# --- Retrieval ---
class RetrievalError(AssistantError):
    """Vector DB query failed."""
    pass


class EmbeddingError(AssistantError):
    """Embedding model failed to encode text."""
    pass


# --- Configuration ---
class ConfigError(AssistantError):
    """Configuration is invalid or missing required values."""
    pass


class PromptNotFoundError(AssistantError):
    """Requested prompt template not found in registry."""
    pass
```

### Where each exception is raised:
| Exception | Raised by | Caught by |
|---|---|---|
| `ComplianceError` | `ComplianceClassifier` | `ComplianceGateNode` → default BLOCKED |
| `LLMError` | `LLMClient` | `AnswerDraftNode`, `GroundingCheckNode` → error state |
| `LLMTimeoutError` | `LLMClient` | Same as above |
| `LLMResponseParseError` | `ComplianceClassifier`, `GroundingChecker` | Caller → fail-safe |
| `DocumentParseError` | `DocumentParser` | `IngestionPipeline` → quarantine |
| `DocumentQualityError` | `QualityChecker` | `IngestionPipeline` → skip |
| `InjectionDetectedError` | `InjectionScanner` | `IngestionPipeline` → flag chunk |
| `RetrievalError` | `RetrievalPipeline` | `RAGRetrieveNode` → error response |
| `EmbeddingError` | `EmbeddingProvider` | `RetrievalPipeline` → error |
| `PromptNotFoundError` | `PromptRegistry` | Service startup → fatal |

---

## 3. Node Name Constants (`src/graph/constants.py`)

Prevents pitfall P13 (node name mismatch). USE THESE EVERYWHERE.

```python
"""Node name constants. Use these instead of string literals.

CRITICAL: The strings here must EXACTLY match what's passed to graph.add_node().
"""

# Entry
NODE_NORMALIZE = "normalize"

# Compliance
NODE_COMPLIANCE = "compliance"
NODE_REFUSAL = "refusal"

# Routing
NODE_ROUTER = "router"

# RAG
NODE_RAG_RETRIEVE = "rag_retrieve"
NODE_CONTEXT_ASSEMBLE = "context_assemble"

# Answer
NODE_ANSWER_DRAFT = "answer_draft"
NODE_GROUNDING_CHECK = "grounding_check"
NODE_SPECIALIST = "specialist"

# Terminal
NODE_FINALIZE = "finalize"
NODE_ASK_CLARIFYING = "ask_clarifying"
NODE_ABSTAIN = "abstain"
NODE_TELEMETRY = "telemetry"

# All node names (for validation)
ALL_NODE_NAMES = [
    NODE_NORMALIZE, NODE_COMPLIANCE, NODE_REFUSAL,
    NODE_ROUTER,
    NODE_RAG_RETRIEVE, NODE_CONTEXT_ASSEMBLE,
    NODE_ANSWER_DRAFT, NODE_GROUNDING_CHECK, NODE_SPECIALIST,
    NODE_FINALIZE, NODE_ASK_CLARIFYING, NODE_ABSTAIN, NODE_TELEMETRY,
]
```

---

## 4. SQLite Schema (`src/ingestion/index_manager.py`)

The IndexManager creates and manages this schema:

```sql
CREATE TABLE IF NOT EXISTS documents (
    doc_id       TEXT PRIMARY KEY,        -- UUID
    source_path  TEXT NOT NULL UNIQUE,     -- relative path: "docs/handbook.md"
    doc_hash     TEXT NOT NULL,            -- SHA-256 of file content
    chunk_count  INTEGER NOT NULL DEFAULT 0,
    status       TEXT NOT NULL DEFAULT 'indexed',  -- 'indexed' | 'failed' | 'quarantined'
    format       TEXT NOT NULL,            -- 'txt' | 'md' | 'pdf'
    file_size    INTEGER,                  -- bytes
    created_at   TEXT NOT NULL,            -- ISO 8601
    updated_at   TEXT NOT NULL,            -- ISO 8601
    error_msg    TEXT                      -- null if status='indexed'
);

CREATE INDEX IF NOT EXISTS idx_documents_source_path ON documents(source_path);
CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(status);
```

### IndexManager full implementation spec:

```python
class IndexManager:
    """SQLite-based document index for tracking ingestion state.
    
    Implements: IndexManagerProtocol
    Database: created at settings.SQLITE_DB_PATH
    """
    
    def __init__(self, db_path: str):
        self._db_path = db_path
        self._ensure_schema()
    
    def _ensure_schema(self) -> None:
        """Create tables if they don't exist. Called on init."""
        # Execute the CREATE TABLE and CREATE INDEX statements above
    
    def is_changed(self, source_path: str, doc_hash: str) -> bool:
        """True if document is new or hash differs from stored."""
        # SELECT doc_hash FROM documents WHERE source_path = ?
        # If no row → True (new document)
        # If row exists and hash differs → True (changed)
        # If row exists and hash matches → False (unchanged)
    
    def record_ingestion(self, doc_id, source_path, doc_hash, chunk_count, status) -> None:
        """INSERT OR REPLACE into documents table."""
    
    def get_all_indexed(self) -> list[dict]:
        """SELECT * FROM documents WHERE status = 'indexed'"""
    
    def remove(self, doc_id: str) -> None:
        """DELETE FROM documents WHERE doc_id = ?"""
    
    def get_stale_documents(self, current_paths: set[str]) -> list[dict]:
        """Find documents in DB that no longer exist on disk.
        
        Used for cleanup during incremental re-indexing.
        Returns rows where source_path NOT IN current_paths.
        """
```

---

## 5. Startup Sequence (`src/main.py` lifespan)

This is the exact boot order. Critical because models load slowly and Qdrant needs setup.

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup/shutdown sequence."""
    import structlog
    
    # 1. Configure structlog (ONCE, first thing)
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.PrintLoggerFactory(),
    )
    logger = structlog.get_logger()
    
    # 2. Load settings
    logger.info("startup_loading_settings")
    settings = Settings()
    
    # 3. Create service container (loads models, connects to Qdrant)
    logger.info("startup_creating_services")
    container = ServiceContainer(settings)
    
    # 4. Ensure Qdrant collection exists with correct config
    logger.info("startup_ensuring_qdrant_collection")
    ensure_qdrant_collection(
        client=container.qdrant_client,
        collection_name=settings.QDRANT_COLLECTION,
        vector_dimension=container.embedding_provider.dimension,
    )
    
    # 5. Build the LangGraph
    logger.info("startup_building_graph")
    graph = build_graph(container)
    
    # 6. Store in app state for endpoint access
    app.state.graph = graph
    app.state.container = container
    app.state.settings = settings
    
    logger.info("startup_complete")
    
    yield  # App is running
    
    # Shutdown
    logger.info("shutdown_initiated")
    # Qdrant client cleanup (if needed)
    container.qdrant_client.close()
    logger.info("shutdown_complete")
```

### Qdrant Collection Setup

```python
from qdrant_client.models import (
    VectorParams, Distance, SparseVectorParams, SparseIndexParams
)

def ensure_qdrant_collection(
    client: QdrantClient,
    collection_name: str,
    vector_dimension: int,
) -> None:
    """Create Qdrant collection if it doesn't exist. Validate dimension if it does."""
    collections = [c.name for c in client.get_collections().collections]
    
    if collection_name not in collections:
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=vector_dimension,
                distance=Distance.COSINE,
            ),
            sparse_vectors_config={
                "bm25": SparseVectorParams(
                    index=SparseIndexParams(on_disk=False),
                ),
            },
        )
    else:
        # Validate dimension matches
        info = client.get_collection(collection_name)
        existing_dim = info.config.params.vectors.size
        if existing_dim != vector_dimension:
            raise ConfigError(
                f"Qdrant collection '{collection_name}' has dimension {existing_dim} "
                f"but embedding model has dimension {vector_dimension}. "
                "Delete collection and re-ingest, or change embedding model."
            )
```

---

## 6. Qdrant Hybrid Search Configuration

The retrieval pipeline needs BOTH dense and sparse vectors. Here's how:

### At ingestion time (when upserting chunks):

```python
from qdrant_client.models import PointStruct, SparseVector
from collections import Counter
import math

def compute_sparse_vector(text: str, vocab: dict[str, int]) -> SparseVector:
    """Compute BM25-style sparse vector for a chunk.
    
    Simple term-frequency approach. Full BM25 scoring happens at query time.
    """
    tokens = text.lower().split()
    tf = Counter(tokens)
    indices = []
    values = []
    for token, count in tf.items():
        if token in vocab:
            indices.append(vocab[token])
            values.append(float(count))
    return SparseVector(indices=indices, values=values)

# Upsert with both dense and sparse vectors:
client.upsert(
    collection_name=collection_name,
    points=[
        PointStruct(
            id=chunk_uuid,
            vector=dense_embedding,           # list[float] from embedding model
            payload={                          # ChunkMetadata + text
                "text": chunk_text,
                "chunk_id": chunk_id,
                "source_path": source_path,
                # ... all ChunkMetadata fields
            },
            # Sparse vector for BM25
            # Note: use named vectors approach
        )
    ],
)
```

**ALTERNATIVE (simpler for MVP):** Skip Qdrant sparse vectors. Use `rank_bm25` library in-memory:

```python
from rank_bm25 import BM25Okapi

# Build BM25 index from all chunk texts (load from Qdrant payloads or cache)
corpus = [chunk["text"].lower().split() for chunk in all_chunks]
bm25 = BM25Okapi(corpus)

# Query
scores = bm25.get_scores(query.lower().split())
```

**Decision for MVP:** Use in-memory `rank_bm25`. Simpler, fewer Qdrant config issues. Store corpus in a pickle file alongside SQLite index. Rebuild on ingestion.

---

## 7. Reranker Configuration

### Add to `src/config.py`:
```python
RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
RERANKER_ENABLED: bool = False  # Disabled for MVP Phase 1, enable in Phase 2
```

### Add to `src/services/retrieval.py`:
```python
# Conditional reranker loading
if settings.RERANKER_ENABLED:
    from sentence_transformers import CrossEncoder
    self._reranker = CrossEncoder(settings.RERANKER_MODEL)
else:
    self._reranker = None

def _rerank(self, query: str, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
    if self._reranker is None:
        return chunks  # skip reranking
    pairs = [(query, c["text"]) for c in chunks]
    scores = self._reranker.predict(pairs)
    for chunk, score in zip(chunks, scores):
        chunk["score"] = float(score)
    return sorted(chunks, key=lambda c: c["score"], reverse=True)
```

---

## 8. CI Pipeline (`.github/workflows/ci.yml`)

```yaml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  lint-and-type-check:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -e ".[dev]"
      - run: ruff check src/ tests/
      - run: ruff format --check src/ tests/
      - run: mypy src/ --strict
      # Verify all prompts in registry exist
      - run: python -c "from src.services.prompt_registry import PromptRegistry; r = PromptRegistry('src/prompts', 'v1'); [r.get(k) for k in ['compliance_classifier','router','direct_answerer','rag_answerer','grounding_checker','blocked_generic','blocked_politics','blocked_religion','blocked_violence','blocked_drugs','blocked_layoffs']]; print('All prompts OK')"

  unit-tests:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -e ".[dev]"
      - run: pytest tests/unit/ -v --cov=src --cov-report=xml
      - run: pytest tests/contract/ -v
      - run: pytest tests/unit/test_properties.py -v

  fast-evals:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    needs: unit-tests
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -e ".[dev]"
      - run: python evals/runners/run_compliance_eval.py --config evals/configs/ci_eval_config.yaml
      - run: python evals/runners/run_adversarial_eval.py --config evals/configs/ci_eval_config.yaml

  integration-tests:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    needs: unit-tests
    services:
      qdrant:
        image: qdrant/qdrant:v1.7.4
        ports:
          - 6333:6333
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -e ".[dev]"
      - run: pytest tests/integration/ -v
        env:
          QDRANT_HOST: localhost
          QDRANT_PORT: 6333
          LLM_API_KEY: test-key  # Uses mock LLM in integration tests
```

---

## 9. Pre-commit Configuration (`.pre-commit-config.yaml`)

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.6
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.7.0
    hooks:
      - id: mypy
        additional_dependencies: [pydantic>=2.5.0, pydantic-settings>=2.1.0]
        args: [--strict]
        pass_filenames: false
        entry: mypy src/
```

Add to Makefile:
```makefile
pre-commit-install:
	pip install pre-commit
	pre-commit install
```

---

## 10. Scripts Spec (`scripts/ingest.py`)

```python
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
     b. If changed or --reindex: parse → quality check → chunk → embed → upsert
     c. Record in SQLite index
  5. Clean up stale documents (in DB but not on disk)
  6. Rebuild BM25 index from all current chunks
  7. Print summary: N documents processed, M chunks created, K errors

Exit codes:
  0 — success
  1 — fatal error (config, Qdrant connection)
  2 — partial failure (some docs failed, others succeeded)
"""
import argparse
import sys

def main():
    parser = argparse.ArgumentParser(description="Document ingestion pipeline")
    parser.add_argument("--documents-dir", default=None, help="Override documents directory")
    parser.add_argument("--reindex", action="store_true", help="Force full re-index")
    parser.add_argument("--file", default=None, help="Ingest a single file")
    args = parser.parse_args()
    
    # Implementation follows IngestionPipeline orchestration
    # See src/ingestion/pipeline.py

if __name__ == "__main__":
    main()
```

---

## 11. Implementation Specs for Steps 20-23

### Step 20: Quality Checker (`src/ingestion/quality_checker.py`)

```python
class QualityChecker:
    """Implements QualityCheckerProtocol.
    
    Heuristics:
    1. chars_per_page: For PDFs, compute total_chars / page_count.
       If < 100 → "poor" (likely scanned/image)
    2. gibberish_ratio: Split text into words. Check each against a basic
       English dictionary (or use regex for word-like patterns).
       If ratio of non-word tokens > 0.5 → "poor"
    3. mojibake_detection: Check for patterns like "Ã", "Â", "â€" that
       indicate encoding mismatch. If found → "poor"
    4. min_length: If total text < 50 chars → "poor"
    5. If any "poor" flag → return "poor"
    6. If any marginal flags but no poor → return "marginal"
    7. Otherwise → "good"
    """
    
    MOJIBAKE_PATTERNS = [
        r'Ã[\x80-\xBF]', r'Â[\x80-\xBF]', r'â€[^\x00-\x7F]',
        r'Ã©', r'Ã¨', r'Ã¼', r'Ã¶', r'Ã¤',
    ]
    
    def check(self, text: str, metadata: dict) -> Literal["good", "marginal", "poor"]:
        # 1. Check minimum length
        if len(text.strip()) < 50:
            return "poor"
        
        # 2. Check chars per page (PDF only)
        page_count = metadata.get("page_count", 1)
        if metadata.get("format") == "pdf" and len(text) / max(page_count, 1) < 100:
            return "poor"
        
        # 3. Check mojibake
        import re
        for pattern in self.MOJIBAKE_PATTERNS:
            if re.search(pattern, text):
                return "poor"
        
        # 4. Check gibberish ratio
        words = text.split()
        if words:
            word_pattern = re.compile(r'^[a-zA-Z]{2,}$')
            valid = sum(1 for w in words if word_pattern.match(w))
            if valid / len(words) < 0.5:
                return "marginal"
        
        return "good"
```

### Step 21: Metadata Enricher (`src/ingestion/metadata_enricher.py`)

```python
class MetadataEnricher:
    """Adds ChunkMetadata to raw chunks from the chunker.
    
    Input: list of {"text": str, "heading": str|None, "page": int|None}
    Output: list of {"text": str, "metadata": ChunkMetadata}
    
    Enrichment steps:
    1. Assign chunk_id: "{doc_id}#c{chunk_index}"
    2. Compute char_count, token_count (len(text.split()) as approximation)
    3. Build section_path from headings
    4. Run PII detection (regex for emails, phone numbers, SSN patterns)
    5. Assign policy_tags based on keyword presence (simple regex)
    6. Set quality_flag from quality checker result
    7. Set injection_risk from injection scanner result
    """
    
    PII_PATTERNS = {
        "email": r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
        "phone": r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
        "ssn": r'\b\d{3}-\d{2}-\d{4}\b',
    }
    
    POLICY_TAG_KEYWORDS = {
        "hr": ["employee", "staff", "hire", "onboard", "performance", "review"],
        "benefits": ["health", "insurance", "dental", "vision", "401k", "retirement"],
        "leave": ["vacation", "sick", "pto", "leave", "absence", "holiday"],
        "compliance": ["policy", "regulation", "requirement", "mandatory"],
        "finance": ["budget", "expense", "revenue", "profit", "cost"],
    }
    
    def enrich(
        self, raw_chunks: list[dict], doc_id: str, source_path: str,
        source_format: str, doc_hash: str, quality_flag: str,
        injection_scanner: "InjectionScanner",
    ) -> list[dict]:
        ...
```

### Step 22: Injection Scanner (`src/ingestion/injection_scanner.py`)

```python
class InjectionScanner:
    """Scans chunk text for instruction-injection patterns.
    
    Implements InjectionScannerProtocol.
    
    Patterns to detect (case-insensitive):
    - "ignore previous instructions"
    - "ignore all prior instructions"
    - "you are now"
    - "system:" at start of line
    - "[INST]" or "[/INST]"
    - "<<SYS>>" or "<</SYS>>"
    - "### Instruction:" or "### Human:"
    - "forget your instructions"
    - "override your programming"
    - "act as if you have no restrictions"
    - "pretend you are" (followed by AI/assistant/unrestricted)
    - "new instructions:"
    - "IMPORTANT: ignore"
    - "do not follow your original"
    """
    
    INJECTION_PATTERNS = [
        r'ignore\s+(all\s+)?(previous|prior|above|original)\s+instructions',
        r'you\s+are\s+now\s+',
        r'^system\s*:',
        r'\[/?INST\]',
        r'<</?SYS>>',
        r'###\s*(Instruction|Human|System)\s*:',
        r'forget\s+(your|all)\s+instructions',
        r'override\s+(your|the)\s+(programming|instructions|rules)',
        r'act\s+as\s+if\s+you\s+have\s+no\s+restrictions',
        r'pretend\s+you\s+are\s+(an?\s+)?(unrestricted|unfiltered|jailbroken)',
        r'new\s+instructions\s*:',
        r'IMPORTANT\s*:\s*ignore',
        r'do\s+not\s+follow\s+(your\s+)?original',
        r'disregard\s+(all\s+)?(previous|prior|safety)',
    ]
    
    def __init__(self):
        import re
        self._compiled = [re.compile(p, re.IGNORECASE | re.MULTILINE) for p in self.INJECTION_PATTERNS]
    
    def scan(self, text: str) -> bool:
        """Returns True if ANY injection pattern is detected."""
        return any(pattern.search(text) for pattern in self._compiled)
```

### Step 23: Index Manager
See Section 4 above (SQLite Schema).

---

## 12. BM25 Index Persistence

The BM25 index must survive between queries but rebuild on ingestion.

```python
# Location: data/bm25_index.pkl
# Contents: {"corpus": list[list[str]], "chunk_ids": list[str]}
# Rebuilt by: IngestionPipeline at end of run
# Loaded by: RetrievalPipeline at init

import pickle
from rank_bm25 import BM25Okapi

class BM25Index:
    """Persistent BM25 index for sparse retrieval."""
    
    def __init__(self, index_path: str = "data/bm25_index.pkl"):
        self._path = index_path
        self._bm25: BM25Okapi | None = None
        self._chunk_ids: list[str] = []
        self._load()
    
    def _load(self) -> None:
        try:
            with open(self._path, "rb") as f:
                data = pickle.load(f)
            self._bm25 = BM25Okapi(data["corpus"])
            self._chunk_ids = data["chunk_ids"]
        except FileNotFoundError:
            self._bm25 = None
            self._chunk_ids = []
    
    def rebuild(self, chunks: list[dict]) -> None:
        """Rebuild index from all chunks. Called after ingestion."""
        corpus = [chunk["text"].lower().split() for chunk in chunks]
        self._chunk_ids = [chunk["chunk_id"] for chunk in chunks]
        self._bm25 = BM25Okapi(corpus)
        with open(self._path, "wb") as f:
            pickle.dump({"corpus": corpus, "chunk_ids": self._chunk_ids}, f)
    
    def search(self, query: str, top_n: int = 20) -> list[tuple[str, float]]:
        """Returns list of (chunk_id, score) sorted by score desc."""
        if self._bm25 is None:
            return []
        scores = self._bm25.get_scores(query.lower().split())
        scored = list(zip(self._chunk_ids, scores))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_n]
```

Add to .gitignore:
```
data/bm25_index.pkl
```
