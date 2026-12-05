from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json
import pandas as pd
from ml.extraction.baseline import extract

ROOT = Path(__file__).resolve().parents[1]

def main() -> None:
    source = ROOT / "data/processed/development_train.csv"
    frame = pd.read_csv(source)
    rows = []
    for _, row in frame.iterrows():
        item = extract(str(row["Abstract Text"]))
        rows.append({"record_id": int(row["summary_nr"]), **item.model_dump()})
    out = ROOT / "artifacts/predictions/baseline.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    print({"predictions": len(rows), "output": str(out)})

if __name__ == "__main__":
    main()
