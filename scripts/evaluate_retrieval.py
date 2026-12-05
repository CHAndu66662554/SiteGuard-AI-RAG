from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json
import pandas as pd
from ml.evaluation.metrics import retrieval_metrics

ROOT = Path(__file__).resolve().parents[1]

def main() -> None:
    judgments_path = ROOT / "data/annotations/retrieval_judgments.jsonl"
    result = {"status": "pending", "reason": "20 manual relevance judgments are unavailable"}
    if judgments_path.exists():
        judgments = {}
        for line in judgments_path.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            judgments[item["query_id"]] = set(item["relevant_record_ids"])
        demos = pd.read_csv(ROOT / "artifacts/siteguard_full/retrieval_demonstrations.csv")
        ranked = {query_id: list(group.record_id) for query_id, group in demos.groupby(demos.query.map(lambda x: hash(x) % 20 + 1))}
        result = {"status": "complete", "metrics": retrieval_metrics(judgments, ranked)}
    out = ROOT / "artifacts/metrics/retrieval_evaluation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(result)

if __name__ == "__main__":
    main()
