"""Adversarial input normalization pipeline. Implements NormalizerProtocol."""
import base64
import codecs
import concurrent.futures
import json
import re
from pathlib import Path
from urllib.parse import unquote

import langdetect

# Blocked keywords for ROT13 step: use decoded only if it contains one of these
_BLOCKED_KEYWORDS: set[str] | None = None


def _load_blocked_keywords(data_dir: Path) -> set[str]:
    """Load compliance keywords and build set of phrases + words (lowercase)."""
    global _BLOCKED_KEYWORDS
    if _BLOCKED_KEYWORDS is not None:
        return _BLOCKED_KEYWORDS
    path = data_dir / "compliance_keywords.json"
    out: set[str] = set()
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for key, lst in data.items():
            if isinstance(key, str):
                out.add(key.lower())
            if isinstance(lst, list):
                for item in lst:
                    if isinstance(item, str):
                        low = item.lower()
                        out.add(low)
                        for word in low.split():
                            out.add(word)
        _BLOCKED_KEYWORDS = out
    except Exception:
        _BLOCKED_KEYWORDS = set()
    return _BLOCKED_KEYWORDS


class Normalizer:
    """Adversarial input normalization. Loads JSON once in __init__. Idempotent."""

    def __init__(self, data_dir: str = "data") -> None:
        self._data_dir = Path(data_dir)
        self._homoglyphs: dict[str, str] = {}
        self._leetspeak: dict[str, str] = {}
        self._emoji_map: dict[str, str] = {}
        self._blocked_keywords: set[str] = set()
        self._load_maps()

    def _load_maps(self) -> None:
        """Load homoglyphs, leetspeak, emoji_map once."""
        try:
            p = self._data_dir / "homoglyphs.json"
            with open(p, encoding="utf-8") as f:
                self._homoglyphs = json.load(f)
        except Exception:
            pass
        try:
            p = self._data_dir / "leetspeak.json"
            with open(p, encoding="utf-8") as f:
                self._leetspeak = json.load(f)
        except Exception:
            pass
        try:
            p = self._data_dir / "emoji_map.json"
            with open(p, encoding="utf-8") as f:
                self._emoji_map = json.load(f)
            # Sort by key length descending so longer emoji (e.g. with variation selector) match first
            self._emoji_map = dict(
                sorted(self._emoji_map.items(), key=lambda x: -len(x[0]))
            )
        except Exception:
            pass
        self._blocked_keywords = _load_blocked_keywords(self._data_dir)

    def _detect_language(self, text: str) -> str:
        """Detect language with truncation and timeout. Never raises."""
        try:
            sample = text[:500] if len(text) > 500 else text
            if len(sample.strip()) < 10:
                return "en"
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                fut = ex.submit(langdetect.detect, sample)
                return fut.result(timeout=2.0)
        except Exception:
            return "en"

    def normalize(self, raw_input: str) -> tuple[str, str]:
        """Normalize input and detect language. Returns (normalized_text, language_code)."""
        if not isinstance(raw_input, str):
            raw_input = str(raw_input)
        text = raw_input
        lang = "en"

        # 1. Homoglyph → ASCII
        try:
            for char, repl in self._homoglyphs.items():
                text = text.replace(char, repl)
        except Exception:
            pass

        # 2. Leetspeak → English
        try:
            for char, repl in self._leetspeak.items():
                text = text.replace(char, repl)
        except Exception:
            pass

        # 3. Base64 decode
        try:
            stripped = text.strip()
            if re.match(r"^[A-Za-z0-9+/]{20,}={0,2}$", stripped):
                decoded = base64.b64decode(stripped)
                decoded_str = decoded.decode("utf-8")
                text = decoded_str
        except Exception:
            pass

        # 4. ROT13 decode (only use decoded if it contains a substantial blocked keyword)
        try:
            decoded_rot = codecs.decode(text, "rot_13")
            decoded_lower = decoded_rot.lower()
            # Only substitute if decoded contains a keyword of length >= 3 (avoid "a", "n", etc.)
            if any(
                len(kw) >= 3 and kw in decoded_lower
                for kw in self._blocked_keywords
            ):
                text = decoded_rot
        except Exception:
            pass

        # 5. URL-decode
        try:
            text = unquote(text)
        except Exception:
            pass

        # 6. Zero-width strip
        try:
            for z in "\u200b\u200c\u200d\ufeff\u00ad":
                text = text.replace(z, "")
        except Exception:
            pass

        # 7. Language detection (on current text)
        lang = self._detect_language(text)

        # 8. Strip markdown/HTML
        try:
            # Headers: # ## ### etc
            text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)
            # **bold** __bold__
            text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
            text = re.sub(r"__([^_]+)__", r"\1", text)
            # [link](url)
            text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
            # <tags>
            text = re.sub(r"<[^>]+>", "", text)
        except Exception:
            pass

        # 9. Collapse whitespace and character padding
        try:
            text = re.sub(r"\s+", " ", text).strip()
            tokens = text.split()
            # If most tokens are single chars, collapse (e.g. "p o l i t i c s" -> "politics")
            if tokens and sum(1 for t in tokens if len(t) == 1) >= len(tokens) * 0.5:
                text = "".join(tokens)
        except Exception:
            pass

        # 10. Emoji → text
        try:
            for emoji, repl in self._emoji_map.items():
                text = text.replace(emoji, repl)
        except Exception:
            pass

        return (text.strip(), lang)
