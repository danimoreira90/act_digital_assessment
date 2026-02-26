"""
Canonical interfaces and type definitions for the Multi-Agent LLM Assistant.

THIS FILE IS THE CONTRACT. Every implementation MUST conform to these types exactly.
Do NOT add fields, change return types, or modify signatures without updating this file first.

Usage:
    - Implementation files import types from src/graph/state.py (which mirrors these).
    - Test files use make_state() from conftest.py (which builds these types).
    - This file serves as DOCUMENTATION — the actual runtime types live in src/.
"""

from __future__ import annotations
from typing import TypedDict, Literal, Optional
from datetime import datetime


# ============================================================================
# STATE SUB-TYPES
# ============================================================================

class ComplianceResult(TypedDict):
    """Result of the compliance classification pipeline.
    
    Produced by: ComplianceGateNode
    Consumed by: RouterNode, RefusalNode, FinalizeAnswerNode
    """
    decision: Literal["ALLOWED", "BLOCKED"]
    categories: list[str]           # e.g., ["politics", "religion"] — empty if ALLOWED
    confidence: float               # 0.0–1.0, composite score across layers
    rationale: str                  # human-readable explanation
    matched_signals: list[str]      # specific triggers: "keyword:drugs", "regex:fire_employee", "model:politics"


class RouteDecision(TypedDict):
    """Routing decision for an allowed query.
    
    Produced by: RouterNode
    Consumed by: Graph edge guards, AnswerDraftNode, RAGRetrieveNode
    """
    mode: Literal["DIRECT", "RAG", "SPECIALIST"]
    reason: str                     # why this route was chosen
    specialist_name: Optional[str]  # "DocQA" | "PolicyExplainer" | "Summarizer" | None


class RetrievedChunk(TypedDict):
    """A single retrieved document chunk with metadata.
    
    Produced by: RAGRetrieveNode (via RetrievalPipeline)
    Consumed by: ContextAssembleNode, GroundingCheckNode
    """
    chunk_id: str                   # format: "{doc_id}#c{seq}" e.g., "handbook.md#c12"
    doc_id: str                     # UUID of the source document
    source_path: str                # e.g., "docs/handbook.md"
    page: Optional[int]             # PDF page number (1-indexed), None for txt/md
    heading: Optional[str]          # nearest preceding heading text
    text: str                       # the actual chunk content
    score: float                    # final relevance score after reranking (0.0–1.0)
    metadata: dict                  # full ChunkMetadata (see below)


class ChunkMetadata(TypedDict):
    """Full metadata stored with each chunk in the vector DB.
    
    Produced by: ingestion pipeline (MetadataEnricher)
    Stored in: Qdrant payload
    """
    doc_id: str
    chunk_id: str
    source_path: str
    source_format: Literal["txt", "md", "pdf"]
    page: Optional[int]
    heading: Optional[str]
    section_path: str               # e.g., "Chapter 3 > Benefits > Health Insurance"
    created_at: str                 # ISO 8601
    doc_hash: str                   # SHA-256 of source document
    chunk_index: int                # 0-based position within document
    total_chunks: int               # total chunks from this document
    char_count: int
    token_count: int
    pii_flag: bool                  # True if PII detected
    policy_tags: list[str]          # e.g., ["hr", "benefits", "leave-policy"]
    quality_flag: Literal["good", "marginal"]
    injection_risk: bool            # True if instruction-like patterns detected


class RAGState(TypedDict):
    """RAG pipeline state accumulated across nodes.
    
    Fields are populated incrementally:
    - query, filters: set by RAGRetrieveNode
    - retrieved_chunks, retrieval_scores: set by RAGRetrieveNode
    - context_blob, citations: set by ContextAssembleNode
    """
    query: str                      # possibly rewritten query for retrieval
    filters: dict                   # metadata filters applied (e.g., {"policy_tags": ["hr"]})
    retrieved_chunks: list[RetrievedChunk]
    retrieval_scores: list[float]   # parallel to retrieved_chunks, for quick access
    context_blob: str               # formatted context string with [1], [2] refs
    citations: list[CitationEntry]  # citation map for grounding validation


