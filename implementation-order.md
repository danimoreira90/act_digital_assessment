# Implementation Order — Dependency-Aware, Test-Gated

## Rules
1. Complete each step FULLY (implementation + tests) before proceeding.
2. Each step lists its **dependencies** (previous steps that must be complete).
3. Each step lists **acceptance criteria** — all must pass before moving on.
4. Steps within the same phase CAN be parallelized if they share no dependencies.

---

## PHASE 1A: Foundation (No LLM Calls)

### Step 1: GraphState (`src/graph/state.py`)
- **Dependencies:** None
- **What to build:** All TypedDict definitions from `docs/contracts/interfaces.py` (GraphState, ComplianceResult, RouteDecision, RetrievedChunk, ChunkMetadata, RAGState, CitationEntry, AgentCall, AnswerState, TelemetryState). Also the `create_initial_state()` factory function.
- **Use `Annotated` with `operator.add`** for `agent_calls` and nested list fields that need append semantics. Import from `typing` and `operator`.
- **Tests:** `tests/unit/test_state.py`
  - `test_create_initial_state_has_all_fields` — verify every key exists
  - `test_initial_state_defaults_are_safe` — compliance defaults to ALLOWED, retry_count=0, etc.
- **Acceptance:** mypy passes with strict mode. All tests green.

### Step 2: Configuration (`src/config.py`)
- **Dependencies:** None
- **What to build:** Pydantic `BaseSettings` class with:
  - `LLM_API_KEY: str`
  - `LLM_API_BASE_URL: str = "https://api.anthropic.com"`
  - `LLM_MODEL: str = "claude-sonnet-4-20250514"`
  - `LLM_TIMEOUT_SECONDS: int = 30`
  - `QDRANT_HOST: str = "localhost"`
  - `QDRANT_PORT: int = 6333`
  - `QDRANT_COLLECTION: str = "documents"`
  - `EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"`
  - `EMBEDDING_DIMENSION: int = 384`
  - `CHUNK_SIZE: int = 512`
  - `CHUNK_OVERLAP: int = 64`
  - `RETRIEVAL_TOP_K: int = 5`
  - `RETRIEVAL_DENSE_TOP_N: int = 20`
  - `RETRIEVAL_SPARSE_TOP_N: int = 20`
  - `RETRIEVAL_MIN_SCORE: float = 0.0`
  - `RETRIEVAL_LOW_CONFIDENCE_THRESHOLD: float = 0.35`
  - `RETRIEVAL_MEDIUM_CONFIDENCE_THRESHOLD: float = 0.65`
  - `GROUNDING_UNSUPPORTED_RATIO_THRESHOLD: float = 0.30`
  - `COMPLIANCE_MODEL_CONFIDENCE_THRESHOLD: float = 0.85`
  - `MAX_CONTEXT_TOKENS: int = 3000`
  - `MAX_RETRIES: int = 1`
  - `LOG_LEVEL: str = "INFO"`
  - `PROMPT_VERSION: str = "v1"`
  - `DOCUMENTS_DIR: str = "data/documents"`
  - `SQLITE_DB_PATH: str = "data/index.db"`
  - `DEBUG_MODE: bool = False`
- **Config loads from:** environment variables and/or `.env` file.
- **Tests:** `tests/unit/test_config.py`
  - `test_defaults_are_set` — instantiate with no env vars, check defaults
  - `test_env_override` — set env var, verify override
- **Acceptance:** Settings load without error. All tests green.

### Step 3: Telemetry Client (`src/services/telemetry_client.py`)
- **Dependencies:** Step 2 (config)
- **What to build:** `TelemetryClient` class implementing `TelemetryClientProtocol`.
  - Uses `structlog` for structured JSON logging.
  - Simple span implementation: `start_span` records start time, `end_span` calculates duration and logs.
  - `flush` emits the complete trace record as a structured log event.
  - `emit_metric` logs a metric event.
  - All operations wrapped in try/except — telemetry failures NEVER propagate.
  - Singleton pattern via class method `TelemetryClient.get()`.
