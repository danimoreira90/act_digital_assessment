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
    NODE_NORMALIZE,
    NODE_COMPLIANCE,
    NODE_REFUSAL,
    NODE_ROUTER,
    NODE_RAG_RETRIEVE,
    NODE_CONTEXT_ASSEMBLE,
    NODE_ANSWER_DRAFT,
    NODE_GROUNDING_CHECK,
    NODE_SPECIALIST,
    NODE_FINALIZE,
    NODE_ASK_CLARIFYING,
    NODE_ABSTAIN,
    NODE_TELEMETRY,
]
