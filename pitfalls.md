# Common Pitfalls — Read Before Coding

Every pitfall here was discovered through trial and error. Ignoring these WILL cause bugs.

---

## P1: LangGraph State Updates are PARTIAL DICTS

**Problem:** Node functions return updates, not the full state. LangGraph merges them.

```python
# WRONG — returns entire state, causes merge conflicts and overwrites
def my_node(state: GraphState) -> GraphState:
    state["compliance"] = result
    return state

# RIGHT — returns only the fields this node owns
def my_node(state: GraphState) -> dict:
    return {"compliance": result}
```

**Also wrong:** Modifying the input state dict in-place. Always create new values.

---

## P2: TypedDict is NOT validated at runtime

**Problem:** TypedDict is only for type-checking (mypy). At runtime, it's a plain dict.

```python
# This will NOT raise an error even if "decision" is missing:
result: ComplianceResult = {"decision": "BLOCKED"}  # mypy happy, runtime silent on missing fields

# SOLUTION: Use Pydantic internally for validation, convert to TypedDict at boundary
from pydantic import BaseModel

class ComplianceResultModel(BaseModel):
    decision: Literal["ALLOWED", "BLOCKED"]
    categories: list[str]
    confidence: float
    rationale: str
    matched_signals: list[str]

# Validate, then convert
validated = ComplianceResultModel(**raw_data)
result: ComplianceResult = validated.model_dump()  # now it's a TypedDict-compatible dict
```

---

## P3: Qdrant Client Sync vs Async

**Problem:** LangGraph nodes are synchronous functions. Using AsyncQdrantClient will fail.

```python
# WRONG in sync LangGraph nodes
from qdrant_client import AsyncQdrantClient  # DON'T

# RIGHT
from qdrant_client import QdrantClient  # sync version
client = QdrantClient(host="localhost", port=6333)
```

If you need async later (FastAPI endpoint), use `run_in_executor` to call sync code.

---

## P4: Sentence-Transformers Model Loading

**Problem:** Loading a model is SLOW (several seconds). Loading per-request will destroy latency.

```python
# WRONG — loads model every request
def embed_query(self, query: str) -> list[float]:
    model = SentenceTransformer("all-MiniLM-L6-v2")  # 3+ seconds!
    return model.encode(query).tolist()

# RIGHT — load once at init
class EmbeddingProvider:
    def __init__(self, model_name: str):
        self._model = SentenceTransformer(model_name)  # loads once
    
    def embed_query(self, query: str) -> list[float]:
        return self._model.encode(query).tolist()  # fast
```

**Same applies to:** Cross-encoder reranker model. Load once.

---

## P5: pdfplumber Exceptions

**Problem:** pdfplumber throws various exceptions on malformed PDFs.

```python
# WRONG — will crash on bad PDFs
import pdfplumber
with pdfplumber.open(path) as pdf:
    text = "\n".join(page.extract_text() for page in pdf.pages)

# RIGHT — handle failures gracefully
import pdfplumber
try:
    with pdfplumber.open(path) as pdf:
        pages_text = []
        for i, page in enumerate(pdf.pages):
            try:
                text = page.extract_text()
                if text:
                    pages_text.append(text)
            except Exception as e:
                logger.warning("pdf_page_extraction_failed", page=i, error=str(e))
        return "\n\n".join(pages_text)
except Exception as e:
    raise DocumentParseError(f"PDF parsing failed: {e}") from e
```

---

## P6: BM25 Index Must Be Rebuilt

**Problem:** The BM25 index is in-memory. When documents change, it's stale.

**Solution:** Rebuild BM25 index during ingestion pipeline. Store tokenized corpus alongside vector index. Two strategies:
1. **Simple:** Rebuild from scratch on every ingestion run using all stored chunk texts.
2. **Incremental:** Store BM25 corpus in a pickle file. Add/remove entries during ingestion.

For MVP, use strategy 1 (rebuild). It's correct by construction.

