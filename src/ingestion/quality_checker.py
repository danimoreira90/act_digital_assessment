"""Quality heuristics for parsed documents. Implements QualityCheckerProtocol."""

import re
from typing import Any, Literal

MOJIBAKE_PATTERNS = [
    r"Ã[\x80-\xBF]",
    r"Â[\x80-\xBF]",
    r"â€[^\x00-\x7F]",
    r"Ã©",
    r"Ã¨",
    r"Ã¼",
    r"Ã¶",
    r"Ã¤",
]


class QualityChecker:
    """Heuristics: min length, chars_per_page (PDF), mojibake, gibberish ratio. Section 11."""

    def check(self, text: str, metadata: dict[str, Any]) -> Literal["good", "marginal", "poor"]:
        """Assess extraction quality."""
        if len(text.strip()) < 50:
            return "poor"
        page_count = metadata.get("page_count", 1)
        if metadata.get("format") == "pdf" and len(text) / max(page_count, 1) < 100:
            return "poor"
        for pattern in MOJIBAKE_PATTERNS:
            if re.search(pattern, text):
                return "poor"
        words = text.split()
        if words:
            word_pattern = re.compile(r"^[a-zA-Z]{2,}$")
            valid = sum(1 for w in words if word_pattern.match(w))
            if valid / len(words) < 0.5:
                return "marginal"
        return "good"