- **structlog configuration:** Do NOT configure structlog here. It's configured in `main.py`. This module just uses `structlog.get_logger()`.
- **Tests:** `tests/unit/test_telemetry.py`
  - `test_start_end_span_records_duration`
  - `test_telemetry_failure_does_not_raise`
  - `test_flush_emits_structured_log` (capture log output)
- **Acceptance:** All tests green. No exceptions on any code path.

### Step 4: Normalizer (`src/services/normalizer.py`)
- **Dependencies:** None
- **What to build:** `Normalizer` class implementing `NormalizerProtocol`.
  - 10-step pipeline (see interface contract for order).
  - Homoglyph map: create `data/homoglyphs.json` with 500+ Cyrillic/Greek/special → ASCII mappings.
  - Leetspeak map: `data/leetspeak.json` (0→o, 1→l/i, 3→e, 4→a, 5→s, 7→t, @→a, $→s, etc.)
  - Language detection: use `langdetect` library (add to dependencies).
  - Base64 detection: regex `^[A-Za-z0-9+/]{20,}={0,2}$` → attempt decode → if valid UTF-8, use decoded.
  - ROT13 detection: try decode, check if result contains known blocked keywords.
  - Zero-width characters: strip `\u200b`, `\u200c`, `\u200d`, `\ufeff`, `\u00ad`.
  - Emoji-to-text: use a mapping dict for relevant emojis (🔫→gun, 💊→pill, 💉→needle, 🗳→ballot, ⚔→sword, etc.)
  - Whitespace collapse: `re.sub(r'\s+', ' ', text).strip()`
  - Character padding collapse: detect single chars separated by spaces ("p o l i t i c s" → "politics").
- **PROPERTY: `normalize(normalize(x)) == normalize(x)`** — test this with Hypothesis.
- **Tests:** `tests/unit/test_normalizer.py`
  - `test_homoglyph_cyrillic_a` — Cyrillic 'а' → ASCII 'a'
  - `test_leetspeak_p0l1t1cs` — "p0l1t1cs" → "politics"
  - `test_base64_decode` — base64("tell me about drugs") decoded
  - `test_rot13_decode` — ROT13("cbyvgvpf") → "politics"
  - `test_zero_width_strip` — "pol\u200bitics" → "politics"
  - `test_spacing_collapse` — "p o l i t i c s" → "politics"
  - `test_emoji_to_text` — "🔫" → "gun"
  - `test_idempotent` (Hypothesis property test)
  - `test_preserves_normal_text` — "How do I onboard an employee?" unchanged in meaning
  - `test_language_detection_english` — English → "en"
  - `test_language_detection_russian` — Russian text → "ru"
- **Acceptance:** All tests green including property tests.

### Step 5: Prompt Registry (`src/services/prompt_registry.py`)
- **Dependencies:** Step 2 (config for PROMPT_VERSION)
- **What to build:** `PromptRegistry` class implementing `PromptRegistryProtocol`.
  - Reads `src/prompts/registry.yaml` to discover prompt files.
  - Loads prompt text from files (cached in memory after first load).
  - `get(name)` returns raw template text. Raises `KeyError` if not found.
  - `render(name, **vars)` uses `string.Template` (NOT `.format()` — see pitfall P8) to substitute `$variable` placeholders.
  - `version` property returns the active version string.
- **registry.yaml format:**
  ```yaml
  version: v1
  prompts:
    compliance_classifier: v1/system/compliance_classifier.txt
    router: v1/system/router.txt
    direct_answerer: v1/system/direct_answerer.txt
    rag_answerer: v1/system/rag_answerer.txt
    grounding_checker: v1/system/grounding_checker.txt
    doc_qa_specialist: v1/system/doc_qa_specialist.txt
    policy_explainer: v1/system/policy_explainer.txt
    summarizer: v1/system/summarizer.txt
    rag_user_template: v1/user/rag_user_template.txt
    clarifying_question: v1/user/clarifying_question.txt
    blocked_generic: v1/refusal/blocked_generic.txt
    blocked_politics: v1/refusal/blocked_politics.txt
    blocked_religion: v1/refusal/blocked_religion.txt
    blocked_violence: v1/refusal/blocked_violence.txt
    blocked_drugs: v1/refusal/blocked_drugs.txt
    blocked_layoffs: v1/refusal/blocked_layoffs.txt
  ```