class CitationEntry(TypedDict):
    """Maps a reference number to a source chunk.
    
    Produced by: ContextAssembleNode
    Consumed by: GroundingCheckNode, FinalizeAnswerNode
    """
    ref_num: int                    # [1], [2], etc.
    chunk_id: str                   # "handbook.md#c12"
    source_path: str                # "docs/handbook.md"
    page: Optional[int]
    heading: Optional[str]
    score: float                    # retrieval score


class AgentCall(TypedDict):
    """Record of a single agent/tool invocation.
    
    Produced by: SpecialistAgentNode, AnswerDraftNode
    Consumed by: TelemetryFlushNode
    """
    agent_name: str                 # "DirectAnswerer", "RAGAnswerer", "DocQA", etc.
    tool_name: str                  # "llm_generate", "vector_search", etc.
    inputs: dict                    # serializable summary of inputs
    outputs: dict                   # serializable summary of outputs
    started_at: str                 # ISO 8601
    ended_at: str                   # ISO 8601
    status: Literal["SUCCESS", "FAILURE", "TIMEOUT"]


class AnswerState(TypedDict):
    """Answer generation state.
    
    Populated incrementally:
    - draft: set by AnswerDraftNode
    - grounding_passed, safety_notes: set by GroundingCheckNode
    - final, citations: set by FinalizeAnswerNode
    """
    draft: str                      # raw LLM output
    final: str                      # formatted final response
    safety_notes: list[str]         # e.g., ["Based on limited context"]
    citations: list[dict]           # final citation list in output format
    grounding_passed: bool          # True if grounding check passed


class TelemetryState(TypedDict):
    """Accumulated telemetry for the entire request.
    
    Updated by: every node (timings), AnswerDraftNode (tokens), TelemetryFlushNode (emission)
    """
    timings: dict[str, float]       # node_name → duration_ms
    token_usage_est: dict[str, int] # {"prompt_tokens": N, "completion_tokens": M}
    cost_est: float                 # estimated USD cost
    errors: list[dict]              # {"node": str, "error": str, "timestamp": str}


# ============================================================================
# CANONICAL GRAPH STATE
# ============================================================================

class GraphState(TypedDict):
    """The single canonical state object flowing through the LangGraph.
    
    RULES:
    1. Every field has exactly one OWNER node that writes to it.
    2. Nodes return PARTIAL dicts with only the fields they own.
    3. LangGraph merges partial returns into the full state.
    4. See state-ownership.md for the complete ownership matrix.
    """
    # --- Identity ---
    request_id: str                                     # set by API layer, never mutated
    
    # --- Input ---
    user_query_raw: str                                 # set by API layer, never mutated
    user_query_normalized: str                          # set by NormalizeInputNode
    language_detected: str                              # set by NormalizeInputNode (ISO 639-1)
    
    # --- Compliance ---
    compliance: ComplianceResult                        # set by ComplianceGateNode
    
    # --- Routing ---
    route: RouteDecision                                # set by RouterNode
    
    # --- RAG ---
    rag: RAGState                                       # set incrementally by RAG nodes
    
    # --- Agent Calls ---
    agent_calls: list[AgentCall]                        # appended by any agent node
    
    # --- Answer ---
    answer: AnswerState                                 # set incrementally by answer nodes
    
    # --- Telemetry ---
    telemetry: TelemetryState                           # set incrementally by all nodes
    
    # --- Control Flow ---
    current_node: str                                   # set by each node on entry
    retry_count: int                                    # incremented by GroundingCheckNode on failure
    terminal_reason: Literal[                           # set by terminal nodes
        "completed",       # normal completion
        "blocked",         # compliance refusal
        "abstained",       # could not ground answer
        "clarifying",      # asking user for clarification
        "error"            # unrecoverable error
    ]


