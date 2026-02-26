"""Adds ChunkMetadata to raw chunks. Section 11."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.ingestion.injection_scanner import InjectionScanner

PII_PATTERNS = {
    "email": re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"),
    "phone": re.compile(r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
}

POLICY_TAG_KEYWORDS: dict[str, list[str]] = {
    "hr": ["employee", "staff", "hire", "onboard", "performance", "review"],
    "benefits": ["health", "insurance", "dental", "vision", "401k", "retirement"],
    "leave": ["vacation", "sick", "pto", "leave", "absence", "holiday"],
    "compliance": ["policy", "regulation", "requirement", "mandatory"],
    "finance": ["budget", "expense", "revenue", "profit", "cost"],
}


class MetadataEnricher:
    """Adds chunk_id, char_count, token_count, section_path, pii_flag, policy_tags."""

    def enrich(
        self,
        raw_chunks: list[dict],
        doc_id: str,
        source_path: str,
        source_format: str,
        doc_hash: str,
        quality_flag: str,
        injection_scanner: Any,
    ) -> list[dict]:
        """Return list of {text, metadata: ChunkMetadata}."""
        result = []
        total = len(raw_chunks)
        section_path_parts: list[str] = []
        for i, raw in enumerate(raw_chunks):
            text = raw.get("text", "") or ""
            heading = raw.get("metadata", {}).get("heading") or raw.get("heading")
            if heading:
                section_path_parts = [heading]
            section_path = " > ".join(section_path_parts) if section_path_parts else ""
            chunk_id = f"{doc_id}#c{i}"
            char_count = len(text)
            token_count = len(text.split())
            pii_flag = any(p.search(text) for p in PII_PATTERNS.values())
            policy_tags = []
            low = text.lower()
            for tag, keywords in POLICY_TAG_KEYWORDS.items():
                if any(kw in low for kw in keywords):
                    policy_tags.append(tag)
            injection_risk = injection_scanner.scan(text)
            created_at = datetime.now(timezone.utc).isoformat()
            metadata: dict = {
                "doc_id": doc_id,
                "chunk_id": chunk_id,
                "source_path": source_path,
                "source_format": source_format,
                "page": raw.get("metadata", {}).get("page") or raw.get("page"),
                "heading": heading,
                "section_path": section_path,
                "created_at": created_at,
                "doc_hash": doc_hash,
                "chunk_index": i,
                "total_chunks": total,
                "char_count": char_count,
                "token_count": token_count,
                "pii_flag": pii_flag,
                "policy_tags": policy_tags,
                "quality_flag": quality_flag if quality_flag in ("good", "marginal") else "good",
                "injection_risk": injection_risk,
            }
            result.append({"text": text, "metadata": metadata})
        return result
