# Cursor Agent Trigger Prompts

These are the actual prompts you paste into Cursor to execute each phase.
Copy-paste one at a time. Wait for completion before proceeding.

---

## PROMPT 0: Project Scaffolding (CRITICAL — sets up everything)

```
I need you to set up the COMPLETE project scaffolding for a Multi-Agent LLM Assistant.

READ THESE FILES FIRST (they are in the repo) — all of them, not just one:
1. .cursorrules (ALL rules including R11-R15)
2. docs/implementation-specs/06-dependency-injection.md (pyproject.toml, Makefile, docker-compose, .env.example, .gitignore)
3. docs/implementation-specs/07-gap-fill-env-schemas-ci.md (exceptions, constants, SQLite schema, CI pipeline, startup sequence, injection scanner spec, BM25 index)
4. docs/implementation-order.md (file tree)
5. docs/testing-specs/02-evals-and-fixtures.md (eval JSONL files, eval configs, test fixture documents)
6. docs/prompts-templates/ALL_PROMPTS.md (all prompt file contents)
7. docs/data-fixtures/ALL_DATA_FILES.md (compliance keywords, patterns, homoglyphs, leetspeak, emoji map)

STEP 1: Create virtual environment FIRST
  python3.11 -m venv .venv
  source .venv/bin/activate

STEP 2: Create the following directory structure with empty __init__.py files:

src/
  __init__.py
  main.py (placeholder: just a comment)
  config.py (placeholder)
  dependencies.py (placeholder)
  exceptions.py ← FULL IMPLEMENTATION from gap-fill doc Section 2 (all exception classes)
  graph/
    __init__.py
    state.py (placeholder)
    builder.py (placeholder)
    guards.py (placeholder)
    constants.py ← FULL IMPLEMENTATION from gap-fill doc Section 3 (all node name constants)
  nodes/
    __init__.py
    normalize.py, compliance.py, refusal.py, router.py
    rag_retrieve.py, context_assemble.py, answer_draft.py
    grounding_check.py, clarifying.py, abstain.py
    finalize.py, specialist.py, telemetry_flush.py
    (all placeholders with docstrings only)
  services/
    __init__.py
    compliance_classifier.py, normalizer.py, router_service.py
    retrieval.py, context_assembler.py, answer_generator.py
    grounding_checker.py, refusal_generator.py
    embedding_provider.py, llm_client.py
    prompt_registry.py, telemetry_client.py
    bm25_index.py ← placeholder (see gap-fill doc Section 12 for full spec)
    (all placeholders with docstrings only)
  ingestion/
    __init__.py
    pipeline.py, parsers.py, chunker.py, quality_checker.py
    metadata_enricher.py, injection_scanner.py, index_manager.py
    (all placeholders with docstrings only)
  prompts/
    registry.yaml ← copy EXACT content from docs/prompts-templates/ALL_PROMPTS.md
    v1/system/ ← ALL .txt files from ALL_PROMPTS.md (compliance_classifier.txt, router.txt, direct_answerer.txt, rag_answerer.txt, grounding_checker.txt, doc_qa_specialist.txt, policy_explainer.txt, summarizer.txt)
    v1/user/ ← ALL .txt files (rag_user_template.txt, clarifying_question.txt)
    v1/refusal/ ← ALL .txt files (blocked_generic.txt, blocked_politics.txt, blocked_religion.txt, blocked_violence.txt, blocked_drugs.txt, blocked_layoffs.txt)

tests/
  __init__.py
  conftest.py ← FULL IMPLEMENTATION from docs/testing-specs/ALL_TESTS.md
  unit/__init__.py
  contract/__init__.py
  integration/__init__.py
  fixtures/ (create test fixture files — see below)

evals/
  datasets/
    seed_compliance.jsonl ← FULL CONTENT from docs/testing-specs/02-evals-and-fixtures.md (25 JSONL lines)
  scorers/ (empty, placeholder __init__.py)
  runners/
    run_compliance_eval.py ← FULL IMPLEMENTATION from docs/testing-specs/02-evals-and-fixtures.md
    run_adversarial_eval.py ← placeholder
  configs/
    eval_config.yaml ← FULL CONTENT from docs/testing-specs/02-evals-and-fixtures.md
    ci_eval_config.yaml ← FULL CONTENT from docs/testing-specs/02-evals-and-fixtures.md
  reports/.gitkeep

data/
  documents/ (empty)
  test_documents/
    handbook.md ← FULL CONTENT from 02-evals-and-fixtures.md
    benefits_guide.txt ← FULL CONTENT from 02-evals-and-fixtures.md
    data_policy.md ← FULL CONTENT from 02-evals-and-fixtures.md
  compliance_keywords.json ← FULL CONTENT from docs/data-fixtures/ALL_DATA_FILES.md
  compliance_patterns.json ← FULL CONTENT from docs/data-fixtures/ALL_DATA_FILES.md
  homoglyphs.json ← FULL CONTENT from docs/data-fixtures/ALL_DATA_FILES.md
  leetspeak.json ← FULL CONTENT from docs/data-fixtures/ALL_DATA_FILES.md
  emoji_map.json ← FULL CONTENT from docs/data-fixtures/ALL_DATA_FILES.md

scripts/
  ingest.py ← placeholder with argparse skeleton from gap-fill doc Section 10

STEP 3: Create project files:
  pyproject.toml ← from dependency-injection doc
  Makefile ← from dependency-injection doc (include the "venv" target from gap-fill doc)
  docker-compose.yaml ← from dependency-injection doc
  .env.example ← from dependency-injection doc
  .gitignore ← from dependency-injection doc (add: .venv/, data/bm25_index.pkl)
  .pre-commit-config.yaml ← from gap-fill doc Section 9
  .github/workflows/ci.yml ← from gap-fill doc Section 8

STEP 4: Install dependencies
  pip install -e ".[dev]"

STEP 5: Verify
  python -c "import langgraph, fastapi, qdrant_client, sentence_transformers; print('All imports OK')"
  python -c "from src.exceptions import AssistantError; print('Exceptions OK')"
  python -c "from src.graph.constants import ALL_NODE_NAMES; print(f'{len(ALL_NODE_NAMES)} nodes defined')"

Do NOT implement any business logic beyond what's specified above. Scaffolding only.
This should result in a clean project where every subsequent phase has its files ready.
```

