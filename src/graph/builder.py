"""LangGraph graph construction. build_graph(container) with closure wrappers and guards."""

from typing import Any

from langgraph.graph import END, START, StateGraph

from src.graph.constants import (
    NODE_ABSTAIN,
    NODE_ANSWER_DRAFT,
    NODE_ASK_CLARIFYING,
    NODE_COMPLIANCE,
    NODE_CONTEXT_ASSEMBLE,
    NODE_FINALIZE,
    NODE_GROUNDING_CHECK,
    NODE_NORMALIZE,
    NODE_RAG_RETRIEVE,
    NODE_REFUSAL,
    NODE_ROUTER,
    NODE_SPECIALIST,
    NODE_TELEMETRY,
)
from src.graph.guards import (
    after_answer_draft,
    grounding_result,
    is_blocked,
    retrieval_confidence,
    route_mode,
)
from src.graph.state import GraphState
from src.nodes.abstain import abstain
from src.nodes.answer_draft import answer_draft
from src.nodes.clarifying import ask_clarifying
from src.nodes.compliance import compliance_gate
from src.nodes.context_assemble import context_assemble
from src.nodes.finalize import finalize
from src.nodes.grounding_check import grounding_check
from src.nodes.normalize import normalize_input
from src.nodes.rag_retrieve import rag_retrieve
from src.nodes.refusal import refusal_node
from src.nodes.router import router
from src.nodes.specialist import specialist
from src.nodes.telemetry_flush import telemetry_flush


def build_graph(container: Any) -> Any:
    """Build LangGraph; inject services from container into node wrappers. Entry: NODE_NORMALIZE."""

    def get(key: str) -> Any:
        if hasattr(container, "get"):
            return container.get(key)
        return getattr(container, key, None)

    # Closure wrappers: inject services from container
    def normalize_wrapper(state: GraphState) -> dict[str, Any]:
        return normalize_input(state, get("normalizer"), get("telemetry"))

    def compliance_wrapper(state: GraphState) -> dict[str, Any]:
        return compliance_gate(state, get("compliance_classifier"), get("telemetry"))

    def refusal_wrapper(state: GraphState) -> dict[str, Any]:
        return refusal_node(state, get("refusal_generator"), get("telemetry"))

    def router_wrapper(state: GraphState) -> dict[str, Any]:
        return router(state, get("router_service"), get("telemetry"))

    def rag_retrieve_wrapper(state: GraphState) -> dict[str, Any]:
        return rag_retrieve(state, get("retrieval"), get("telemetry"))

    def context_assemble_wrapper(state: GraphState) -> dict[str, Any]:
        return context_assemble(state, get("telemetry"))

    def answer_draft_wrapper(state: GraphState) -> dict[str, Any]:
        return answer_draft(
            state, get("answer_generator"), get("prompt_registry"), get("telemetry")
        )

    def grounding_check_wrapper(state: GraphState) -> dict[str, Any]:
        return grounding_check(state, get("grounding_checker"), get("telemetry"))

    def finalize_wrapper(state: GraphState) -> dict[str, Any]:
        return finalize(
            state,
            get("compliance_classifier"),
            get("refusal_generator"),
            get("telemetry"),
        )

    def ask_clarifying_wrapper(state: GraphState) -> dict[str, Any]:
        return ask_clarifying(state, get("prompt_registry"), get("telemetry"))

    def abstain_wrapper(state: GraphState) -> dict[str, Any]:
        return abstain(state, get("telemetry"))

    def specialist_wrapper(state: GraphState) -> dict[str, Any]:
        return specialist(state, get("answer_generator"), get("prompt_registry"), get("telemetry"))

    def telemetry_wrapper(state: GraphState) -> dict[str, Any]:
        return telemetry_flush(state, get("telemetry"))

    graph = StateGraph(GraphState)

    graph.add_node(NODE_NORMALIZE, normalize_wrapper)
    graph.add_node(NODE_COMPLIANCE, compliance_wrapper)
    graph.add_node(NODE_REFUSAL, refusal_wrapper)
    graph.add_node(NODE_ROUTER, router_wrapper)
    graph.add_node(NODE_RAG_RETRIEVE, rag_retrieve_wrapper)
    graph.add_node(NODE_CONTEXT_ASSEMBLE, context_assemble_wrapper)
    graph.add_node(NODE_ANSWER_DRAFT, answer_draft_wrapper)
    graph.add_node(NODE_GROUNDING_CHECK, grounding_check_wrapper)
    graph.add_node(NODE_FINALIZE, finalize_wrapper)
    graph.add_node(NODE_ASK_CLARIFYING, ask_clarifying_wrapper)
    graph.add_node(NODE_ABSTAIN, abstain_wrapper)
    graph.add_node(NODE_SPECIALIST, specialist_wrapper)
    graph.add_node(NODE_TELEMETRY, telemetry_wrapper)

    graph.add_edge(START, NODE_NORMALIZE)
    graph.add_edge(NODE_NORMALIZE, NODE_COMPLIANCE)
    graph.add_conditional_edges(NODE_COMPLIANCE, is_blocked)
    graph.add_conditional_edges(NODE_ROUTER, route_mode)
    graph.add_conditional_edges(NODE_RAG_RETRIEVE, retrieval_confidence)
    graph.add_edge(NODE_CONTEXT_ASSEMBLE, NODE_ANSWER_DRAFT)
    graph.add_conditional_edges(NODE_ANSWER_DRAFT, after_answer_draft)
    graph.add_conditional_edges(NODE_GROUNDING_CHECK, grounding_result)
    graph.add_edge(NODE_SPECIALIST, NODE_FINALIZE)

    graph.add_edge(NODE_REFUSAL, NODE_TELEMETRY)
    graph.add_edge(NODE_FINALIZE, NODE_TELEMETRY)
    graph.add_edge(NODE_ASK_CLARIFYING, NODE_TELEMETRY)
    graph.add_edge(NODE_ABSTAIN, NODE_TELEMETRY)
    graph.add_edge(NODE_TELEMETRY, END)

    return graph.compile()
