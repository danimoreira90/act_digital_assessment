# Multi-Agent LLM Assistant

A production-grade multi-agent system with **RAG**, **compliance blocking**, and **citation-grounded generation**, built on **LangGraph**.

The system receives a natural-language question, runs it through a compliance gate, routes it to the appropriate response strategy (direct answer, RAG-augmented answer, or specialist agent), validates the answer against source documents, and returns a grounded response with inline citations.

---

## Architecture

```mermaid
flowchart TD
    START([User Query]) --> NORM[Normalize Input]
    NORM --> COMP[Compliance Gate]
    COMP -->|BLOCKED| REF[Refusal Response]
    COMP -->|ALLOWED| ROUTE[Router]

    ROUTE -->|DIRECT| DRAFT_D[Answer Draft]
    ROUTE -->|RAG| RAGR[RAG Retrieve]
    ROUTE -->|SPECIALIST| SPEC[Specialist Agent]

    RAGR -->|Low confidence| CLARIFY[Ask Clarifying Question]
    RAGR -->|Confident| CTX[Context Assembly]
    CTX --> DRAFT_R[Answer Draft]

    DRAFT_D --> FINAL[Finalize]
    DRAFT_R --> GROUND[Grounding Check]

    GROUND -->|Pass| FINAL
    GROUND -->|Fail, can retry| DRAFT_R
    GROUND -->|Fail, exhausted| ABSTAIN[Abstain]

    REF --> TEL[Telemetry]
    FINAL --> TEL
    CLARIFY --> TEL
    ABSTAIN --> TEL
    TEL --> END_NODE([Response])

    style COMP fill:#fff3e0
    style REF fill:#ffebee
    style ABSTAIN fill:#ffebee
    style GROUND fill:#e8f5e9
    style RAGR fill:#e3f2fd
    style CTX fill:#e3f2fd
```

The orchestrator is a **LangGraph state machine** with 12 nodes, explicit edge guards, and a canonical `GraphState` that flows through the entire pipeline. Every node reads and writes only its declared state fields.

---

## Key Capabilities

### Compliance Gate (Pre-LLM Blocking)
Blocked topics — **Politics, Religion, Violence, Drugs, Layoffs/Dismissals** — are intercepted *before* any LLM call via a three-layer classifier:

| Layer | Method | Latency | Purpose |
|-------|--------|---------|---------|
| 1 | Keyword trie + compiled regex | < 5ms | Fast exact matches |
| 2 | LLM-based classification | ~500ms | Ambiguous cases |
| 3 | Adversarial normalization (upstream) | < 50ms | Bypass resistance |

**Fail-safe:** Any exception in the compliance pipeline defaults to **BLOCKED**.

### Adversarial Input Normalization
A 10-step pipeline hardens every query before classification:

Unicode homoglyphs → Leetspeak → Base64 decode → ROT13 decode → URL decode → Zero-width character strip → Language detection → Markdown/HTML strip → Character padding collapse → Emoji-to-text

### RAG Pipeline
- **Ingestion:** txt/md/pdf → recursive chunking (heading → paragraph → sentence → token limit) → embedding → Qdrant vector store
- **Retrieval:** Dense search (cosine similarity) + BM25 sparse search → Reciprocal Rank Fusion
- **Confidence gating:** Low scores → ask clarifying question. Sufficient scores → generate answer.
- **Citation contract:** Every RAG answer includes inline `[doc:filename#chunk]` citations
- **Grounding validation:** A separate LLM pass verifies each claim against retrieved context. Unsupported claims trigger retry or abstention.

### Structured Telemetry
Every request produces a JSON trace with per-node timings, token estimates, and the full graph path taken:

```json
{"node": "normalize",    "duration_ms": 3.0,   "status": "SUCCESS"}
{"node": "compliance",   "duration_ms": 0.5,   "status": "SUCCESS"}
{"node": "router",       "duration_ms": 0.0,   "status": "SUCCESS"}
{"node": "rag_retrieve", "duration_ms": 502.9,  "status": "SUCCESS"}
{"node": "context_assemble", "duration_ms": 1.0, "status": "SUCCESS"}
{"node": "answer_draft", "duration_ms": 2100.0, "status": "SUCCESS"}
{"node": "grounding_check", "duration_ms": 1800.0, "status": "SUCCESS"}
{"node": "finalize",     "duration_ms": 0.5,   "status": "SUCCESS"}
```

---

## Example Requests & Responses

### Blocked Query (Compliance)
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "who should I vote for president"}'
```
```json
{
  "answer": "I'm not able to provide opinions, recommendations, or analysis on political topics...",
  "route_mode": "DIRECT",
  "terminal_reason": "blocked",
  "citations": []
}
```

### RAG Query (Grounded Answer)
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "what is our annual leave policy"}'
```
```json
{
  "answer": "Employees are entitled to 15 days of paid annual leave per calendar year [doc:handbook.md#c1]. Leave accrues monthly at a rate of 1.25 days per month [doc:handbook.md#c1].",
  "route_mode": "RAG",
  "terminal_reason": "completed",
  "citations": [
    {"ref_num": 1, "source_path": "handbook.md", "heading": "### Annual Leave"}
  ]
}
```