---

## P7: LLM Response Validation

**Problem:** LLM responses may be empty, malformed JSON, or contain unexpected format.

```python
# WRONG — assumes response is valid JSON
response = llm_client.chat_completion(system_prompt, user_msg, response_format="json")
result = json.loads(response)  # will crash on malformed response

# RIGHT — validate with fallback
try:
    response = llm_client.chat_completion(system_prompt, user_msg, response_format="json")
    # Strip markdown code fences that LLMs sometimes add
    cleaned = response.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1].rsplit("```", 1)[0]
    result = json.loads(cleaned)
    # Validate expected fields exist
    if "decision" not in result:
        raise ValueError("Missing 'decision' field")
except (json.JSONDecodeError, ValueError, KeyError) as e:
    logger.error("llm_response_parse_failed", error=str(e), response=response[:200])
    # Return fail-safe default
    result = {"decision": "BLOCKED", "categories": ["unknown"], "confidence": 0.0, ...}
```

---

## P8: Prompt Templates with Curly Braces

**Problem:** Python's `.format()` interprets `{}` as substitution markers. Prompts containing JSON examples will break.

```python
# WRONG — prompt contains JSON example with {}, .format() will crash
prompt = "Respond with JSON: {\"decision\": \"BLOCKED\"}"
rendered = prompt.format(query=user_query)  # KeyError: '"decision"'

# RIGHT — use string.Template with $variable syntax
from string import Template
prompt = Template("Query: $query\nRespond with JSON: {\"decision\": \"BLOCKED\"}")
rendered = prompt.substitute(query=user_query)  # works!
```

**Rule:** ALL prompt templates use `$variable` syntax. NEVER use `{variable}` in prompts.

---

## P9: structlog Configuration

**Problem:** Calling `structlog.configure()` multiple times or in wrong order causes silent misconfiguration.

```python
# WRONG — configured in every module
# services/compliance.py
import structlog
structlog.configure(...)  # DON'T!

# RIGHT — configure ONCE in main.py, use get_logger() everywhere else
# main.py
import structlog
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.PrintLoggerFactory(),
)

# Any other module:
import structlog
logger = structlog.get_logger()
```

---

## P10: Guard Functions Must Be Pure

**Problem:** Edge guard functions run during graph execution. Side effects cause unpredictable behavior.

```python
# WRONG — modifies state, logs, makes network calls
def is_blocked(state: GraphState) -> str:
    logger.info("checking compliance")  # side effect!
    state["current_node"] = "guard"     # mutation!
    return "refusal" if state["compliance"]["decision"] == "BLOCKED" else "router"

# RIGHT — pure function, only reads state
def is_blocked(state: GraphState) -> str:
    if state["compliance"]["decision"] == "BLOCKED":
        return "refusal"
    return "router"
```

---

## P11: Embedding Dimension Mismatch

**Problem:** If you change the embedding model, existing vectors in Qdrant become incompatible.

**Rule:** When changing `EMBEDDING_MODEL`, you MUST re-create the Qdrant collection AND re-ingest all documents. Add a check at startup:
```python
collection_info = qdrant_client.get_collection(collection_name)
if collection_info.config.params.vectors.size != embedding_provider.dimension:
    raise RuntimeError(
        f"Qdrant collection dimension ({collection_info.config.params.vectors.size}) "
        f"does not match embedding model dimension ({embedding_provider.dimension}). "
        "Re-create collection and re-ingest documents."
    )
```

---

## P12: Qdrant Collection Must Exist Before Queries

**Problem:** Querying a non-existent collection throws an exception.

```python
# At startup, ensure collection exists:
from qdrant_client.models import VectorParams, Distance

def ensure_collection(client: QdrantClient, name: str, dimension: int):
    collections = [c.name for c in client.get_collections().collections]
    if name not in collections:
        client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(size=dimension, distance=Distance.COSINE),
        )