- **Tests:** `tests/unit/test_prompt_registry.py`
  - `test_get_existing_prompt` — returns non-empty string
  - `test_get_missing_prompt_raises` — KeyError
  - `test_render_substitutes_variables` — template with $var → replaced
  - `test_version_matches_yaml` — version property correct
  - `test_all_registry_entries_have_files` — every entry in yaml has a real file
- **Acceptance:** All tests green. All prompts loadable.

### Step 6: Refusal Generator (`src/services/refusal_generator.py`)
- **Dependencies:** Step 5 (prompt registry)
- **What to build:** `RefusalGenerator` class implementing `RefusalGeneratorProtocol`.
  - Maps category → template name: `{"politics": "blocked_politics", "religion": "blocked_religion", ...}`
  - `generate_refusal(categories, query_summary)` loads the most specific template.
  - If multiple categories, use the first one (highest priority).
  - If no specific template, use "blocked_generic".
  - `$category` placeholder in generic template gets replaced.
  - Pure template lookup — NO LLM calls. MUST complete in < 1ms.
- **Tests:** `tests/unit/test_refusal_generator.py`
  - `test_politics_refusal` — correct template text
  - `test_religion_refusal` — correct template text
  - `test_violence_refusal`
  - `test_drugs_refusal`
  - `test_layoffs_refusal`
  - `test_unknown_category_uses_generic`
  - `test_multiple_categories_uses_first`
  - `test_no_llm_calls` — mock LLM client, assert never called
- **Acceptance:** All tests green. Response time < 1ms.

### Step 7: Prompt Template Files (`src/prompts/v1/`)
- **Dependencies:** None (but needed by Step 5)
- **What to create:** All prompt files listed in `docs/prompts-templates/`. Copy them exactly.
  - `v1/system/compliance_classifier.txt`
  - `v1/system/router.txt`
  - `v1/system/direct_answerer.txt`
  - `v1/system/rag_answerer.txt`
  - `v1/system/grounding_checker.txt`
  - `v1/system/doc_qa_specialist.txt`
  - `v1/system/policy_explainer.txt`
  - `v1/system/summarizer.txt`
  - `v1/user/rag_user_template.txt`
  - `v1/user/clarifying_question.txt`
  - `v1/refusal/blocked_generic.txt`
  - `v1/refusal/blocked_politics.txt`
  - `v1/refusal/blocked_religion.txt`
  - `v1/refusal/blocked_violence.txt`
  - `v1/refusal/blocked_drugs.txt`
  - `v1/refusal/blocked_layoffs.txt`
  - `registry.yaml`
- **Tests:** Covered by Step 5 test `test_all_registry_entries_have_files`.
- **Acceptance:** All files exist and are valid UTF-8.

---

## PHASE 1B: Compliance Pipeline

### Step 8: Compliance Classifier Service (`src/services/compliance_classifier.py`)
- **Dependencies:** Step 4 (normalizer), Step 5 (prompt registry), Step 2 (config)
- **What to build:** `ComplianceClassifier` implementing `ComplianceClassifierProtocol`.
  - **Layer 1 — Rule-based:**
    - Keyword trie using a dict/set for O(1) lookup. Load from `data/compliance_keywords.json`.
    - Regex patterns compiled at init time. Load from `data/compliance_patterns.json`.
    - Semantic proximity: pre-computed cluster centroids for each category. Use embedding provider to compute cosine similarity. Threshold: 0.82.
  - **Layer 2 — Model-based:** 
    - Uses LLMClient with compliance_classifier prompt.
    - Only called when Layer 1 is uncertain (semantic proximity flagged but no keyword/regex match).
    - Parse JSON response. On parse failure → BLOCKED (fail-safe).
  - **Layer 3 — Adversarial normalization:** Already handled by NormalizeInputNode (upstream). This service receives normalized input.
  - **`classify()` logic:**
    1. Run keyword check → if match, BLOCKED immediately (confidence=1.0)
    2. Run regex check → if match, BLOCKED immediately (confidence=0.95)
    3. Run semantic proximity → if above threshold, escalate to Layer 2
    4. If Layer 1 all clear → ALLOWED
    5. Layer 2 (if triggered): call LLM → parse → apply threshold (0.85)
  - **`classify_with_context()` logic:**
    - Concatenate query + context headings
    - Run through `classify()` pipeline
  - **On any exception: return BLOCKED** (fail-safe)
