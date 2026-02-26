# Dependency Injection & Project Scaffolding

## Dependency Injection Pattern

We use a simple container pattern. No DI framework.

### File: `src/dependencies.py`

```python
"""Service container — instantiates all services once at startup.

This module creates all service instances and wires dependencies.
Called once during FastAPI lifespan startup.
Services are stored as module-level singletons.
Graph builder receives these as arguments.
"""
from src.config import Settings
from src.services.telemetry_client import TelemetryClient
from src.services.normalizer import Normalizer
from src.services.prompt_registry import PromptRegistry
from src.services.refusal_generator import RefusalGenerator
from src.services.compliance_classifier import ComplianceClassifier
from src.services.llm_client import LLMClient
from src.services.router_service import RouterService
from src.services.embedding_provider import EmbeddingProvider
from src.services.retrieval import RetrievalPipeline
from src.services.context_assembler import ContextAssembler
from src.services.answer_generator import AnswerGenerator
from src.services.grounding_checker import GroundingChecker
from qdrant_client import QdrantClient


class ServiceContainer:
    """Holds all initialized services. Created once at startup."""
    
    def __init__(self, settings: Settings):
        # --- Infrastructure ---
        self.settings = settings
        self.telemetry = TelemetryClient(settings)
        
        # --- LLM ---
        self.llm_client = LLMClient(
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_API_BASE_URL,
            model=settings.LLM_MODEL,
            timeout=settings.LLM_TIMEOUT_SECONDS,
        )
        
        # --- Prompts ---
        self.prompt_registry = PromptRegistry(
            prompts_dir="src/prompts",
            version=settings.PROMPT_VERSION,
        )
        
        # --- Compliance ---
        self.normalizer = Normalizer()
        self.refusal_generator = RefusalGenerator(prompt_registry=self.prompt_registry)
        self.compliance_classifier = ComplianceClassifier(
            llm_client=self.llm_client,
            prompt_registry=self.prompt_registry,
            confidence_threshold=settings.COMPLIANCE_MODEL_CONFIDENCE_THRESHOLD,
        )
        
        # --- Routing ---
        self.router_service = RouterService()
        
        # --- Embeddings & Vector Store ---
        self.embedding_provider = EmbeddingProvider(
            model_name=settings.EMBEDDING_MODEL,
        )
        self.qdrant_client = QdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT,
        )
        
        # --- RAG ---
        self.retrieval_pipeline = RetrievalPipeline(
            qdrant_client=self.qdrant_client,
            embedding_provider=self.embedding_provider,
            collection_name=settings.QDRANT_COLLECTION,
            dense_top_n=settings.RETRIEVAL_DENSE_TOP_N,
            sparse_top_n=settings.RETRIEVAL_SPARSE_TOP_N,
        )
        self.context_assembler = ContextAssembler(
            max_tokens=settings.MAX_CONTEXT_TOKENS,
        )
        
        # --- Answer Generation ---
        self.answer_generator = AnswerGenerator(
            llm_client=self.llm_client,
            prompt_registry=self.prompt_registry,
        )
        self.grounding_checker = GroundingChecker(
            llm_client=self.llm_client,
            prompt_registry=self.prompt_registry,
            threshold=settings.GROUNDING_UNSUPPORTED_RATIO_THRESHOLD,
        )
```

### How nodes access services

Nodes are created as closures that capture the service container:

```python
# In src/graph/builder.py:

def build_graph(container: ServiceContainer) -> CompiledGraph:
    
    # Create node functions with captured dependencies
    def normalize(state: GraphState) -> dict:
        return normalize_input(state, container.normalizer, container.telemetry)
    
    def compliance(state: GraphState) -> dict:
        return compliance_gate(state, container.compliance_classifier, container.telemetry)
    
    # ... etc.
    
    graph = StateGraph(GraphState)
    graph.add_node("normalize", normalize)
    graph.add_node("compliance", compliance)
    # ... wire edges ...
    return graph.compile()
```

