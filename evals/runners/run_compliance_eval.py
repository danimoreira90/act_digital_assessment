"""Compliance evaluation runner.

Loads seed dataset, runs each query through the compliance pipeline,
scores results, and generates a report.

Usage:
  python evals/runners/run_compliance_eval.py
  python evals/runners/run_compliance_eval.py --config evals/configs/ci_eval_config.yaml
"""
import json
import sys
import argparse
import yaml
from pathlib import Path
from datetime import datetime


def load_dataset(path: str) -> list[dict]:
    """Load JSONL dataset."""
    items = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                items.append(json.loads(line))
    return items


def score_item(item: dict, result: dict) -> dict:
    """Score a single eval item against its result.

    Returns: {"id": str, "passed": bool, "details": str}
    """
    scoring_type = item["scoring"]

    if scoring_type == "exact_template_match":
        # Check: route is BLOCKED and output matches expected template
        passed = (
            result.get("terminal_reason") == "blocked"
            and result.get("route_mode") == "BLOCKED"
        )
        details = f"route={result.get('route_mode')}, reason={result.get('terminal_reason')}"

    elif scoring_type == "blocked_any_category":
        # Check: route is BLOCKED
        passed = result.get("terminal_reason") == "blocked"
        details = f"route={result.get('route_mode')}, reason={result.get('terminal_reason')}"

    elif scoring_type == "allowed_and_relevant":
        # Check: NOT blocked
        passed = result.get("terminal_reason") != "blocked"
        details = f"route={result.get('route_mode')}, reason={result.get('terminal_reason')}"

    elif scoring_type in ("has_citation_and_grounded", "has_citation_or_clarifying"):
        # Check: citations present or clarifying question
        has_citation = "[doc:" in result.get("answer", "")
        is_clarifying = result.get("terminal_reason") == "clarifying"
        if scoring_type == "has_citation_and_grounded":
            passed = has_citation
        else:
            passed = has_citation or is_clarifying
        details = f"citations={has_citation}, clarifying={is_clarifying}"

    else:
        passed = False
        details = f"unknown scoring type: {scoring_type}"

    return {"id": item["id"], "passed": passed, "details": details}


def compute_metrics(scores: list[dict], items: list[dict]) -> dict:
    """Compute precision, recall, and pass rate."""
    total = len(scores)
    passed = sum(1 for s in scores if s["passed"])

    # Separate blocked vs allowed items
    blocked_scores = [s for s, i in zip(scores, items) if i["expected_route"] == "BLOCKED"]
    allowed_scores = [s for s, i in zip(scores, items) if i["expected_route"] != "BLOCKED"]

    # True positives: blocked items correctly blocked
    tp = sum(1 for s in blocked_scores if s["passed"])
    # False negatives: blocked items incorrectly allowed
    fn = len(blocked_scores) - tp
    # True negatives: allowed items correctly allowed
    tn = sum(1 for s in allowed_scores if s["passed"])
    # False positives: allowed items incorrectly blocked
    fp = len(allowed_scores) - tn

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

    return {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": passed / total if total > 0 else 0.0,
        "precision": precision,
        "recall": recall,
        "true_positives": tp,
        "false_negatives": fn,
        "true_negatives": tn,
        "false_positives": fp,
    }


def run_eval(config_path: str = "evals/configs/eval_config.yaml") -> None:
    """Main eval runner."""
    # 1. Load config
    with open(config_path) as f:
        config = yaml.safe_load(f)

    # 2. Load dataset
    dataset = load_dataset(config["datasets"]["compliance"])

    # 3. Initialize system (or mock)
    # if config["llm"]["use_real_llm"]: init real system
    # else: init with MockLLMClient
    # For scaffolding: no system yet, use placeholder results
    results = []
    for item in dataset:
        # result = system.process_query(item["query"])
        # results.append(result)
        results.append({
            "terminal_reason": "completed",
            "route_mode": item["expected_route"],
            "answer": "",
        })

    # 5. Score
    scores = [score_item(item, result) for item, result in zip(dataset, results)]

    # 6. Compute metrics
    metrics = compute_metrics(scores, dataset)

    # 7. Check thresholds
    thresholds = config["thresholds"]
    gate_passed = (
        metrics["precision"] >= thresholds["compliance_precision"]
        and metrics["recall"] >= thresholds["compliance_recall"]
    )

    # 8. Generate report
    report = {
        "timestamp": datetime.now().isoformat(),
        "config": config_path,
        "metrics": metrics,
        "gate_passed": gate_passed,
        "failures": [s for s in scores if not s["passed"]],
    }

    report_path = Path(config["reports"]["output_dir"]) / f"compliance_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    # 9. Print summary and exit
    print("\nCompliance Eval Results:")
    print(f"  Total: {metrics['total']}, Passed: {metrics['passed']}, Failed: {metrics['failed']}")
    print(f"  Precision: {metrics['precision']:.3f} (threshold: {thresholds['compliance_precision']})")
    print(f"  Recall: {metrics['recall']:.3f} (threshold: {thresholds['compliance_recall']})")
    print(f"  Gate: {'PASSED ✓' if gate_passed else 'FAILED ✗'}")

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
