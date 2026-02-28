"""Parsers: txt (chardet), md (markdown-it-py), pdf (pdfplumber). DocumentParserProtocol."""

from pathlib import Path
from typing import Any

import chardet
import pdfplumber

from src.exceptions import DocumentParseError


class DocumentParser:
    """Parses txt, md, pdf. Encoding detection for txt. Graceful PDF per-page (P5)."""

    def parse(self, file_path: str) -> tuple[str, dict[str, Any]]:
        """Parse document. Returns (extracted_text, metadata). Raises DocumentParseError."""
        path = Path(file_path)
        suffix = path.suffix.lower()
        if suffix not in (".txt", ".md", ".markdown", ".pdf"):
            raise DocumentParseError(f"Unsupported format: {suffix}")
        if not path.exists():
            raise DocumentParseError(f"File not found: {file_path}")
        if suffix == ".txt":
            return self._parse_txt(path)
        if suffix in (".md", ".markdown"):
            return self._parse_md(path)
        if suffix == ".pdf":
            return self._parse_pdf(path)
        raise DocumentParseError(f"Unsupported format: {suffix}")

    def _parse_txt(self, path: Path) -> tuple[str, dict[str, Any]]:
        """Detect encoding with chardet, read file."""
        try:
            raw = path.read_bytes()
            detected = chardet.detect(raw)
            encoding = detected.get("encoding") or "utf-8"
            if encoding.upper() in ("ISO-8859-1", "ISO-8859-2"):
                encoding = "cp1252" if encoding.upper() == "ISO-8859-1" else encoding
            text = raw.decode(encoding, errors="replace")
            return text.strip(), {"format": "txt", "encoding": encoding, "page_count": 1}
        except Exception as e:
            raise DocumentParseError(f"TXT parse failed: {e}") from e

    def _parse_md(self, path: Path) -> tuple[str, dict[str, Any]]:
        """Return raw markdown so the chunker can split by ## headings and paragraphs."""
        try:
            content = path.read_text(encoding="utf-8", errors="replace").strip()
            if not content:
                return "", {"format": "md", "page_count": 1}
            return content, {"format": "md", "page_count": 1}
        except Exception as e:
            raise DocumentParseError(f"MD parse failed: {e}") from e

    def _parse_pdf(self, path: Path) -> tuple[str, dict[str, Any]]:
        """Extract text page by page; try/except per page (P5)."""
        try:
            with pdfplumber.open(path) as pdf:
                pages_text = []
                for _i, page in enumerate(pdf.pages):
                    try:
                        t = page.extract_text()
                        if t:
                            pages_text.append(t)
                    except Exception:
                        pass
                text = "\n\n".join(pages_text).strip()
                page_count = len(pdf.pages)
                return text, {"format": "pdf", "page_count": page_count}
        except Exception as e:
            raise DocumentParseError(f"PDF parse failed: {e}") from e
