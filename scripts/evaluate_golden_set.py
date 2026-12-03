import json
from datetime import UTC, datetime
from pathlib import Path

from app.classifier import classify_ticket

GOLDEN_SET = Path("evaluations/golden_set.jsonl")
RESULTS_DIR = Path("evaluations/results")
RESULTS_FILE = RESULTS_DIR / "golden_set_results.json"

FIELDS = ("intent", "urgency", "sentiment")


def main() -> None:
    """Run the classifier against every golden example and record results."""
    records = [
        json.loads(line)
        for line in GOLDEN_SET.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    if not records:
        raise ValueError("The golden set is empty.")

    results = []

    for item in records:
        expected = item["expected"]

        try:
            # Run the real classifier; do not substitute expected labels.
            prediction = classify_ticket(item["message"])
            actual = prediction.model_dump()

            comparisons = {field: actual[field] == expected[field] for field in FIELDS}

            results.append(
                {
                    "id": item["id"],
                    "message": item["message"],
                    "expected": expected,
                    "actual": {field: actual[field] for field in FIELDS},
                    "correct": comparisons,
                    "error": None,
                }
            )

            status = "PASS" if all(comparisons.values()) else "MISMATCH"
            print(
                f"{item['id']}: {status} | "
                f"intent={actual['intent']} | "
                f"urgency={actual['urgency']} | "
                f"sentiment={actual['sentiment']}"
            )

        except Exception as exc:  # noqa: BLE001
            # Keep evaluating other examples if one classification fails.
            results.append(
                {
                    "id": item["id"],
                    "message": item["message"],
                    "expected": expected,
                    "actual": None,
                    "correct": {field: False for field in FIELDS},
                    "error": str(exc),
                }
            )
            print(f"{item['id']}: ERROR | {exc}")

    total = len(records)
    summary = {}

    for field in FIELDS:
        correct_count = sum(result["correct"][field] for result in results)
        summary[field] = {
            "correct": correct_count,
            "total": total,
            "accuracy_percent": round(correct_count / total * 100, 2),
        }

    # Save predictions and metrics so results can be reviewed later.
    output = {
        "evaluated_at": datetime.now(UTC).isoformat(),
        "model": "qwen3.5:2b",
        "total_examples": total,
        "failed_examples": sum(result["error"] is not None for result in results),
        "summary": summary,
        "results": results,
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_FILE.write_text(
        json.dumps(output, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n--- GOLDEN SET EVALUATION SUMMARY ---")
    for field, metrics in summary.items():
        print(
            f"{field.capitalize():10} "
            f"{metrics['correct']}/{metrics['total']} "
            f"({metrics['accuracy_percent']}%)"
        )

    print(f"\nResults saved to: {RESULTS_FILE}")


if __name__ == "__main__":
    main()