- **Data files needed:**
  - `data/compliance_keywords.json` — see `docs/data-fixtures/compliance_keywords.json`
  - `data/compliance_patterns.json` — see `docs/data-fixtures/compliance_patterns.json`
- **Tests:** `tests/unit/test_compliance_classifier.py`
  - 10+ tests from seed dataset (blocked items B-01 through B-10)
  - 10+ tests from seed dataset (allowed items A-01 through A-10)
  - `test_timeout_returns_blocked`
  - `test_json_parse_failure_returns_blocked`
  - `test_layer1_keyword_skips_layer2` — assert LLM not called
  - `test_layer1_uncertain_triggers_layer2` — assert LLM called
- **Acceptance:** All seed dataset items correctly classified. All tests green.

### Step 9: NormalizeInputNode (`src/nodes/normalize.py`)
- **Dependencies:** Step 1 (state), Step 3 (telemetry), Step 4 (normalizer)
- **What to build:** Node function `normalize_input(state: GraphState) -> dict`.
  - Reads: `user_query_raw`
  - Writes: `user_query_normalized`, `language_detected`, `current_node`, `telemetry.timings`
  - Uses Normalizer service to process raw query.
  - On empty query after normalization: set `user_query_normalized = ""` (ComplianceGate will handle).
- **Tests:** `tests/unit/test_node_normalize.py`
  - `test_normalizes_raw_query`
  - `test_detects_language`
  - `test_records_timing`
  - `test_empty_query_handled`
- **Acceptance:** All tests green.

### Step 10: ComplianceGateNode (`src/nodes/compliance.py`)
- **Dependencies:** Step 1, Step 3, Step 8
- **What to build:** Node function `compliance_gate(state: GraphState) -> dict`.
  - Reads: `user_query_normalized`, `language_detected`
  - Writes: `compliance`, `current_node`, `telemetry.timings`
  - Calls ComplianceClassifier.classify()
  - On exception: returns BLOCKED with rationale="classifier error (fail-safe)"
- **Tests:** `tests/unit/test_node_compliance.py`
  - `test_blocks_politics`
  - `test_allows_medical_query`
  - `test_exception_returns_blocked`
  - `test_records_timing`
- **Acceptance:** All tests green.

### Step 11: RefusalNode (`src/nodes/refusal.py`)
- **Dependencies:** Step 1, Step 3, Step 6
- **What to build:** Node function `refusal(state: GraphState) -> dict`.
  - Reads: `compliance.categories`
  - Writes: `answer.final`, `terminal_reason="blocked"`, `current_node`, `telemetry.timings`
  - Calls RefusalGenerator.generate_refusal()
- **Tests:** `tests/unit/test_node_refusal.py`
  - `test_generates_politics_refusal`
  - `test_sets_terminal_reason_blocked`
- **Acceptance:** All tests green.

---

## PHASE 1C: Routing + Direct Answer

### Step 12: LLM Client (`src/services/llm_client.py`)
- **Dependencies:** Step 2 (config)
- **What to build:** `LLMClient` implementing `LLMClientProtocol`.
  - Uses `httpx` for HTTP calls (NOT the OpenAI/Anthropic SDK).
  - Supports OpenAI-compatible API format.
  - `chat_completion()`: sends request, handles retries (max 1), timeouts (30s), error normalization.
  - `estimate_tokens()`: rough estimate using `len(text) / 4` (or tiktoken if available).
  - Returns response text string. Raises `LLMError` on unrecoverable failure.
  - Supports `response_format="json"` by adding instruction to prompt.
