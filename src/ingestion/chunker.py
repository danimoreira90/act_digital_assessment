"""Recursive chunker: heading → paragraph → sentence → token limit. ChunkerProtocol."""

import re
from typing import Any


def _token_count(text: str) -> int:
    """Approximate token count as len(text.split())."""
    return len(text.split())


def _split_by_heading(text: str) -> list[str]:
    """Split on ## or ### headings (markdown-style)."""
    parts = re.split(r"\n(?=#{1,6}\s)", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _split_by_paragraph(block: str) -> list[str]:
    """Split on double newline."""
    return [p.strip() for p in block.split("\n\n") if p.strip()]


def _split_by_sentence(block: str) -> list[str]:
    """Split on sentence boundaries."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", block) if s.strip()]


def _split_to_token_limit(block: str, max_tokens: int, overlap: int = 0) -> list[str]:
    """Split so each piece <= max_tokens; step = max_tokens - overlap."""
    words = block.split()
    out = []
    step = max(1, max_tokens - overlap)
    for i in range(0, len(words), step):
        chunk = " ".join(words[i : i + max_tokens])
        if chunk:
            out.append(chunk)
    return out


class TextChunker:
    """Recursive: heading → paragraph → sentence → token limit. Default 512/64."""

    def __init__(self, chunk_size: int = 512, overlap: int = 64) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.tolerance = 10

    def chunk(self, text: str, metadata: dict[str, Any]) -> list[dict[str, Any]]:
        """Split text into chunks. Returns list of {"text": str, "metadata": dict}."""
        if not text or not text.strip():
            return []
        chunks: list[dict[str, Any]] = []
        # Level 1: by heading
        blocks = _split_by_heading(text)
        for block in blocks:
            self._chunk_recursive(block, metadata, chunks, depth="paragraph")
        if not chunks:
            self._chunk_recursive(text.strip(), metadata, chunks, depth="paragraph")
        return chunks

    def _chunk_recursive(
        self,
        block: str,
        meta: dict[str, Any],
        chunks: list[dict[str, Any]],
        depth: str,
    ) -> None:
        if _token_count(block) <= self.chunk_size + self.tolerance:
            m = {**meta, "heading": _first_line(block) or None}
            chunks.append({"text": block, "metadata": m})
            return
        if depth == "paragraph":
            parts = _split_by_paragraph(block)
            if len(parts) == 1:
                self._chunk_recursive(block, meta, chunks, "sentence")
                return
            for p in parts:
                self._chunk_recursive(p, meta, chunks, "sentence")
            return
        if depth == "sentence":
            parts = _split_by_sentence(block)
            if len(parts) == 1:
                for sub in _split_to_token_limit(block, self.chunk_size, self.overlap):
                    chunks.append({"text": sub, "metadata": {**meta}})
                return
            current: list[str] = []
            current_tokens = 0
            for sent in parts:
                n = _token_count(sent)
                if current_tokens + n > self.chunk_size + self.tolerance and current:
                    chunks.append({"text": " ".join(current), "metadata": {**meta}})
                    start_overlap = max(0, len(current) - self.overlap)
                    current = current[start_overlap:]
                    current_tokens = sum(_token_count(s) for s in current)
                current.append(sent)
                current_tokens += n
            if current:
                chunks.append({"text": " ".join(current), "metadata": {**meta}})
            return
        for sub in _split_to_token_limit(block, self.chunk_size, self.overlap):
            chunks.append({"text": sub, "metadata": {**meta}})


def _first_line(block: str) -> str:
    return block.split("\n")[0].strip() if block else ""