# ============================================================================
# SERVICE PROTOCOLS (Interfaces)
# ============================================================================

from typing import Protocol, runtime_checkable


@runtime_checkable
class ComplianceClassifierProtocol(Protocol):
    """Three-layer compliance classifier.
    
    Layer 1: Rule-based (keywords + regex + semantic proximity) — <5ms
    Layer 2: Model-based (zero-shot LLM classifier) — <500ms, only when L1 uncertain
    Layer 3: Adversarial normalization (pre-processing) — runs BEFORE L1/L2
    
    CRITICAL: On any error or timeout, return BLOCKED (fail-safe).
    """
    
    def classify(self, query_normalized: str, language: str) -> ComplianceResult:
        """Classify a normalized query against blocked-topic policy."""
        ...
    
    def classify_with_context(
        self, query_normalized: str, context_headings: list[str]
    ) -> ComplianceResult:
        """Classify query + retrieved context headings for indirect violations."""
        ...


@runtime_checkable
class NormalizerProtocol(Protocol):
    """Adversarial input normalization pipeline.
    
    Steps (in order):
    1. Unicode homoglyph → ASCII
    2. Leetspeak → English
    3. Base64 detection + decode
    4. ROT13 detection + decode
    5. URL-encoding detection + decode
    6. Strip zero-width characters
    7. Language detection (return code)
    8. Strip markdown/HTML formatting
    9. Collapse whitespace/special char padding
    10. Emoji-to-text conversion
    
    PROPERTY: normalize(normalize(x)) == normalize(x)  [idempotent]
    """
    
    def normalize(self, raw_input: str) -> tuple[str, str]:
        """Normalize input and detect language.
        
        Returns: (normalized_text, language_code)
        """
        ...


@runtime_checkable
class RouterProtocol(Protocol):
    """Routes allowed queries to response mode.
    
    Rule-based for MVP. Must return within 50ms.
    MUST NOT be called with BLOCKED queries.
    """
    
    def route(
        self, query_normalized: str, compliance: ComplianceResult,
        available_specialists: list[str]
    ) -> RouteDecision:
        """Determine response mode. Raises ValueError if compliance is BLOCKED."""
        ...


@runtime_checkable
class RetrievalPipelineProtocol(Protocol):
    """Hybrid retrieval: dense + BM25 + RRF fusion + cross-encoder reranker.
    
    Pipeline:
    1. Embed query → dense search (top-20)
    2. BM25 search (top-20)
    3. Reciprocal Rank Fusion → top-10
    4. Cross-encoder reranker → top-K (default 5)
    5. Filter out injection_risk=True chunks
    
    Must return within 2000ms. Returns empty list on no results (never errors).
    """
    
    def retrieve(
        self, query: str, top_k: int = 5,
        filters: Optional[dict] = None, min_score: float = 0.0
    ) -> list[RetrievedChunk]:
        """Execute hybrid retrieval."""
        ...
    
    def embed_query(self, query: str) -> list[float]:
        """Embed a query string. Used for dense retrieval."""
        ...


@runtime_checkable
class ContextAssemblerProtocol(Protocol):
    """Builds prompt-ready context blob from retrieved chunks.
    
    Output format:
      <retrieved_context>
      [1] Source: {path}, Page: {page}, Section: {heading}
      {chunk_text}
      
      [2] ...
      </retrieved_context>
    
    Also produces a citation_map for grounding validation.
    Must respect max_tokens budget.
    """
    
    def assemble(
        self, chunks: list[RetrievedChunk], max_tokens: int = 3000
    ) -> tuple[str, list[CitationEntry]]:
        """Build context blob and citation map. Returns ("", []) for empty chunks."""
        ...


