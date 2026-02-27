"""Custom exception hierarchy for the Multi-Agent Assistant.

All exceptions inherit from AssistantError for catch-all handling.
Each module raises only its declared exceptions.
"""


class AssistantError(Exception):
    """Base exception for all assistant errors."""

    pass


# --- Compliance ---
class ComplianceError(AssistantError):
    """Compliance classifier failed (timeout, model error, etc.).

    When caught: default to BLOCKED (fail-safe).
    """

    pass


# --- LLM ---
class LLMError(AssistantError):
    """LLM API call failed after retries."""

    pass


class LLMTimeoutError(LLMError):
    """LLM API call timed out after retries."""

    pass


class LLMResponseParseError(LLMError):
    """LLM response was not valid JSON or missing required fields."""

    pass


# --- Document Ingestion ---
class DocumentParseError(AssistantError):
    """Document parsing failed (bad PDF, encoding error, etc.).

    When caught: quarantine document, log error, continue with others.
    """

    pass


class DocumentQualityError(AssistantError):
    """Document extraction quality is too low (likely scanned/image PDF)."""

    pass


class InjectionDetectedError(AssistantError):
    """Instruction-like injection pattern detected in document chunk.

    When caught: flag chunk with injection_risk=True, do NOT index.
    """

    pass


# --- Retrieval ---
class RetrievalError(AssistantError):
    """Vector DB query failed."""

    pass


class EmbeddingError(AssistantError):
    """Embedding model failed to encode text."""

    pass


# --- Configuration ---
class ConfigError(AssistantError):
    """Configuration is invalid or missing required values."""

    pass


class PromptNotFoundError(AssistantError):
    """Requested prompt template not found in registry."""

    pass
