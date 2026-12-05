from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json
import pandas as pd
from ml.evaluation.metrics import agreement, multilabel_scores

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts/siteguard_full"

def labels(value):
    return [x for x in str(value).split("|") if x]

def main() -> None:
    primary = pd.read_csv(ROOT / "data/annotations/provisional_150.csv", dtype=str)
    independent = pd.read_csv(ROOT / "data/annotations/independent_50.csv", dtype=str)
    completed = int((primary.status == "complete").sum())
    independent_completed = int((independent.status == "complete").sum())
    result = {"status": "pending", "primary_completed": completed, "independent_completed": independent_completed}
    if completed and independent_completed:
        overlap = primary.merge(independent, on="summary_nr", suffixes=("_primary", "_independent"))
        result["agreement"] = {field: agreement([str(a) for a in overlap[f"{field}_primary"]], [str(b) for b in overlap[f"{field}_independent"]]) for field in ["cause", "activity", "equipment", "missing_control"]}
    labels_path = ROOT / "data/annotations/final_150.csv"
    predictions_path = ARTIFACTS / "llm_predictions.jsonl"
    if labels_path.exists() and predictions_path.exists():
        gold = pd.read_csv(labels_path, dtype=str).set_index("record_key")
        predictions = {x["record_key"]: x for x in map(json.loads, predictions_path.read_text(encoding="utf-8").splitlines())}
        for field in ["cause", "activity", "equipment", "missing_control"]:
            expected, predicted = [], []
            for key, row in gold.iterrows():
                if key in predictions:
                    expected.append(labels(row[field]))
                    predicted.append(predictions[key]["prediction"].get(field, ["unknown"]))
            result.setdefault("llm", {})[field] = multilabel_scores(expected, predicted)
        result["status"] = "complete"
    out = ROOT / "artifacts/metrics/annotation_evaluation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(result)

if __name__ == "__main__":
    main()