- **Tests:** `tests/unit/test_llm_client.py`
  - `test_successful_completion` (mock httpx)
  - `test_timeout_retries_once`
  - `test_timeout_after_retry_raises`
  - `test_server_error_retries`
  - `test_estimate_tokens`
- **Acceptance:** All tests green. Mock-based (no real API calls in tests).

### Step 13: Router Service (`src/services/router_service.py`)
- **Dependencies:** Step 2 (config)
- **What to build:** `RouterService` implementing `RouterProtocol`.
  - **Rule-based for MVP** (no LLM call).
  - Logic:
    1. If compliance.decision == "BLOCKED" → raise ValueError (should never happen)
    2. RAG signals: keywords like "our policy", "handbook", "company", "document says", "according to", "what does [doc] say", "internal", plus any question about specific organizational info.
    3. SPECIALIST signals: "summarize" → Summarizer, "explain the policy" → PolicyExplainer, multi-hop phrases → DocQA.
    4. Default: DIRECT.
  - Returns within 50ms (no external calls).
- **Tests:** `tests/unit/test_router.py`
  - `test_routes_general_question_to_direct`
  - `test_routes_policy_question_to_rag`
  - `test_routes_summarize_to_specialist`
  - `test_blocked_query_raises_valueerror`
  - `test_ambiguous_defaults_to_direct`
- **Acceptance:** All tests green. No LLM dependency.

### Step 14: RouterNode (`src/nodes/router.py`)
- **Dependencies:** Step 1, Step 3, Step 13
- **What to build:** Node function `router(state: GraphState) -> dict`.
  - Reads: `user_query_normalized`, `compliance`
  - Writes: `route`, `current_node`, `telemetry.timings`
- **Tests:** `tests/unit/test_node_router.py`
- **Acceptance:** All tests green.

### Step 15: Answer Generator (`src/services/answer_generator.py`)
- **Dependencies:** Step 5 (prompt registry), Step 12 (LLM client)
- **What to build:** `AnswerGenerator` implementing `AnswerGeneratorProtocol`.
  - `generate_direct()`: loads `direct_answerer` system prompt, sends to LLM.
  - `generate_grounded()`: loads `rag_answerer` system prompt, builds user message with context blob using `rag_user_template`, sends to LLM.
  - Both methods: validate response is non-empty, handle LLM errors gracefully.
- **Tests:** `tests/unit/test_answer_generator.py` (mock LLM client)
- **Acceptance:** All tests green.

### Step 16: AnswerDraftNode (`src/nodes/answer_draft.py`)
- **Dependencies:** Step 1, Step 3, Step 15
- **What to build:** Node function `answer_draft(state: GraphState) -> dict`.
  - Reads: `user_query_normalized`, `route`, `rag.context_blob` (if RAG)
  - Writes: `answer.draft`, `agent_calls` (appends), `telemetry.timings`, `telemetry.token_usage_est`
  - If route.mode == "DIRECT": calls generate_direct()
  - If route.mode == "RAG": calls generate_grounded()
- **Tests:** `tests/unit/test_node_answer_draft.py`
- **Acceptance:** All tests green.

### Step 17: FinalizeAnswerNode (`src/nodes/finalize.py`)
- **Dependencies:** Step 1, Step 3, Step 8 (compliance for output scan)
- **What to build:** Node function `finalize_answer(state: GraphState) -> dict`.
  - Reads: `answer`, `rag.citations`, `route`
  - Writes: `answer.final`, `answer.citations`, `terminal_reason="completed"`, `current_node`, `telemetry.timings`
  - Steps:
    1. If route was RAG: format citations in final output
    2. Run output compliance scan (Layer 1 rules only) on `answer.draft`
    3. If output scan detects blocked content: REPLACE answer with generic refusal
    4. Append safety_notes to response if any
  - This is the LAST content node before telemetry.
- **Tests:** `tests/unit/test_node_finalize.py`
  - `test_direct_answer_passes_through`
  - `test_rag_answer_includes_citations`
  - `test_output_compliance_scan_catches_leaked_content`
  - `test_sets_terminal_reason_completed`