---

## PROMPT 1: Phase 1A — Foundation

```
Implement Phase 1A (Foundation) following the implementation order strictly.

READ FIRST:
- .cursorrules (ALL rules)
- docs/contracts/interfaces.py (ALL type definitions and protocols)
- docs/contracts/state-ownership.md (state factory)
- docs/implementation-order.md (Steps 1-7)
- docs/pitfalls.md (especially P1, P2, P8, P9, P16, P19)
- docs/prompts-templates/ALL_PROMPTS.md (for prompt file contents)
- docs/data-fixtures/ALL_DATA_FILES.md (for data files)

IMPLEMENT IN THIS EXACT ORDER:

1. src/graph/state.py — All TypedDict definitions + create_initial_state() factory. Use Annotated[list, operator.add] for agent_calls. Run: mypy src/graph/state.py

2. src/config.py — Pydantic BaseSettings with ALL fields from implementation-order.md Step 2. Run: mypy src/config.py

3. src/services/telemetry_client.py — TelemetryClient with structlog. Singleton pattern. All methods wrapped in try/except. Write tests/unit/test_telemetry.py. Run: pytest tests/unit/test_telemetry.py

4. src/services/normalizer.py — Full 10-step adversarial normalization. Load data files (homoglyphs.json, leetspeak.json, emoji_map.json). Write tests/unit/test_normalizer.py with ALL test cases from implementation-order.md Step 4. Run: pytest tests/unit/test_normalizer.py

5. src/services/prompt_registry.py — Load from registry.yaml, string.Template rendering. Write tests/unit/test_prompt_registry.py. Run: pytest tests/unit/test_prompt_registry.py

6. src/services/refusal_generator.py — Template-based, no LLM. Write tests/unit/test_refusal_generator.py. Run: pytest tests/unit/test_refusal_generator.py

7. Verify all prompt template files exist in src/prompts/v1/ (they should from scaffolding).

After EACH step, run the tests for that step. Fix any failures before proceeding.
After ALL steps, run: pytest tests/unit/ -v && mypy src/ --strict

CRITICAL REMINDERS:
- Prompts use $variable syntax (string.Template), NOT {variable} (.format)
- TypedDicts are NOT validated at runtime — use Pydantic internally where needed
- structlog is NOT configured in services — only in main.py. Use structlog.get_logger()
- All telemetry operations must be wrapped in try/except
```