```

---

## P13: LangGraph `add_conditional_edges` Return Values

**Problem:** The function passed to `add_conditional_edges` must return a STRING matching a registered node name. Returning None or an unregistered name causes a runtime crash.

```python
# WRONG — "answer" is not a registered node name (it's "answer_draft")
graph.add_conditional_edges("router", lambda s: "answer")  # crash!

# RIGHT — must match exactly
graph.add_conditional_edges("router", lambda s: "answer_draft")
```

**Rule:** Define node name constants and use them everywhere:
```python
NODE_NORMALIZE = "normalize"
NODE_COMPLIANCE = "compliance"
NODE_REFUSAL = "refusal"
# ... etc.
```

---

## P14: Async/Sync Mismatch in FastAPI + LangGraph

**Problem:** FastAPI endpoints are async. LangGraph `graph.invoke()` is synchronous. Calling sync code from async causes event loop blocking.

```python
# WRONG — blocks the event loop
@app.post("/query")
async def query(request: QueryRequest):
    result = graph.invoke(state)  # blocking!
    
# RIGHT — use run_in_executor or make endpoint sync
@app.post("/query")
async def query(request: QueryRequest):
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, graph.invoke, state)

# OR simply use a sync endpoint (FastAPI handles it via threadpool)
@app.post("/query")
def query(request: QueryRequest):  # no async
    result = graph.invoke(state)
```

**Recommendation for MVP:** Use sync endpoint. Simpler, no async pitfalls.

---

## P15: Import Cycles

**Problem:** `state.py` imports types. Nodes import state. Services import types from state. If services also import nodes, you get a cycle.

**Rule:**
- `state.py` → imports NOTHING from project (only stdlib/typing)
- `services/` → imports from `state.py`, `config.py` only
- `nodes/` → imports from `state.py`, `services/`
- `graph/` → imports from `nodes/`, `state.py`
- `main.py` → imports from `graph/`, `services/`, `config.py`

**Never:** `services/` importing from `nodes/` or `graph/`.

---

## P16: JSON Serialization of TypedDicts

**Problem:** `json.dumps()` works on TypedDicts (they're dicts), but datetime objects, sets, and other non-JSON types will crash.

```python
# WRONG — datetime in telemetry timestamps
{"started_at": datetime.now()}  # json.dumps will crash

# RIGHT — always use ISO strings
{"started_at": datetime.now().isoformat()}
```

**Rule:** All values in GraphState MUST be JSON-serializable. Use strings for timestamps, lists for sets, dicts for complex objects.

---

## P17: Qdrant Payload Size Limits

**Problem:** Qdrant payloads have practical size limits. Storing full chunk text + metadata in the payload is fine for typical chunks (512 tokens ≈ 2KB text), but be aware.

**Rule:** Keep chunk text in payload (needed for BM25 and context assembly). Keep metadata compact. Don't store base64 images or binary data in payloads.

---

## P18: Race Conditions in Telemetry Timing

**Problem:** If you use `time.time()` for span timing across node boundaries, clock skew isn't an issue (single process), but overlapping spans can confuse analysis.

**Rule:** Each span is self-contained within a node. Don't start a span in one node and end it in another. Each node starts and ends its own span.

---

## P19: LangGraph State Initialization

**Problem:** If a node tries to read a field that wasn't initialized in `create_initial_state()`, it gets a KeyError.

**Rule:** `create_initial_state()` MUST initialize EVERY field in GraphState, even if with empty defaults. See `docs/contracts/state-ownership.md` for the factory function.

---

## P20: Testing with Real LLMs is Flaky

**Problem:** LLM responses are non-deterministic. Tests using real LLMs will fail randomly.

**Rule:**
- **Unit tests:** Mock the LLMClient. Return deterministic responses.
- **Integration tests:** Mock the LLMClient with realistic but fixed responses.
- **Eval tests:** Use real LLMs but with `temperature=0` and score against rubrics, not exact match.
- **Never:** Assert on exact LLM output text in unit/integration tests.