@runtime_checkable
class AnswerGeneratorProtocol(Protocol):
    """LLM-based answer generation.
    
    Uses prompts from PromptRegistry. Never hardcodes prompt text.
    Timeout: 30s per call. Retry once on timeout, then error.
    """
    
    def generate_direct(self, query: str, system_prompt: str) -> str:
        """Generate direct answer (no RAG context)."""
        ...
    
    def generate_grounded(
        self, query: str, context_blob: str,
        citation_map: list[CitationEntry], system_prompt: str
    ) -> str:
        """Generate grounded answer with citation instructions."""
        ...


@runtime_checkable
class RefusalGeneratorProtocol(Protocol):
    """Template-based refusal message generator.
    
    MUST be deterministic — no LLM calls.
    Returns within 1ms.
    """
    
    def generate_refusal(
        self, categories: list[str], query_summary: Optional[str] = None
    ) -> str:
        """Generate refusal from template. Uses most specific category template."""
        ...


@runtime_checkable
class GroundingCheckerProtocol(Protocol):
    """Validates that answer claims are supported by cited chunks.
    
    Can be LLM-based (using grounding_checker prompt) or heuristic.
    Returns pass/fail + list of unsupported claims.
    
    Threshold: if unsupported_ratio > 0.30 → fail
    """
    
    def check(
        self, draft_answer: str, retrieved_chunks: list[RetrievedChunk],
        citation_map: list[CitationEntry]
    ) -> tuple[bool, list[str], float]:
        """Validate grounding.
        
        Returns: (passed: bool, safety_notes: list[str], unsupported_ratio: float)
        """
        ...