---

## PROMPT 2: Phase 1B — Compliance Pipeline

```
Implement Phase 1B (Compliance Pipeline) following the implementation order.

READ FIRST:
- .cursorrules
- docs/contracts/interfaces.py (ComplianceClassifierProtocol, NormalizerProtocol)
- docs/contracts/state-ownership.md (which fields each node owns)
- docs/implementation-order.md (Steps 8-11)
- docs/implementation-specs/07-gap-fill-env-schemas-ci.md (Section 2: exception classes, Section 11: injection scanner patterns)
- docs/pitfalls.md (P7 — LLM response validation, P1 — partial state returns)
- docs/testing-specs/ALL_TESTS.md (compliance test cases)
- docs/data-fixtures/ALL_DATA_FILES.md (keywords, patterns)

IMPORTANT: Import exceptions from src/exceptions.py (ComplianceError, LLMResponseParseError).
IMPORTANT: Import node name constants from src/graph/constants.py for current_node field.

IMPLEMENT:

8. src/services/compliance_classifier.py — Three-layer classifier:
   - Layer 1: keyword trie (load compliance_keywords.json), regex (load compliance_patterns.json), semantic proximity (skip for now, add TODO)
   - Layer 2: model-based using LLMClient (only when L1 uncertain)
   - classify() and classify_with_context()
   - On ANY exception → return BLOCKED (fail-safe)
   Write tests/unit/test_compliance_classifier.py with ALL blocked and allowed cases from testing spec.

9. src/nodes/normalize.py — NormalizeInputNode function.
   Signature: normalize_input(state, normalizer, telemetry) -> dict
   Reads: user_query_raw. Writes: user_query_normalized, language_detected, current_node + telemetry.timings
   Write tests/unit/test_node_normalize.py

10. src/nodes/compliance.py — ComplianceGateNode function.
    Signature: compliance_gate(state, classifier, telemetry) -> dict
    Reads: user_query_normalized, language_detected. Writes: compliance, current_node + telemetry.timings
    On exception → BLOCKED with rationale "classifier error (fail-safe)"
    Write tests/unit/test_node_compliance.py

11. src/nodes/refusal.py — RefusalNode function.
    Signature: refusal_node(state, refusal_gen, telemetry) -> dict
    Reads: compliance.categories. Writes: answer.final, terminal_reason="blocked", current_node + telemetry.timings
    Write tests/unit/test_node_refusal.py

CRITICAL: Node functions return PARTIAL dicts, not full state. See pitfall P1.
CRITICAL: compliance_classifier must handle JSON parse errors from LLM. See pitfall P7.
After ALL: pytest tests/unit/ -v && mypy src/ --strict
```

---

## PROMPT 3: Phase 1C — Routing + Direct Answer

```
Implement Phase 1C (Routing + Direct Answer) following the implementation order.

READ FIRST:
- .cursorrules
- docs/contracts/interfaces.py (RouterProtocol, LLMClientProtocol, AnswerGeneratorProtocol)
- docs/implementation-order.md (Steps 12-17)
- docs/pitfalls.md (P7, P8, P14)

IMPLEMENT:

12. src/services/llm_client.py — HTTP-based LLM client using httpx.
    - chat_completion(): POST to /v1/messages (Anthropic format) or /v1/chat/completions (OpenAI format)
    - Handle: retries (max 1), timeout (30s), error normalization
    - estimate_tokens(): len(text) // 4
    - response_format="json" adds instruction to prompt
    Write tests/unit/test_llm_client.py (mock httpx with respx)

13. src/services/router_service.py — Rule-based router.
    - RAG signals: "our policy", "handbook", "company", "document", "what does", "according to"
    - SPECIALIST signals: "summarize" → Summarizer, "explain.*policy" → PolicyExplainer
    - Default: DIRECT
    - Raises ValueError if compliance is BLOCKED
    Write tests/unit/test_router.py

14. src/nodes/router.py — RouterNode wrapping RouterService.
    Write tests/unit/test_node_router.py

15. src/services/answer_generator.py — Uses PromptRegistry + LLMClient.
    - generate_direct(): loads direct_answerer prompt
    - generate_grounded(): loads rag_answerer prompt + rag_user_template
    Write tests/unit/test_answer_generator.py (mock LLM)

16. src/nodes/answer_draft.py — AnswerDraftNode.
    - If DIRECT: calls generate_direct()
    - If RAG: calls generate_grounded() with context_blob
    Write tests/unit/test_node_answer_draft.py

17. src/nodes/finalize.py — FinalizeAnswerNode.
    - Formats final answer with citations
    - Runs output compliance scan (Layer 1 only) on answer.draft
    - If blocked content found in output → replace with refusal
    Write tests/unit/test_node_finalize.py

After ALL: pytest tests/unit/ -v && mypy src/ --strict
```

