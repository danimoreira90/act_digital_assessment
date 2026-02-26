"""Structured logging and telemetry. Does not configure structlog (done in main.py)."""
import contextlib
import time
from typing import Any

import structlog

logger = structlog.get_logger()


class TelemetryClient:
    """Simple structured logging wrapper. Implements TelemetryClientProtocol."""

    _instance: "TelemetryClient | None" = None

    @classmethod
    def get(cls) -> "TelemetryClient":
        """Return singleton instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def start_span(self, node_name: str, request_id: str) -> dict[str, Any]:
        """Start a timing span. Returns an opaque span object."""
        return {"node": node_name, "request_id": request_id, "start": time.time()}

    def end_span(
        self, span: dict[str, Any], status: str, error: str | None = None
    ) -> None:
        """End a span and record status. Never raises."""
        try:
            duration = (time.time() - span["start"]) * 1000
            logger.info(
                "span_completed",
                node=span["node"],
                request_id=span["request_id"],
                duration_ms=round(duration, 2),
                status=status,
                error=error,
            )
        except Exception:
            pass  # telemetry NEVER blocks

    def flush(self, state: Any) -> None:
        """Emit complete trace record for the request. Never raises."""
        try:
            telemetry = state.get("telemetry", {}) if isinstance(state, dict) else {}
            timings = telemetry.get("timings", {})
            logger.info(
                "request_trace",
                request_id=state.get("request_id") if isinstance(state, dict) else None,
                timings=timings,
                terminal_reason=state.get("terminal_reason") if isinstance(state, dict) else None,
            )
        except Exception:
            pass

    def emit_metric(self, name: str, value: float, tags: dict) -> None:
        """Emit a single metric. Never raises."""
        with contextlib.suppress(Exception):
            logger.info("metric", name=name, value=value, **tags)