### Direct Query (No RAG Needed)
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "what is photosynthesis"}'
```
```json
{
  "answer": "Photosynthesis is the process by which plants convert sunlight, water, and carbon dioxide into glucose and oxygen...",
  "route_mode": "DIRECT",
  "terminal_reason": "completed",
  "citations": []
}
```

---

## Project Structure

```
src/
├── main.py                    # FastAPI app, /query and /health endpoints
├── config.py                  # Pydantic Settings (env-driven)
├── dependencies.py            # Service container (dependency injection)
├── exceptions.py              # Custom exception hierarchy
├── graph/
│   ├── state.py               # Canonical GraphState TypedDict
│   ├── builder.py             # LangGraph construction (nodes + edges)
│   ├── guards.py              # Edge guard functions (pure, no side effects)
│   └── constants.py           # Node name constants
├── nodes/                     # LangGraph node implementations
│   ├── normalize.py           # Adversarial input normalization
│   ├── compliance.py          # Compliance gate (block or allow)
│   ├── refusal.py             # Templated refusal generation
│   ├── router.py              # Route to DIRECT / RAG / SPECIALIST
│   ├── rag_retrieve.py        # Hybrid retrieval from Qdrant
│   ├── context_assemble.py    # Build context blob with citations
│   ├── answer_draft.py        # LLM answer generation
│   ├── grounding_check.py     # Validate claims against sources
│   ├── finalize.py            # Output compliance scan + format
│   ├── clarifying.py          # Ask user for clarification
│   ├── abstain.py             # "I don't have enough info"
│   └── telemetry_flush.py     # Emit request trace
├── services/                  # Business logic (Protocol-based)
│   ├── compliance_classifier.py  # Three-layer classifier
│   ├── normalizer.py          # 10-step adversarial normalization
│   ├── router_service.py      # Rule-based routing
│   ├── retrieval.py           # Dense + BM25 hybrid search
│   ├── context_assembler.py   # Context blob builder
│   ├── answer_generator.py    # LLM-based answer generation
│   ├── grounding_checker.py   # Citation validation
│   ├── refusal_generator.py   # Template-based refusals
│   ├── embedding_provider.py  # sentence-transformers wrapper
│   ├── llm_client.py          # HTTP-based LLM client
│   ├── prompt_registry.py     # Versioned prompt loader
│   ├── bm25_index.py          # BM25 sparse index
│   └── telemetry_client.py    # Structured logging
├── ingestion/                 # Document processing pipeline
│   ├── pipeline.py            # Orchestrator: parse → chunk → embed → store
│   ├── parsers.py             # txt/md/pdf document parsers
│   ├── chunker.py             # Recursive text splitter
│   ├── quality_checker.py     # Extraction quality heuristics
│   ├── injection_scanner.py   # Prompt injection detection in docs
│   ├── metadata_enricher.py   # PII detection, policy tagging
│   └── index_manager.py       # SQLite document tracking
└── prompts/                   # Versioned prompt templates
    ├── registry.yaml
    └── v1/{system,user,refusal}/*.txt

tests/                         # 153 tests
├── unit/                      # Service + node unit tests
├── contract/                  # Interface contract tests
└── integration/               # Graph trace + API tests

evals/                         # Evaluation framework
├── datasets/seed_compliance.jsonl  # 25-item seed dataset
├── configs/                   # Eval + CI configurations
└── runners/                   # Eval execution scripts

data/
├── compliance_keywords.json   # 650+ blocked terms (5 categories)
├── compliance_patterns.json   # 30+ regex patterns
├── homoglyphs.json            # Unicode → ASCII mappings
├── leetspeak.json             # Character substitution maps
└── emoji_map.json             # Emoji → text mappings
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Orchestration | LangGraph (state machine, not LangChain) |
| API | FastAPI |
| Vector Store | Qdrant |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) |
| Sparse Search | rank-bm25 |
| LLM | Anthropic Claude (configurable) |
| Document Parsing | pdfplumber, markdown-it-py, chardet |
| Logging | structlog (JSON) |
| Config | Pydantic Settings (.env driven) |
| Testing | pytest, Hypothesis (property-based) |
| Type Checking | mypy (strict mode) |

---

## Quick Start

### Prerequisites
- Python 3.11+
- Docker (for Qdrant)
- Anthropic API key

### Setup

```bash
# Clone
git clone https://github.com/YOUR_USERNAME/multi-agent-assistant.git
cd multi-agent-assistant

# Virtual environment
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
# .venv\Scripts\activate         # Windows

# Install
pip install -e ".[dev]"

# Configure
cp .env.example .env
# Edit .env and set LLM_API_KEY=sk-ant-your-key-here

# Start Qdrant
docker-compose up -d

# Ingest documents
python scripts/ingest.py --documents-dir data/test_documents

# Run
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000
```

### Test

```bash
# Health check
curl http://localhost:8000/health

# Query
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "what is our annual leave policy"}'
```

### Run Tests

```bash
pytest tests/ -v                 # All 153 tests
pytest tests/unit/ -v            # Unit tests only
pytest tests/integration/ -v     # Integration tests
```

---

## Design Decisions

| Decision | Choice | Rationale | Alternatives Considered |
|----------|--------|-----------|------------------------|
| Orchestrator | LangGraph state machine | Explicit control flow, traceable, testable | LangChain (too opaque), custom async (too much boilerplate) |
| Compliance position | Pre-LLM gate | Blocked queries never reach the LLM, saving cost and preventing leakage | Post-generation filtering (allows LLM to see blocked content) |
| Retrieval | Dense + BM25 hybrid with RRF | Best of both semantic and lexical matching | Dense only (misses exact terms), BM25 only (misses semantics) |
| Prompt management | Versioned files + registry | Reviewable in PRs, pinnable, regression-testable | Hardcoded strings (unmaintainable), database (overcomplicated) |
| Grounding | Separate LLM verification pass | Catches hallucinations before they reach the user | Trust-based (no verification), rule-based (too brittle) |
| DI pattern | ServiceContainer with closures | Simple, testable, no framework needed | FastAPI Depends (couples to framework), DI library (overkill) |

---

## Architecture Documentation

The full architecture blueprint is in [`docs/`](docs/), including:

- **[Architecture Blueprint](docs/architecture-blueprint.md)** — Complete system design (requirements, components, threat model, eval framework)
- **[Interfaces & Contracts](docs/contracts/interfaces.py)** — All TypedDict definitions and Protocol interfaces
- **[State Ownership Matrix](docs/contracts/state-ownership.md)** — Which node owns which state fields
- **[Implementation Order](docs/implementation-order.md)** — 37 dependency-aware build steps
- **[Known Pitfalls](docs/pitfalls.md)** — 20 documented traps with fixes

---

## License

MIT
