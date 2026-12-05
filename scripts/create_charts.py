from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import matplotlib.pyplot as plt
import pandas as pd
from ml.analytics.report import observed_tables
from ml.data.pipeline import load_dataset

ROOT = Path(__file__).resolve().parents[1]

def main() -> None:
    frame = load_dataset(ROOT / "data/osha/OSHA HSE DATA_ALL ABSTRACTS 15-17_FINAL.csv")
    out = ROOT / "artifacts/charts"
    out.mkdir(parents=True, exist_ok=True)
    tables = observed_tables(frame)
    for name in ["cause", "activity", "severity"]:
        table = tables[name].head(12)
        plt.figure(figsize=(8, 4))
        plt.bar(table.iloc[:, 0].astype(str), table.iloc[:, 1])
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()
        plt.savefig(out / f"{name}.png", dpi=140)
        plt.close()
    print({"charts": 3, "output": str(out)})

if __name__ == "__main__":
    main()
