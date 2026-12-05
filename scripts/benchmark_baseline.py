from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import time
import pandas as pd
from ml.extraction.baseline import extract

ROOT = Path(__file__).resolve().parents[1]

def main() -> None:
    frame = pd.read_csv(ROOT / "data/processed/development_train.csv").head(100)
    start = time.perf_counter()
    for text in frame["Abstract Text"]:
        extract(str(text))
    elapsed = time.perf_counter() - start
    print({"records": len(frame), "seconds": round(elapsed, 4), "records_per_second": round(len(frame) / elapsed, 2)})

if __name__ == "__main__":
    main()