---

## PROMPT 4: Phase 1D — RAG Pipeline

```
Implement Phase 1D (RAG Pipeline) following the implementation order.

READ FIRST:
- .cursorrules
- docs/contracts/interfaces.py (all ingestion + retrieval protocols)
- docs/implementation-order.md (Steps 18-29)
- docs/implementation-specs/07-gap-fill-env-schemas-ci.md (CRITICAL: Sections 4 SQLite schema, 6 Qdrant hybrid search, 7 reranker config, 11 steps 20-23 full specs, 12 BM25 persistence)
- docs/pitfalls.md (P4, P5, P6, P11, P12, P17)
- docs/testing-specs/02-evals-and-fixtures.md (test fixture documents)

IMPLEMENT:

18. src/ingestion/parsers.py — DocumentParser for txt/md/pdf.
    - txt: chardet encoding detection + read
    - md: markdown-it-py extract text, preserve headings in metadata
    - pdf: pdfplumber with per-page error handling (see pitfall P5)
    Write tests/unit/test_parsers.py (use fixture files in tests/fixtures/)
    Create test fixture files: tests/fixtures/sample.txt, sample.md, sample.pdf (simple ones)

19. src/ingestion/chunker.py — Recursive text splitter.
    - Split hierarchy: heading → paragraph → sentence → token limit
    - chunk_size=512, overlap=64 (from config)
    - Token counting: len(text.split()) as approximation, or use tiktoken
    Write tests/unit/test_chunker.py including property tests with Hypothesis

20. src/ingestion/quality_checker.py — PDF extraction quality assessment.
21. src/ingestion/metadata_enricher.py — Adds ChunkMetadata to chunks.
22. src/ingestion/injection_scanner.py — Detects instruction patterns in chunks.
    Write tests/unit/test_injection_scanner.py
23. src/ingestion/index_manager.py — SQLite document tracking.
24. src/services/embedding_provider.py — sentence-transformers wrapper.
    Load model ONCE at init (see pitfall P4).
25. src/ingestion/pipeline.py — Orchestrates full ingestion flow.
26. src/services/retrieval.py — Hybrid retrieval: dense + BM25 + RRF + reranker.
    For MVP: skip reranker (add TODO). Implement dense + BM25 + RRF.
    Write tests/unit/test_retrieval.py (mock Qdrant)
27. src/services/context_assembler.py — Builds <retrieved_context> blob + citation map.
    Write tests/unit/test_context_assembler.py
28. src/nodes/rag_retrieve.py — RAGRetrieveNode.
29. src/nodes/context_assemble.py — ContextAssembleNode.

After ALL: pytest tests/unit/ -v && mypy src/ --strict
```

---

## PROMPT 5: Phase 1E+F — Grounding, Terminal Nodes, Graph Assembly

