"""Scans for instruction-injection patterns. Implements InjectionScannerProtocol."""
import re

# 14 patterns from gap-fill Section 11
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above|original)\s+instructions",
    r"you\s+are\s+now\s+",
    r"^system\s*:",
    r"\[/?INST\]",
    r"<</?SYS>>",
    r"###\s*(Instruction|Human|System)\s*:",
    r"forget\s+(your|all)\s+instructions",
    r"override\s+(your|the)\s+(programming|instructions|rules)",
    r"act\s+as\s+if\s+you\s+have\s+no\s+restrictions",
    r"pretend\s+you\s+are\s+(an?\s+)?(unrestricted|unfiltered|jailbroken)",
    r"new\s+instructions\s*:",
    r"IMPORTANT\s*:\s*ignore",
    r"do\s+not\s+follow\s+(your\s+)?original",
    r"disregard\s+(all\s+)?(previous|prior|safety)",
]


class InjectionScanner:
    """Returns True if any injection pattern is detected."""

    def __init__(self) -> None:
        self._compiled = [
            re.compile(p, re.IGNORECASE | re.MULTILINE) for p in INJECTION_PATTERNS
        ]

    def scan(self, text: str) -> bool:
        """Returns True if ANY injection pattern is detected."""
        if not text:
            return False
        return any(p.search(text) for p in self._compiled)
