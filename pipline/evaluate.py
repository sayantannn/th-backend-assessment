"""Evaluation script to calculate accuracy metrics"""
import json
from pathlib import Path
from typing import Dict, List

# Get project root directory
PROJECT_ROOT = Path(__file__).parent.parent
INPUT_DIR = PROJECT_ROOT / "input"
OUTPUT_DIR = PROJECT_ROOT / "output"


def load_json(filepath: Path) -> List[Dict]:
    """Load JSON file"""
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def normalize_string(value) -> str:
    """Normalize string for comparison"""
    if value is None:
        return ""
    return str(value).strip().lower()


def compare_values(predicted, actual) -> bool:
    """Compare predicted and actual values"""
    # Handle None/null
    if predicted is None and actual is None:
        return True
    if predicted is None or actual is None:
        return False
    
    # Handle floats - round to 2 decimals
    if isinstance(predicted, (int, float)) and isinstance(actual, (int, float)):
        return round(float(predicted), 2) == round(float(actual), 2)
    
    # Handle strings - case insensitive
    return normalize_string(predicted) == normalize_string(actual)


def evaluate():
    """Evaluate accuracy of predictions against ground truth"""
    print("Loading predictions and ground truth...")
    
    predictions = load_json(OUTPUT_DIR / "output.json")
    ground_truth = load_json(INPUT_DIR / "ground_truth.json")
    
    # Create lookup by ID
    gt_dict = {item['id']: item for item in ground_truth}
    
    # Fields to evaluate
    fields = [
        'product_line',
        'origin_port_code',
        'origin_port_name',
        'destination_port_code',
        'destination_port_name',
        'incoterm',
        'cargo_weight_kg',
        'cargo_cbm',
        'is_dangerous'
    ]
    
    # Calculate accuracy per field
    field_correct = {field: 0 for field in fields}
    field_total = {field: 0 for field in fields}
    
    total_correct = 0
    total_fields = 0
    
    for pred in predictions:
        email_id = pred['id']
        if email_id not in gt_dict:
            print(f"Warning: {email_id} not found in ground truth")
            continue
        
        actual = gt_dict[email_id]
        
        for field in fields:
            field_total[field] += 1
            total_fields += 1
            
            if compare_values(pred.get(field), actual.get(field)):
                field_correct[field] += 1
                total_correct += 1
    
    # Print results
    print("\n" + "="*60)
    print("ACCURACY METRICS")
    print("="*60)
    
    for field in fields:
        accuracy = (field_correct[field] / field_total[field] * 100) if field_total[field] > 0 else 0
        print(f"{field:25s}: {accuracy:6.2f}% ({field_correct[field]}/{field_total[field]})")
    
    overall_accuracy = (total_correct / total_fields * 100) if total_fields > 0 else 0
    print("-"*60)
    print(f"{'OVERALL ACCURACY':25s}: {overall_accuracy:6.2f}% ({total_correct}/{total_fields})")
    print("="*60)


if __name__ == "__main__":
    evaluate()
