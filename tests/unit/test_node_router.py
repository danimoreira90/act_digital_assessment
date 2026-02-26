"""Unit tests for RouterNode."""
import pytest

from src.graph.constants import NODE_ROUTER
from src.nodes.router import router
from src.services.router_service import RouterService
from src.services.telemetry_client import TelemetryClient
from tests.conftest import make_compliance, make_state


def test_router_sets_route_and_node() -> None:
    """Node calls RouterService and writes route, current_node, telemetry."""
    state = make_state(
        user_query_normalized="What does the handbook say about leave?",
        compliance=make_compliance(decision="ALLOWED"),
    )
    svc = RouterService()
    telemetry = TelemetryClient.get()
    out = router(state, svc, telemetry)
    assert out["route"]["mode"] == "RAG"
    assert out["current_node"] == NODE_ROUTER
    assert NODE_ROUTER in out["telemetry"]["timings"]


def test_router_direct_for_general_query() -> None:
    """General query yields DIRECT route."""
    state = make_state(
        user_query_normalized="What is the capital of France?",
        compliance=make_compliance(decision="ALLOWED"),
    )
    out = router(state, RouterService(), TelemetryClient.get())
    assert out["route"]["mode"] == "DIRECT"
