"""FastAPI application entry point. Configure structlog ONCE here (P9)."""

from __future__ import annotations

import traceback
import uuid
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

import structlog
from fastapi import FastAPI
from pydantic import BaseModel, Field

from src.config import Settings
from src.dependencies import ServiceContainer
from src.graph.builder import build_graph
from src.graph.state import create_initial_state

# P9: Configure structlog ONCE at startup. Never configure it anywhere else.
structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.PrintLoggerFactory(),
)

logger = structlog.get_logger()


class QueryRequest(BaseModel):
    """Request body for POST /query."""

    question: str = Field(min_length=1, max_length=2000)


class QueryResponse(BaseModel):
    """Response for POST /query."""

    request_id: str
    answer: str
    citations: list[dict[str, Any]] = []
    route_mode: str
    terminal_reason: str
    safety_notes: list[str] = []


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create container and compiled graph once at startup."""
    container = ServiceContainer(Settings())
    graph = build_graph(container)
    app.state.graph = graph
    app.state.container = container
    yield


app = FastAPI(title="Multi-Agent Assistant", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, Any]:
    """Health check."""
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse)
def query_endpoint(request: QueryRequest) -> QueryResponse:
    """Process a single question. Sync endpoint (P14) — graph.invoke is blocking."""
    request_id = str(uuid.uuid4())
    initial_state = create_initial_state(request_id, request.question)
    try:
        result = app.state.graph.invoke(initial_state)
    except Exception as e:
        logger.error(
            "query_failed",
            request_id=request_id,
            error=str(e),
            traceback=traceback.format_exc(),
        )
        return QueryResponse(
            request_id=request_id,
            answer="I encountered an error processing your request.",
            citations=[],
            route_mode="DIRECT",
            terminal_reason="error",
            safety_notes=[],
        )
    answer = cast("dict[str, Any]", result.get("answer") or {})
    route = cast("dict[str, Any]", result.get("route") or {})
    return QueryResponse(
        request_id=request_id,
        answer=answer.get("final", ""),
        citations=answer.get("citations", []),
        route_mode=route.get("mode", "DIRECT"),
        terminal_reason=result.get("terminal_reason", "completed"),
        safety_notes=answer.get("safety_notes", []),
    )
