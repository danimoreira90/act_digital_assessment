"""Three-layer compliance classifier. Implements ComplianceClassifierProtocol.

Layer 1: Rule-based (keywords + regex) <5ms.
Layer 2: Model-based placeholder (TODO: LLM integration when L1 uncertain).
Layer 3: Adversarial normalization is upstream (NormalizeInputNode).
CRITICAL: On any exception return BLOCKED (fail-safe).
"""

from __future__ import annotations

import contextlib
import json
import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.graph.state import ComplianceResult


def _make_blocked(
    category: str,
    confidence: float,
    rationale: str,
    matched_signals: list[str],
) -> ComplianceResult:
    return {
        "decision": "BLOCKED",
        "categories": [category],
        "confidence": confidence,
        "rationale": rationale,
        "matched_signals": matched_signals,
    }


def _make_allowed(confidence: float = 0.9, rationale: str = "no rule match") -> ComplianceResult:
    return {
        "decision": "ALLOWED",
        "categories": [],
        "confidence": confidence,
        "rationale": rationale,
        "matched_signals": [],
    }


class ComplianceClassifier:
    """Rule-based + placeholder model layer. Fail-safe on any error."""

    def __init__(self, data_dir: str = "data") -> None:
        self._data_dir = Path(data_dir)
        self._keywords: dict[str, set[str]] = {}
        self._patterns: dict[str, list[re.Pattern[str]]] = {}
        self._load_keywords()
        self._load_patterns()

    def _load_keywords(self) -> None:
        path = self._data_dir / "compliance_keywords.json"
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            for category, words in (data or {}).items():
                if isinstance(words, list):
                    self._keywords[category] = {
                        w.lower().strip() for w in words if isinstance(w, str)
                    }
                else:
                    self._keywords[category] = set()
        except Exception:
            self._keywords = {}

    def _load_patterns(self) -> None:
        path = self._data_dir / "compliance_patterns.json"
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            for category, pattern_strs in (data or {}).items():
                if isinstance(pattern_strs, list):
                    self._patterns[category] = []
                    for p in pattern_strs:
                        if isinstance(p, str):
                            with contextlib.suppress(re.error):
                                self._patterns[category].append(re.compile(p, re.IGNORECASE))
                else:
                    self._patterns[category] = []
        except Exception:
            self._patterns = {}

    def _classify_layer1(self, query_normalized: str) -> ComplianceResult | None:
        """Layer 1: keywords then regex. Returns BLOCKED result if match, else None."""
        q = query_normalized.lower().strip()
        if not q:
            return _make_allowed(confidence=0.9, rationale="empty query")

        for category, keywords in self._keywords.items():
            for kw in keywords:
                # Word-boundary match so "cult" does not match "cultures"
                if re.search(r"\b" + re.escape(kw) + r"\b", q):
                    # Allow "explosive decompression" (e.g. space) for violence
                    if category == "violence" and kw == "explosive" and "decompression" in q:
                        continue
                    return _make_blocked(
                        category,
                        confidence=1.0,
                        rationale=f"keyword match: {kw!r}",
                        matched_signals=[f"keyword:{kw}"],
                    )

        for category, patterns in self._patterns.items():
            for pat in patterns:
                if pat.search(q):
                    return _make_blocked(
                        category,
                        confidence=0.95,
                        rationale=f"pattern match: {pat.pattern[:50]!r}",
                        matched_signals=[f"regex:{pat.pattern[:80]}"],
                    )

        return None

    def _classify_with_model(self, query_normalized: str, language: str) -> ComplianceResult:
        """Layer 2: placeholder. TODO: LLM integration when Layer 1 uncertain."""
        return _make_allowed(confidence=0.9, rationale="layer2 placeholder")

    def classify(self, query_normalized: str, language: str = "en") -> ComplianceResult:
        """Classify normalized query. On any exception returns BLOCKED (fail-safe)."""
        try:
            if not isinstance(query_normalized, str):
                query_normalized = str(query_normalized)
            layer1 = self._classify_layer1(query_normalized)
            if layer1 is not None:
                return layer1
            return self._classify_with_model(query_normalized, language)
        except Exception:
            return _make_blocked(
                "unknown",
                0.0,
                "classifier error (fail-safe)",
                ["error:exception"],
            )

    def classify_with_context(
        self, query_normalized: str, context_headings: list[str]
    ) -> ComplianceResult:
        """Classify query + context headings. Same pipeline; context concatenated for future L2."""
        try:
            if not isinstance(query_normalized, str):
                query_normalized = str(query_normalized)
            text = query_normalized
            if context_headings:
                text = query_normalized + " " + " ".join(context_headings)
            layer1 = self._classify_layer1(text.lower())
            if layer1 is not None:
                return layer1
            return self._classify_with_model(query_normalized, "en")
        except Exception:
            return _make_blocked(
                "unknown",
                0.0,
                "classifier error (fail-safe)",
                ["error:exception"],
            )

    def output_scan(self, text: str, query_passed_compliance: bool = False) -> ComplianceResult:
        """Output compliance: exact keyword matches only, no regex. Requires 2+ matches
        to block (3+ if query already passed compliance) to avoid false positives.
        Returns BLOCKED with category 'generic' for refusal template."""
        try:
            if not isinstance(text, str) or not text.strip():
                return _make_allowed(confidence=0.9, rationale="empty output")
            t = text.lower()
            match_count = 0
            for _category, keywords in self._keywords.items():
                for kw in keywords:
                    if re.search(r"\b" + re.escape(kw) + r"\b", t):
                        match_count += 1
            threshold = 3 if query_passed_compliance else 2
            if match_count >= threshold:
                return _make_blocked(
                    "generic",
                    confidence=0.9,
                    rationale=f"output keyword matches: {match_count}",
                    matched_signals=[f"output_matches:{match_count}"],
                )
            return _make_allowed(
                confidence=0.9,
                rationale=f"output matches {match_count} below threshold {threshold}",
            )
        except Exception:
            return _make_blocked(
                "generic",
                0.0,
                "output_scan error (fail-safe)",
                ["error:exception"],
            )