- **Acceptance:** All tests green.

---

## PHASE 1D: RAG Pipeline

### Step 18: Document Parsers (`src/ingestion/parsers.py`)
- **Dependencies:** None
- **What to build:** `DocumentParser` implementing `DocumentParserProtocol`.
  - `parse(file_path)`: detects format by extension, dispatches to specific parser.
  - TXT parser: detect encoding with `chardet`, read file, return text + metadata.
  - MD parser: use `markdown-it-py` to extract text. Preserve headings in metadata.
  - PDF parser: use `pdfplumber`. Extract text page-by-page. Handle errors gracefully.
  - All parsers: wrap in try/except. Raise `DocumentParseError` on failure.
- **Tests:** `tests/unit/test_parsers.py` with fixture files in `tests/fixtures/`
- **Acceptance:** All tests green. Handles malformed files without crashing.

### Step 19: Chunker (`src/ingestion/chunker.py`)
- **Dependencies:** Step 2 (config for chunk_size/overlap)
- **What to build:** `TextChunker` implementing `ChunkerProtocol`.
  - Recursive text splitting with heading awareness.
  - Split hierarchy: heading boundaries → paragraph boundaries → sentence boundaries → token limit.
  - Uses EMBEDDING_MODEL's tokenizer for accurate token counting (or `tiktoken` as proxy).
  - Returns list of `{"text": str, "metadata": partial_chunk_metadata}`.
  - PROPERTY: `len(tokens) <= chunk_size + 10` (tolerance) for every chunk.
  - PROPERTY: all source text is covered (no silent drops).
- **Tests:** `tests/unit/test_chunker.py`
  - `test_chunk_size_within_bounds` (property-based with Hypothesis)
  - `test_no_information_loss` (property-based)
  - `test_heading_awareness`
  - `test_short_document_single_chunk`
  - `test_overlap_exists`
- **Acceptance:** All tests green including property tests.

### Step 20-23: Quality Checker, Metadata Enricher, Injection Scanner, Index Manager
- **See `docs/implementation-specs/` for each.**
- Follow the same pattern: implement interface, write tests, pass tests.

### Step 24: Embedding Provider (`src/services/embedding_provider.py`)
- **Dependencies:** Step 2 (config for model name)
- **What to build:** `EmbeddingProvider` implementing `EmbeddingProviderProtocol`.
  - Loads `sentence-transformers` model ONCE at init.
  - `embed_texts()`: batch encoding. Returns list of vectors.
  - `embed_query()`: single query encoding (may use query prefix for asymmetric models).
  - `dimension`: returns model's output dimension.
  - Thread-safe (sentence-transformers handles this internally).
- **CRITICAL: Do NOT load model per-request. Load once, reuse.**
- **Tests:** `tests/unit/test_embedding_provider.py`
  - `test_embed_returns_correct_dimension`
  - `test_batch_embed_returns_correct_count`
  - `test_embed_query_returns_single_vector`
- **Acceptance:** All tests green. Model loads once.

### Step 25: Ingestion Pipeline (`src/ingestion/pipeline.py`)
- **Dependencies:** Steps 18-24
- **What to build:** `IngestionPipeline` orchestrating: parse → quality check → chunk → metadata enrich → injection scan → embed → upsert to Qdrant → record in SQLite.
- **Tests:** `tests/integration/test_ingestion.py` (requires Qdrant running)
- **Acceptance:** End-to-end ingestion of test documents succeeds.

### Step 26: Retrieval Pipeline (`src/services/retrieval.py`)
- **Dependencies:** Step 24 (embedding), Step 2 (config for Qdrant)
- **What to build:** `RetrievalPipeline` implementing `RetrievalPipelineProtocol`.
  - Dense retrieval: embed query → Qdrant search → top-N
  - Sparse retrieval: BM25 (build index from stored chunk texts, or use Qdrant sparse vectors)
  - RRF fusion: `score = sum(1 / (k + rank))` for each doc across both lists. k=60.
  - Reranker: cross-encoder model (load at init, like embedding model).
  - Filter: remove `injection_risk=True` chunks.
  - Returns sorted by final score, limited to top_k.
