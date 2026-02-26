"""Run all 6 scaffolding verification commands. Exit 0 only if all pass."""
import json
import sys
from pathlib import Path

# Add project root so "import src" works when run as script
_root = Path(__file__).resolve().parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))


def main():
    errors = []
    # 1. Imports
    try:
        import langgraph  # noqa: F401
        import fastapi  # noqa: F401
        import qdrant_client  # noqa: F401
        import sentence_transformers  # noqa: F401
        import structlog  # noqa: F401
        import httpx  # noqa: F401
        import pdfplumber  # noqa: F401
        import rank_bm25  # noqa: F401
        import pydantic_settings  # noqa: F401
        print("All imports OK")
    except ImportError as e:
        errors.append(f"Imports: {e}")
        print(f"FAIL: {e}")
        return

    # 2. Exceptions
    try:
        from src.exceptions import (
            AssistantError,
            ComplianceError,
            LLMError,
            DocumentParseError,
            RetrievalError,
            PromptNotFoundError,
        )
        print("Exceptions OK")
    except ImportError as e:
        errors.append(f"Exceptions: {e}")
        print(f"FAIL: {e}")

    # 3. Node constants
    try:
        from src.graph.constants import ALL_NODE_NAMES
        n = len(ALL_NODE_NAMES)
        print(f"{n} node constants defined")
    except ImportError as e:
        errors.append(f"Constants: {e}")
        print(f"FAIL: {e}")

    # 4. Registry YAML
    try:
        import yaml
        with open("src/prompts/registry.yaml", encoding="utf-8") as f:
            reg = yaml.safe_load(f)
        print(f"{len(reg['prompts'])} prompts registered")
    except Exception as e:
        errors.append(f"Registry: {e}")
        print(f"FAIL: {e}")

    # 5. Compliance keywords
    try:
        with open("data/compliance_keywords.json", encoding="utf-8") as f:
            kw = json.load(f)
        total = sum(len(v) for v in kw.values())
        print(f"{total} compliance keywords loaded")
    except Exception as e:
        errors.append(f"Keywords: {e}")
        print(f"FAIL: {e}")

    # 6. Eval JSONL (UTF-8)
    try:
        with open("evals/datasets/seed_compliance.jsonl", encoding="utf-8") as f:
            lines = [json.loads(line) for line in f if line.strip()]
        print(f"{len(lines)} eval items loaded")
        if len(lines) != 25:
            errors.append(f"Expected 25 eval items, got {len(lines)}")
    except Exception as e:
        errors.append(f"Eval JSONL: {e}")
        print(f"FAIL: {e}")

    if errors:
        print("\nErrors:", errors)
        sys.exit(1)
    print("\nAll 6 verifications passed.")
    sys.exit(0)


if __name__ == "__main__":
    main()
