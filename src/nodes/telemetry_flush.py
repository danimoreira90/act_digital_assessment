"""TelemetryFlushNode: emits complete telemetry record. Never blocks."""

from typing import Any

from src.graph.constants import NODE_TELEMETRY
from src.graph.state import GraphState


def telemetry_flush(
    state: GraphState,
    telemetry: Any,
) -> dict[str, Any]:
    """Calls telemetry.flush(state). Writes: current_node. Never blocks (flush is best-effort)."""
    telemetry.flush(state)
    return {
        "current_node": NODE_TELEMETRY,
    }
