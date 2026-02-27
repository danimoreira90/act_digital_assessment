"""Pydantic Settings for application configuration."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration loaded from environment and .env."""

    LLM_API_KEY: str = "changeme"
    LLM_API_BASE_URL: str = "https://api.anthropic.com"
    LLM_MODEL: str = "claude-sonnet-4-20250514"
    LLM_TIMEOUT_SECONDS: int = 30
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_COLLECTION: str = "documents"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 64
    RETRIEVAL_TOP_K: int = 5
    RETRIEVAL_DENSE_TOP_N: int = 20
    RETRIEVAL_SPARSE_TOP_N: int = 20
    RETRIEVAL_MIN_SCORE: float = 0.0
    RETRIEVAL_LOW_CONFIDENCE_THRESHOLD: float = 0.35
    RETRIEVAL_MEDIUM_CONFIDENCE_THRESHOLD: float = 0.65
    GROUNDING_UNSUPPORTED_RATIO_THRESHOLD: float = 0.30
    COMPLIANCE_MODEL_CONFIDENCE_THRESHOLD: float = 0.85
    MAX_CONTEXT_TOKENS: int = 3000
    MAX_RETRIES: int = 1
    LOG_LEVEL: str = "INFO"
    PROMPT_VERSION: str = "v1"
    DOCUMENTS_DIR: str = "data/documents"
    SQLITE_DB_PATH: str = "data/index.db"
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    RERANKER_ENABLED: bool = False
    DEBUG_MODE: bool = False

    model_config = {"env_file": ".env", "extra": "ignore"}