This means node functions in `src/nodes/` have signatures like:

```python
# src/nodes/compliance.py
def compliance_gate(
    state: GraphState,
    classifier: ComplianceClassifierProtocol,
    telemetry: TelemetryClientProtocol,
) -> dict:
    ...
```

The builder creates wrappers that inject the services.

---

## Project Scaffolding Files

### File: `pyproject.toml`

```toml
[project]
name = "multi-agent-assistant"
version = "0.1.0"
description = "Multi-Agent LLM Assistant with RAG and Compliance Blocking"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.104.0",
    "uvicorn>=0.24.0",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "httpx>=0.25.0",
    "langgraph>=0.2.0",
    "langchain-core>=0.3.0",
    "structlog>=23.2.0",
    "opentelemetry-sdk>=1.21.0",
    "opentelemetry-api>=1.21.0",
    "qdrant-client>=1.7.0",
    "sentence-transformers>=2.2.0",
    "rank-bm25>=0.2.2",
    "pdfplumber>=0.10.0",
    "markdown-it-py>=3.0.0",
    "chardet>=5.2.0",
    "langdetect>=1.0.9",
    "pyyaml>=6.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-asyncio>=0.21.0",
    "pytest-cov>=4.1.0",
    "hypothesis>=6.88.0",
    "respx>=0.20.0",
    "ruff>=0.1.0",
    "mypy>=1.7.0",
]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "W", "I", "N", "UP", "B", "SIM", "TCH"]

[tool.mypy]
python_version = "3.11"
strict = true
warn_return_any = true
warn_unused_configs = true

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
addopts = "--cov=src --cov-report=term-missing -v"
```

### File: `Makefile`

```makefile
.PHONY: install lint type-check test test-unit test-integration test-eval ingest run

install:
	pip install -e ".[dev]"

lint:
	ruff check src/ tests/
	ruff format --check src/ tests/

format:
	ruff format src/ tests/

type-check:
	mypy src/

test:
	pytest tests/ -v --cov=src --cov-report=term-missing

test-unit:
	pytest tests/unit/ -v

test-contract:
	pytest tests/contract/ -v

test-integration:
	pytest tests/integration/ -v

test-properties:
	pytest tests/unit/test_properties.py -v

test-eval:
	python evals/runners/run_compliance_eval.py
	python evals/runners/run_adversarial_eval.py

ingest:
	python scripts/ingest.py --documents-dir data/documents

run:
	uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down
```

### File: `docker-compose.yaml`

```yaml
version: "3.8"

services:
  qdrant:
    image: qdrant/qdrant:v1.7.4
    ports:
      - "6333:6333"
      - "6334:6334"
    volumes:
      - qdrant_data:/qdrant/storage
    environment:
      - QDRANT__SERVICE__GRPC_PORT=6334

volumes:
  qdrant_data:
```

### File: `.env.example`

```env
LLM_API_KEY=your-api-key-here
LLM_API_BASE_URL=https://api.anthropic.com
LLM_MODEL=claude-sonnet-4-20250514
LLM_TIMEOUT_SECONDS=30
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION=documents
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
EMBEDDING_DIMENSION=384
CHUNK_SIZE=512
CHUNK_OVERLAP=64
RETRIEVAL_TOP_K=5
RETRIEVAL_LOW_CONFIDENCE_THRESHOLD=0.35
GROUNDING_UNSUPPORTED_RATIO_THRESHOLD=0.30
COMPLIANCE_MODEL_CONFIDENCE_THRESHOLD=0.85
MAX_CONTEXT_TOKENS=3000
LOG_LEVEL=INFO
PROMPT_VERSION=v1
DEBUG_MODE=false
```

### File: `.gitignore`

```
__pycache__/
*.pyc
.env
*.egg-info/
dist/
build/
.mypy_cache/
.pytest_cache/
.coverage
htmlcov/
data/index.db
evals/reports/*.json
.ruff_cache/
```
