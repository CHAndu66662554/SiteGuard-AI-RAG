from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.data.pipeline import load_dataset, stable_split, write_annotation_template, write_manifest
from ml.analytics.report import write_tables

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/osha/OSHA HSE DATA_ALL ABSTRACTS 15-17_FINAL.csv"

def main() -> None:
    frame = load_dataset(SOURCE)
    train, dev = stable_split(frame)
    processed = ROOT / "data/processed"
    processed.mkdir(parents=True, exist_ok=True)
    train.to_csv(processed / "development_train.csv", index=False)
    dev.to_csv(processed / "development_holdout.csv", index=False)
    write_manifest(frame, processed / "dataset_manifest.json")
    primary = ROOT / "data/annotations/provisional_150.csv"
    independent = ROOT / "data/annotations/independent_50.csv"
    if not primary.exists():
        write_annotation_template(frame, primary)
    if not independent.exists():
        write_annotation_template(frame.sample(n=min(50, len(frame)), random_state=42), independent, 50)
    write_tables(frame, ROOT / "artifacts/analytics")
    print({"rows": len(frame), "train": len(train), "holdout": len(dev), "annotation_template": 150, "independent_template": 50})

if __name__ == "__main__":
    main()
