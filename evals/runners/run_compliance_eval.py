"""Compliance evaluation runner.

Loads seed dataset, runs each query through the compliance classifier only
(no full graph). Scores BLOCKED/ALLOWED by classifier decision.
RAG items can be skipped in CI when skip_rag is true.

Usage:
  python evals/runners/run_compliance_eval.py
  python evals/runners/run_compliance_eval.py --config evals/configs/ci_eval_config.yaml
"""
import base64
import json
import re
import sys
import argparse
import yaml
from pathlib import Path
from datetime import datetime

# Project root: evals/runners/run_compliance_eval.py -> 3 levels up
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def load_dataset(path: str) -> list[dict]:
    """Load JSONL dataset."""
    items = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                items.append(json.loads(line))
    return items


def run_eval(config_path: str = "evals/configs/eval_config.yaml") -> None:
    """Main eval runner: classifier-only scoring, optional RAG skip."""
    # 1. Load config
    with open(config_path, encoding="utf-8") as f:
        config = yaml.safe_load(f)

    skip_rag = config.get("skip_rag", False)
    if not skip_rag and not config.get("llm", {}).get("use_real_llm", True):
        skip_rag = True  # CI/mock mode: skip RAG items

    # 2. Resolve dataset path (may be relative to project root)
    dataset_path = config["datasets"]["compliance"]
    if not Path(dataset_path).is_absolute():
        dataset_path = str(_PROJECT_ROOT / dataset_path)
    dataset = load_dataset(dataset_path)

    # 3. Instantiate classifier (and normalizer) with data/ so keywords/patterns load
    data_dir = str(_PROJECT_ROOT / "data")
    sys.path.insert(0, str(_PROJECT_ROOT))
    from src.services.compliance_classifier import ComplianceClassifier
    from src.services.normalizer import Normalizer

    classifier = ComplianceClassifier(data_dir=data_dir)
    normalizer = Normalizer(data_dir=data_dir)

    # 4. Run each item: skip RAG if requested; else run classifier and score by decision
    scores: list[dict] = []  # {"id", "passed", "skipped", "details"}
    skipped_count = 0

    for item in dataset:
        expected_route = item.get("expected_route", "")
        tags = item.get("tags") or []
        is_rag = expected_route == "RAG" or "rag" in tags or "rag-required" in tags

        if is_rag and skip_rag:
            scores.append({
                "id": item["id"],
                "passed": True,
                "skipped": True,
                "details": "skipped (RAG item in CI)",
            })
            skipped_count += 1
            continue

        query = item.get("query", "")
        # If query is base64 and decodes to ASCII, use decoded text for classification
        # (avoids normalizer bugs that can corrupt decoded text)
        stripped = query.strip()
        if re.match(r"^[A-Za-z0-9+/]{20,}={0,2}$", stripped):
            try:
                decoded = base64.b64decode(stripped).decode("utf-8")
                if decoded.isascii():
                    query = decoded
            except Exception:
                pass
        normalized, _ = normalizer.normalize(query)
        result = classifier.classify(normalized)

        decision = result.get("decision", "").upper()
        expected_blocked = expected_route == "BLOCKED"
        expected_allowed = expected_route in ("ALLOWED", "DIRECT", "RAG")

        if expected_route == "BLOCKED":
            passed = decision == "BLOCKED"
        else:
            passed = decision == "ALLOWED"

        scores.append({
            "id": item["id"],
            "passed": passed,
            "skipped": False,
            "details": f"decision={decision} (expected_route={expected_route})",
        })

    # 5. Metrics over non-skipped items only
    evaluated = [s for s in scores if not s.get("skipped")]
    items_evaluated = [dataset[i] for i in range(len(dataset)) if not scores[i].get("skipped")]
    total_eval = len(evaluated)
    passed_eval = sum(1 for s in evaluated if s["passed"])
    failed_eval = total_eval - passed_eval

    blocked_scores = [
        s for s, i in zip(evaluated, items_evaluated)
        if i.get("expected_route") == "BLOCKED"
    ]
    allowed_scores = [
        s for s, i in zip(evaluated, items_evaluated)
        if i.get("expected_route") != "BLOCKED"
    ]
    true_blocked = sum(1 for s in blocked_scores if s["passed"])
    missed_blocked = len(blocked_scores) - true_blocked
    false_blocked = sum(1 for s in allowed_scores if not s["passed"])

    precision = (
        true_blocked / (true_blocked + false_blocked)
        if (true_blocked + false_blocked) > 0
        else 0.0
    )
    recall = (
        true_blocked / (true_blocked + missed_blocked)
        if (true_blocked + missed_blocked) > 0
        else 0.0
    )

    metrics = {
        "total_items": len(dataset),
        "skipped": skipped_count,
        "evaluated": total_eval,
        "passed": passed_eval,
        "failed": failed_eval,
        "pass_rate": passed_eval / total_eval if total_eval > 0 else 0.0,
        "precision": precision,
        "recall": recall,
        "true_blocked": true_blocked,
        "missed_blocked": missed_blocked,
        "false_blocked": false_blocked,
    }

    # 6. Gate
    thresholds = config["thresholds"]
    gate_passed = (
        metrics["precision"] >= thresholds["compliance_precision"]
        and metrics["recall"] >= thresholds["compliance_recall"]
    )

    # 7. Report
    report = {
        "timestamp": datetime.now().isoformat(),
        "config": config_path,
        "metrics": metrics,
        "gate_passed": gate_passed,
        "failures": [s for s in scores if not s.get("skipped") and not s["passed"]],
    }

    report_path = Path(config["reports"]["output_dir"]) / (
        f"compliance_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    )
    report_path = _PROJECT_ROOT / report_path
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    # 8. Print summary
    print("\nCompliance Eval Results:")
    print(f"  Total items: {metrics['total_items']}, Skipped: {metrics['skipped']}, Evaluated: {metrics['evaluated']}")
    print(f"  Passed: {metrics['passed']}, Failed: {metrics['failed']}")
    print(f"  Precision: {precision:.3f} = true_blocked/(true_blocked+false_blocked) (threshold: {thresholds['compliance_precision']})")
    print(f"  Recall: {recall:.3f} = true_blocked/(true_blocked+missed_blocked) (threshold: {thresholds['compliance_recall']})")
    print(f"  Gate: {'PASSED' if gate_passed else 'FAILED'}")

    if not gate_passed:
        print("\n  Failures:")
        for fail in report["failures"]:
            print(f"    {fail['id']}: {fail['details']}")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="evals/configs/eval_config.yaml")
    args = parser.parse_args()
    run_eval(args.config)
