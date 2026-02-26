# State Ownership Matrix

## Purpose
Every field in `GraphState` has exactly ONE owner node that writes to it.
Nodes MUST NOT write to fields they don't own.
Nodes return PARTIAL dicts with only their owned fields.

## Ownership Table

| State Field | Owner Node | Initialized By | Read By |
|---|---|---|---|
| `request_id` | API layer | API Gateway | ALL nodes (for telemetry) |
| `user_query_raw` | API layer | API Gateway | NormalizeInputNode |
| `user_query_normalized` | NormalizeInputNode | NormalizeInputNode | ComplianceGateNode, RouterNode, RAGRetrieveNode, AnswerDraftNode, AskClarifyingNode |
| `language_detected` | NormalizeInputNode | NormalizeInputNode | ComplianceGateNode |
| `compliance` | ComplianceGateNode | ComplianceGateNode | RouterNode (reads decision), RefusalNode (reads categories), FinalizeAnswerNode (output scan) |
| `route` | RouterNode | RouterNode | Graph guards, AnswerDraftNode, RAGRetrieveNode, SpecialistAgentNode |
| `rag.query` | RAGRetrieveNode | RAGRetrieveNode | (internal to RAG pipeline) |
| `rag.filters` | RAGRetrieveNode | RAGRetrieveNode | (internal to RAG pipeline) |
| `rag.retrieved_chunks` | RAGRetrieveNode | RAGRetrieveNode | ContextAssembleNode, GroundingCheckNode |
| `rag.retrieval_scores` | RAGRetrieveNode | RAGRetrieveNode | Graph guards (low confidence check) |
| `rag.context_blob` | ContextAssembleNode | ContextAssembleNode | AnswerDraftNode |
| `rag.citations` | ContextAssembleNode | ContextAssembleNode | GroundingCheckNode, FinalizeAnswerNode |
| `agent_calls` | Any agent node | AnswerDraftNode / SpecialistAgentNode | TelemetryFlushNode |
| `answer.draft` | AnswerDraftNode | AnswerDraftNode | GroundingCheckNode |
| `answer.final` | FinalizeAnswerNode / RefusalNode / AskClarifyingNode / AbstainNode | Terminal node | API layer (response) |
| `answer.safety_notes` | GroundingCheckNode | GroundingCheckNode | FinalizeAnswerNode |
| `answer.citations` | FinalizeAnswerNode | FinalizeAnswerNode | API layer (response) |
| `answer.grounding_passed` | GroundingCheckNode | GroundingCheckNode | Graph guards |
| `telemetry.timings` | ALL nodes | Each node adds its timing | TelemetryFlushNode |
| `telemetry.token_usage_est` | AnswerDraftNode / GroundingCheckNode | First LLM call | TelemetryFlushNode |
| `telemetry.cost_est` | TelemetryFlushNode | TelemetryFlushNode | API layer |
| `telemetry.errors` | ANY node on failure | First failure | TelemetryFlushNode |
| `current_node` | ALL nodes | Each node on entry | Telemetry |
| `retry_count` | GroundingCheckNode | Initialized to 0 | Graph guards |
| `terminal_reason` | Terminal nodes | Terminal node | API layer |

## Special Rules

### Append-Only Fields
These fields are APPENDED to, not overwritten:
- `agent_calls`: Each agent call is appended to the list
- `telemetry.timings`: Each node adds its own timing entry
- `telemetry.errors`: Error entries are appended
- `answer.safety_notes`: Notes are appended

### Handling Append in LangGraph
LangGraph merges dicts by default (overwrites). For list fields that need appending,
use the `add_messages`-style reducer pattern or handle it in the node:

```python
# In the node function, read existing list and append:
def my_node(state: GraphState) -> dict:
    existing_errors = state.get("telemetry", {}).get("errors", [])
    new_error = {"node": "my_node", "error": "something broke"}
    return {
        "telemetry": {
            **state.get("telemetry", {}),
            "errors": existing_errors + [new_error]
        }
    }
```

### Alternatively: Use Annotated reducers with LangGraph
```python
from typing import Annotated
from langgraph.graph import add_messages
import operator

class GraphState(TypedDict):
    agent_calls: Annotated[list[AgentCall], operator.add]  # auto-append
    # ... other fields use default (overwrite) merge
```

**DECISION: Use `Annotated[list, operator.add]` for `agent_calls` and `telemetry.errors`.
For `telemetry.timings`, use dict merge (each node adds a unique key).**

## Initial State Factory

When the API layer creates the initial state, use this factory:

```python
def create_initial_state(request_id: str, user_query: str) -> GraphState:
    return GraphState(
        request_id=request_id,
        user_query_raw=user_query,
        user_query_normalized="",
        language_detected="",
        compliance=ComplianceResult(
            decision="ALLOWED", categories=[], confidence=0.0,
            rationale="", matched_signals=[]
        ),
        route=RouteDecision(mode="DIRECT", reason="", specialist_name=None),
        rag=RAGState(
            query="", filters={}, retrieved_chunks=[],
            retrieval_scores=[], context_blob="", citations=[]
        ),
        agent_calls=[],
        answer=AnswerState(
            draft="", final="", safety_notes=[],
            citations=[], grounding_passed=False
        ),
        telemetry=TelemetryState(
            timings={}, token_usage_est={"prompt_tokens": 0, "completion_tokens": 0},
            cost_est=0.0, errors=[]
        ),
        current_node="",
        retry_count=0,
        terminal_reason="completed"
    )
```