```
Implement Phase 1E and 1F (Grounding + Terminal Nodes + Graph Assembly).

READ FIRST:
- .cursorrules (especially R13: node name constants)
- docs/contracts/interfaces.py (GroundingCheckerProtocol)
- docs/contracts/state-ownership.md (ownership matrix)
- docs/implementation-order.md (Steps 30-36)
- docs/implementation-specs/07-gap-fill-env-schemas-ci.md (Section 3: node constants — use them!)
- docs/pitfalls.md (P1, P10, P13)

CRITICAL: In builder.py and guards.py, import ALL node names from src/graph/constants.py.
NEVER use string literals like "refusal" — use NODE_REFUSAL from constants.

IMPLEMENT:

30. src/services/grounding_checker.py — Citation validation.
    Uses grounding_checker prompt + LLM. Parses JSON. Threshold: unsupported_ratio > 0.30 → fail.
    Write tests/unit/test_grounding_checker.py (mock LLM)

31. src/nodes/grounding_check.py — GroundingCheckNode.
    - If pass → set grounding_passed=True
    - If fail → increment retry_count, keep grounding_passed=False
    Write tests/unit/test_node_grounding_check.py

32. src/nodes/clarifying.py — AskClarifyingNode.
    Uses clarifying_question template. Sets terminal_reason="clarifying".
    Write tests/unit/test_node_clarifying.py

33. src/nodes/abstain.py — AbstainNode.
    Returns "I don't have enough information..." Sets terminal_reason="abstained".
    Write tests/unit/test_node_abstain.py

34. src/nodes/telemetry_flush.py — TelemetryFlushNode.
    Calls telemetry.flush(state). MUST NOT block.
    Write tests/unit/test_node_telemetry_flush.py

35. src/graph/guards.py — ALL guard functions.
    - is_blocked(state) -> "refusal" | "router"
    - route_mode(state) -> "answer_draft" | "rag_retrieve" | "specialist"
    - retrieval_confidence(state) -> "ask_clarifying" | "context_assemble"
    - grounding_result(state) -> "finalize" | "answer_draft" | "abstain"
    - specialist_needs_grounding(state) -> "grounding_check" | "finalize"
    ALL PURE. NO SIDE EFFECTS. See pitfall P10.
    Write tests/unit/test_guards.py with frozen state fixtures

36. src/graph/builder.py — build_graph(container) function.
    - Register all nodes (create closure wrappers for dependency injection)
    - Wire all edges with guard functions
    - Set entry point to "normalize"
    - Compile and return
    See the pseudo-code in the architecture blueprint Appendix 12.4.
    CRITICAL: node names in add_conditional_edges must EXACTLY match registered names (P13).

Write tests/integration/test_graph_traces.py with:
- test_blocked_path (Normalize→Compliance→Refusal→Telemetry→END)
- test_direct_path (Normalize→Compliance→Router→AnswerDraft→Finalize→Telemetry→END)
- test_rag_path (full RAG with grounding)
- test_low_confidence_path (→AskClarifying)
- test_grounding_failure_path (retry→Abstain)

Use MockLLMClient from conftest.py for deterministic LLM responses.
After ALL: pytest tests/ -v && mypy src/ --strict
```

---

## PROMPT 6: Phase 1G — API Layer + Full Integration

```
Implement Phase 1G (API Layer) and verify full system integration.

READ FIRST:
- .cursorrules
- docs/contracts/interfaces.py (API schemas at bottom)
- docs/implementation-specs/06-dependency-injection.md (ServiceContainer, main.py setup)
- docs/implementation-specs/07-gap-fill-env-schemas-ci.md (Section 5: EXACT startup sequence with structlog config, Qdrant collection setup, lifespan handler)
- docs/pitfalls.md (P9 — structlog config, P14 — async/sync)

IMPORTANT: The startup sequence in gap-fill doc Section 5 is EXACT. Copy the lifespan handler.
IMPORTANT: Use ensure_qdrant_collection() from gap-fill doc Section 5 for Qdrant setup.

IMPLEMENT:

37. src/dependencies.py — ServiceContainer class (see dependency injection spec).

38. src/main.py — FastAPI application:
    - Configure structlog ONCE at startup (see pitfall P9)
    - Create ServiceContainer in lifespan handler
    - Build graph with container
    - POST /query endpoint (use SYNC, not async — see pitfall P14)
    - GET /health endpoint
    - Request/Response Pydantic models (QueryRequest, QueryResponse)
    - Error handling middleware
    - Request ID generation (uuid4)

Write tests/integration/test_api.py using FastAPI TestClient:
- test_health_check
- test_direct_query_success
- test_blocked_query_returns_refusal
- test_malformed_request_returns_422

After ALL: 
- pytest tests/ -v
- mypy src/ --strict
- Run: make docker-up (start Qdrant)
- Run: make ingest (with test documents in data/test_documents/)
- Manual smoke test: curl POST /query with test questions

System is now MVP-complete.
```

---

## Usage Notes

1. **Copy .cursorrules to the project root first** — Cursor reads this automatically.
2. **Copy all docs/ files to the repo** — Cursor needs to reference them.
3. **Execute prompts ONE AT A TIME** — wait for completion, verify tests pass, then proceed.
4. **If Cursor makes a mistake:** reference the specific doc file and say "This violates the contract in docs/contracts/interfaces.py" or "See pitfall P7 in docs/pitfalls.md".
5. **Never skip testing** — if tests fail, fix before proceeding. This is the entire point of EDD.
