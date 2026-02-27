"""LLM API client using httpx. Anthropic Messages format. Implements LLMClientProtocol."""

from __future__ import annotations

from typing import Any

import httpx

from src.config import Settings
from src.exceptions import LLMError, LLMTimeoutError


class LLMClient:
    """HTTP client for Anthropic Messages API. Timeout 30s, retry once on timeout/5xx."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or Settings()
        self._timeout = float(self._settings.LLM_TIMEOUT_SECONDS)
        self._base_url = self._settings.LLM_API_BASE_URL.rstrip("/")
        self._model = self._settings.LLM_MODEL
        self._api_key = self._settings.LLM_API_KEY

    def _url(self) -> str:
        return f"{self._base_url}/v1/messages"

    def _headers(self) -> dict[str, str]:
        return {
            "x-api-key": self._api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

    def _build_body(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.0,
        max_tokens: int = 1024,
    ) -> dict[str, Any]:
        return {
            "model": self._model,
            "max_tokens": max_tokens,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_message}],
            "temperature": temperature,
        }

    def _parse_response(self, data: dict[str, Any]) -> str:
        content = data.get("content") or []
        if not content or not isinstance(content, list):
            return ""
        first = content[0] if content else {}
        if isinstance(first, dict) and first.get("type") == "text":
            return first.get("text") or ""
        return ""

    def chat_completion(
        self,
        system_prompt: str,
        user_message: str,
        temperature: float = 0.0,
        max_tokens: int = 1024,
        response_format: str | None = None,
    ) -> str:
        """Send chat request. Retry once on timeout/5xx. Raises LLMTimeoutError or LLMError."""
        if response_format == "json":
            user_message = "Respond ONLY with valid JSON.\n\n" + user_message
        body = self._build_body(system_prompt, user_message, temperature, max_tokens)
        last_exc: Exception | None = None
        for attempt in range(2):
            try:
                with httpx.Client(timeout=self._timeout) as client:
                    resp = client.post(
                        self._url(),
                        headers=self._headers(),
                        json=body,
                    )
                if resp.status_code == 200:
                    return self._parse_response(resp.json()) or ""
                if 500 <= resp.status_code < 600 and attempt == 0:
                    last_exc = LLMError(f"server error {resp.status_code}")
                    continue
                raise LLMError(f"LLM API error: {resp.status_code} {resp.text[:200]}")
            except httpx.TimeoutException as e:
                last_exc = LLMTimeoutError("LLM request timed out")
                if attempt == 0:
                    continue
                raise last_exc from e
            except (LLMError, LLMTimeoutError):
                raise
            except Exception as e:
                last_exc = LLMError(str(e))
                if attempt == 0 and "timeout" in str(e).lower():
                    continue
                raise last_exc from e
        raise last_exc or LLMError("LLM request failed")

    def estimate_tokens(self, text: str) -> int:
        """Rough token estimate: len(text) // 4."""
        return len(text) // 4
