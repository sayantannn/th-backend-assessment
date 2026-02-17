import json
from pathlib import Path
from typing import Dict, List

PROJECT_ROOT = Path(__file__).parent.parent
INPUT_DIR = PROJECT_ROOT / "input"
OUTPUT_DIR = PROJECT_ROOT / "output"

EVALUATED_FIELDS = [
    "product_line",
    "origin_port_code",
    "origin_port_name",
    "destination_port_code",
    "destination_port_name",
    "incoterm",
    "cargo_weight_kg",
    "cargo_cbm",
    "is_dangerous",
]


def load_json(filepath: Path) -> List[Dict]:
    """Load a JSON file."""
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def values_match(predicted, actual) -> bool:
    """Compare two values for accuracy evaluation."""
    if predicted is None and actual is None:
        return True
    if predicted is None or actual is None:
        return False
    if isinstance(predicted, (int, float)) and isinstance(actual, (int, float)):
        return round(float(predicted), 2) == round(float(actual), 2)
    return str(predicted).strip().lower() == str(actual).strip().lower()


def evaluate():
    """Evaluate extraction accuracy against ground truth."""
    predictions = load_json(OUTPUT_DIR / "output.json")
    ground_truth = load_json(INPUT_DIR / "ground_truth.json")
    gt_lookup = {item["id"]: item for item in ground_truth}

    field_correct = {f: 0 for f in EVALUATED_FIELDS}
    field_total = {f: 0 for f in EVALUATED_FIELDS}
    total_correct = total_fields = 0

    for pred in predictions:
        actual = gt_lookup.get(pred["id"])
        if not actual:
            print(f"Warning: {pred['id']} not in ground truth")
            continue

        for field in EVALUATED_FIELDS:
            field_total[field] += 1
            total_fields += 1
            if values_match(pred.get(field), actual.get(field)):
                field_correct[field] += 1
                total_correct += 1

    print("\n" + "=" * 60)
    print("ACCURACY METRICS")
    print("=" * 60)
    for field in EVALUATED_FIELDS:
        n = field_total[field]
        c = field_correct[field]
        pct = (c / n * 100) if n else 0
        print(f"{field:25s}: {pct:6.2f}% ({c}/{n})")

    overall = (total_correct / total_fields * 100) if total_fields else 0
    print("-" * 60)
    print(f"{'OVERALL':25s}: {overall:6.2f}% ({total_correct}/{total_fields})")
    print("=" * 60)


if __name__ == "__main__":
    evaluate()

