"""LLM-based grounding checker. Uses grounding_checker prompt; parses JSON. unsupported_ratio > 0.30 → fail."""
from __future__ import annotations

import json
import re
from typing import Any

from src.config import Settings
from src.graph.state import CitationEntry, RetrievedChunk


def _extract_json(text: str) -> dict[str, Any] | None:
    """Extract first JSON object from LLM response. Handles markdown code blocks."""
    text = (text or "").strip()
    # Strip optional markdown code block
    if "```json" in text:
        start = text.find("```json") + 7
        end = text.find("```", start)
        if end != -1:
            text = text[start:end]
    elif "```" in text:
        start = text.find("```") + 3
        end = text.find("```", start)
        if end != -1:
            text = text[start:end]
    # Find first { ... }
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except (json.JSONDecodeError, ValueError):
        return None


def _build_user_message_from_context(
    draft_answer: str,
    context_blob: str,
) -> str:
    """Build user message: CONTEXT + ANSWER TO CHECK. LLM checks claims against the provided context only."""
    return f"""CONTEXT:
{context_blob or "(no context provided)"}

ANSWER TO CHECK:
{draft_answer or "(empty)"}

Check each claim in the ANSWER against the CONTEXT. For each claim, determine if it is SUPPORTED (the context contains this information) or UNSUPPORTED (the context does not contain this information)."""


def _build_user_message(
    draft_answer: str,
    retrieved_chunks: list[RetrievedChunk],
    citation_map: list[CitationEntry],
) -> str:
    """Build user message for grounding_checker: answer + sources (legacy)."""
    parts = ["Answer to verify:\n", draft_answer, "\n\nSource chunks:\n"]
    for i, c in enumerate(retrieved_chunks):
        ref = i + 1
        parts.append(f"[{ref}] {c.get('source_path', '')} #{c.get('chunk_id', '')}\n")
        parts.append((c.get("text") or "")[:2000])
        parts.append("\n\n")
    parts.append("\nCitation map (ref_num -> chunk): ")
    parts.append(json.dumps([{"ref_num": e.get("ref_num"), "chunk_id": e.get("chunk_id")} for e in citation_map]))
    return "".join(parts)


class GroundingChecker:
    """Validates answer claims against cited chunks via LLM. Implements GroundingCheckerProtocol."""

    def __init__(
        self,
        llm_client: Any,
        prompt_registry: Any,
        settings: Settings | None = None,
    ) -> None:
        self._llm = llm_client
        self._prompts = prompt_registry
        self._settings = settings or Settings()
        self._threshold = float(self._settings.GROUNDING_UNSUPPORTED_RATIO_THRESHOLD)

    def check_grounding(
        self,
        draft_answer: str,
        context_blob: str,
    ) -> tuple[bool, list[str], float]:
        """Validate grounding using CONTEXT + ANSWER. Returns (passed, safety_notes, unsupported_ratio)."""
        system_prompt = self._prompts.get("grounding_checker")
        user_message = _build_user_message_from_context(draft_answer, context_blob)
        try:
            raw = self._llm.chat_completion(
                system_prompt,
                user_message,
                temperature=0.0,
                max_tokens=2048,
                response_format="json",
            )
        except Exception:
            return False, ["Grounding check failed (LLM error)."], 1.0

        data = _extract_json(raw)
        if not data or not isinstance(data, dict):
            return False, ["Grounding check failed (invalid JSON)."], 1.0

        unsupported_ratio = float(data.get("unsupported_ratio", 1.0))
        if not (0 <= unsupported_ratio <= 1):
            unsupported_ratio = min(1.0, max(0.0, unsupported_ratio))

        claims = data.get("claims") or []
        safety_notes: list[str] = []
        for c in claims:
            if isinstance(c, dict) and c.get("verdict") in ("UNSUPPORTED", "UNCITED", "FABRICATED"):
                text = c.get("text") or ""
                if text:
                    safety_notes.append(f"Unsupported claim: {text[:200]}")

        passed = unsupported_ratio <= self._threshold
        return passed, safety_notes, unsupported_ratio

    def check(
        self,
        draft_answer: str,
        retrieved_chunks: list[RetrievedChunk],
        citation_map: list[CitationEntry],
    ) -> tuple[bool, list[str], float]:
        """Legacy: build context from chunks and run check_grounding."""
        context_parts = []
        for c in retrieved_chunks:
            context_parts.append((c.get("text") or "")[:2000])
        context_blob = "\n\n".join(context_parts)
        return self.check_grounding(draft_answer, context_blob)