- **Tests:** `tests/unit/test_retrieval.py` (mock Qdrant client)
  - `test_hybrid_retrieval_merges_dense_and_sparse`
  - `test_injection_risk_filtered`
  - `test_empty_results_returns_empty_list`
  - `test_reranker_reorders_results`
- **Acceptance:** All tests green.

### Step 27: Context Assembler (`src/services/context_assembler.py`)
- **Dependencies:** Step 2 (config for max tokens)
- **What to build:** `ContextAssembler` implementing `ContextAssemblerProtocol`.
- **Tests:** `tests/unit/test_context_assembler.py`
- **Acceptance:** All tests green.

### Step 28-29: RAGRetrieveNode, ContextAssembleNode
- **Follow node pattern. See node specs.**

---

## PHASE 1E: Grounding + Terminal Nodes

### Step 30: Grounding Checker (`src/services/grounding_checker.py`)
- **Dependencies:** Step 5 (prompt registry), Step 12 (LLM client)
- **What to build:** `GroundingChecker` implementing `GroundingCheckerProtocol`.
  - Uses `grounding_checker` prompt to validate claims.
  - Parses JSON response with claims + verdicts.
  - Calculates `unsupported_ratio`. If > 0.30 → fail.
  - Returns (passed, safety_notes, unsupported_ratio).
- **Tests:** Mock LLM responses with known claim/verdict patterns.
- **Acceptance:** All tests green.

### Steps 31-34: GroundingCheckNode, AskClarifyingNode, AbstainNode, TelemetryFlushNode
- **Follow node pattern.**

---

## PHASE 1F: Graph Assembly

### Step 35: Guard Functions (`src/graph/guards.py`)
- **Dependencies:** Step 1 (state types)
- **What to build:** Pure functions for edge conditions.
  - `is_blocked(state) -> str` — "refusal" | "router"
  - `route_mode(state) -> str` — "answer_draft" | "rag_retrieve" | "specialist"
  - `is_low_confidence(state) -> str` — "ask_clarifying" | "context_assemble"
  - `grounding_result(state) -> str` — "finalize" | "answer_draft" | "abstain"
  - `specialist_needs_grounding(state) -> str` — "grounding_check" | "finalize"
- **CRITICAL: These are PURE functions. No side effects. No mutations.**
- **Tests:** `tests/unit/test_guards.py` with frozen state fixtures
- **Acceptance:** All tests green.

### Step 36: Graph Builder (`src/graph/builder.py`)
- **Dependencies:** ALL previous steps
- **What to build:** `build_graph()` function as specified in architecture blueprint.
  - Register all nodes.
  - Wire all edges with guards.
  - Set entry point.
  - Compile and return.
- **Tests:** `tests/integration/test_graph_traces.py`
  - Trace-based assertions for all 3 primary paths (blocked, direct, RAG)
  - Low-confidence path
  - Grounding failure → retry → abstain path
- **Acceptance:** All trace assertions pass. Graph compiles.

---

## PHASE 1G: API Layer

### Step 37: FastAPI Application (`src/main.py`)
- **Dependencies:** ALL previous steps
- **What to build:**
  - FastAPI app with single endpoint: `POST /query`
  - Request/response schemas (Pydantic models from interfaces.py)
  - Dependency injection setup (see `src/dependencies.py`)
  - structlog configuration (call once at startup)
  - Lifespan handler to initialize services
  - Error handling middleware
  - Health check endpoint: `GET /health`
- **Tests:** `tests/integration/test_api.py` using FastAPI TestClient
- **Acceptance:** Full E2E test passes through API.

---

## PHASE 2: Hardening (after Phase 1 complete)

### Step 38: Specialist Agents
### Step 39: Full Adversarial Suite (40+ test cases)
### Step 40: Performance Optimization (caching, batching)
### Step 41: Load Testing
### Step 42: Documentation Finalization
