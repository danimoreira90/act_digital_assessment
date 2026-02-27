"""Builds context blob and citation map. Respects max_tokens. ContextAssemblerProtocol."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.graph.state import CitationEntry, RetrievedChunk


def _approx_tokens(text: str) -> int:
    return len(text) // 4


def assemble(
    chunks: list[RetrievedChunk],
    max_tokens: int = 3000,
) -> tuple[str, list[CitationEntry]]:
    """Build context blob with [1], [2] refs and citation map. Returns ("", []) for empty chunks."""
    if not chunks:
        return "", []
    lines = ["<retrieved_context>"]
    citations: list[CitationEntry] = []
    used = 0
    for i, c in enumerate(chunks):
        ref_num = i + 1
        path = c.get("source_path", "")
        page = c.get("page")
        heading = c.get("heading") or ""
        text = c.get("text", "")
        line = f"[{ref_num}] Source: {path}, Page: {page}, Section: {heading}\n{text}"
        need = _approx_tokens(line) + 2
        if used + need > max_tokens:
            break
        lines.append(line)
        used += need
        citations.append(
            {
                "ref_num": ref_num,
                "chunk_id": c.get("chunk_id", ""),
                "source_path": path,
                "page": page,
                "heading": heading,
                "score": c.get("score", 0.0),
            }
        )
    lines.append("</retrieved_context>")
    blob = "\n\n".join(lines)
    return blob, citations


class ContextAssembler:
    """Assemble chunks into prompt-ready blob and citation map."""

    def assemble(
        self,
        chunks: list[RetrievedChunk],
        max_tokens: int = 3000,
    ) -> tuple[str, list[CitationEntry]]:
        """Build context blob and citation map."""
        return assemble(chunks, max_tokens=max_tokens)