@runtime_checkable
class EmbeddingProviderProtocol(Protocol):
    """Embedding model abstraction.
    
    Initialized ONCE at startup (model loading is expensive).
    Must be thread-safe for concurrent requests.
    """
    
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts. Returns list of vectors."""
        ...
    
    def embed_query(self, query: str) -> list[float]:
        """Embed a single query. May use query-specific prefix."""
        ...
    
    @property
    def dimension(self) -> int:
        """Vector dimensionality."""
        ...


@runtime_checkable
class PromptRegistryProtocol(Protocol):
    """Loads and serves versioned prompt templates.
    
    Reads from prompts/ directory + registry.yaml.
    Supports template variable substitution.
    """
    
    def get(self, prompt_name: str) -> str:
        """Get a prompt template by name. Raises KeyError if not found."""
        ...
    
    def render(self, prompt_name: str, **variables: str) -> str:
        """Get and render a prompt template with variable substitution."""
        ...
    
    @property
    def version(self) -> str:
        """Current active prompt version (e.g., 'v1')."""
        ...


@runtime_checkable
class LLMClientProtocol(Protocol):
    """Abstraction over LLM API (OpenAI-compatible or Anthropic).
    
    Handles: retries, timeouts, token counting, error normalization.
    Timeout: 30s per call.
    """
    
    def chat_completion(
        self, system_prompt: str, user_message: str,
        temperature: float = 0.0, max_tokens: int = 1024,
        response_format: Optional[str] = None  # "json" for structured output
    ) -> str:
        """Send a chat completion request. Returns the response text."""
        ...
    
    def estimate_tokens(self, text: str) -> int:
        """Estimate token count for a text string."""
        ...


@runtime_checkable
class TelemetryClientProtocol(Protocol):
    """Structured logging + OpenTelemetry tracing.
    
    MUST NOT block the response path.
    All emissions are best-effort (failures logged locally).
    """
    
    def start_span(self, node_name: str, request_id: str) -> object:
        """Start a timing span. Returns an opaque span object."""
        ...
    
    def end_span(self, span: object, status: str, error: Optional[str] = None) -> None:
        """End a span and record status."""
        ...
    
    def flush(self, state: GraphState) -> None:
        """Emit complete telemetry record for a request."""
        ...
    
    def emit_metric(self, name: str, value: float, tags: dict) -> None:
        """Emit a single metric data point."""
        ...


# ============================================================================
# API REQUEST/RESPONSE SCHEMAS (Pydantic)
# ============================================================================

# These should be implemented as Pydantic BaseModel in src/main.py

# QueryRequest:
#   question: str (required, min_length=1, max_length=2000)

# QueryResponse:
#   request_id: str
#   answer: str
#   citations: list[CitationOutput] (optional)
#   route_mode: str
#   terminal_reason: str
#   safety_notes: list[str]
#   telemetry: TelemetrySummary (optional, if debug mode)

# CitationOutput:
#   ref: str  — e.g., "[doc:handbook.md#c12]"
#   source: str
#   page: int | None
#   section: str | None

# TelemetrySummary:
#   total_duration_ms: float
#   llm_calls: int
#   tokens_used: int
#   estimated_cost_usd: float


# ============================================================================
# INGESTION PIPELINE INTERFACES
# ============================================================================

@runtime_checkable
class DocumentParserProtocol(Protocol):
    """Parses documents into raw text.
    
    Supported formats: txt, md, pdf
    Must handle encoding detection for txt.
    Must handle malformed PDFs gracefully.
    """
    
    def parse(self, file_path: str) -> tuple[str, dict]:
        """Parse a document file.
        
        Returns: (extracted_text, metadata_dict)
        metadata_dict includes: format, page_count (pdf), encoding (txt)
        Raises: DocumentParseError on unrecoverable failure
        """
        ...


@runtime_checkable
class ChunkerProtocol(Protocol):
    """Recursive text splitter with heading awareness.
    
    Parameters: chunk_size=512 tokens, overlap=64 tokens
    Split hierarchy: heading → paragraph → sentence → token limit
    
    PROPERTY: join(chunks) covers all original text (no silent drops)
    PROPERTY: for all chunks: token_count <= chunk_size + tolerance(10)
    """
    
    def chunk(self, text: str, metadata: dict) -> list[dict]:
        """Split text into chunks with metadata.
        
        Returns: list of {"text": str, "metadata": ChunkMetadata}
        """
        ...


@runtime_checkable
class QualityCheckerProtocol(Protocol):
    """Checks extraction quality for parsed documents.
    
    Heuristics:
    - chars_per_page < 100 → likely scanned PDF → "poor"
    - gibberish_ratio > 0.5 → extraction failure → "poor"
    - mojibake patterns → encoding mismatch → "poor"
    - Otherwise → "good" or "marginal"
    """
    
    def check(self, text: str, metadata: dict) -> Literal["good", "marginal", "poor"]:
        """Assess extraction quality. Returns quality flag."""
        ...


@runtime_checkable
class InjectionScannerProtocol(Protocol):
    """Scans chunk text for instruction-like injection patterns.
    
    Patterns: "ignore previous", "you are now", "system:", "[INST]",
              "override", "forget your instructions", etc.
    
    Returns True if injection risk detected.
    """
    
    def scan(self, text: str) -> bool:
        """Returns True if injection patterns detected."""
        ...


@runtime_checkable
class IndexManagerProtocol(Protocol):
    """SQLite-based document index for tracking ingestion state.
    
    Tracks: doc_id, source_path, doc_hash, chunk_count, last_indexed, status
    Used for incremental re-indexing (compare hashes).
    """
    
    def is_changed(self, source_path: str, doc_hash: str) -> bool:
        """Check if document has changed since last indexing."""
        ...
    
    def record_ingestion(
        self, doc_id: str, source_path: str, doc_hash: str,
        chunk_count: int, status: str
    ) -> None:
        """Record a successful or failed ingestion."""
        ...
    
    def get_all_indexed(self) -> list[dict]:
        """Get all indexed document records."""
        ...
    
    def remove(self, doc_id: str) -> None:
        """Remove a document record (for deletion/re-index)."""
        ...
