from pathlib import Path
import pandas as pd
from ml.data.pipeline import load_dataset, stable_split
from ml.extraction.baseline import extract
from ml.extraction.llm import parse_output
from ml.retrieval.hybrid import HybridRetriever, validate_quote

SOURCE = Path("data/osha/OSHA HSE DATA_ALL ABSTRACTS 15-17_FINAL.csv")

def test_schema_and_split_no_overlap():
    frame = load_dataset(SOURCE)
    train, holdout = stable_split(frame)
    assert set(train.summary_nr).isdisjoint(set(holdout.summary_nr))
    assert frame.shape[0] == 4847
    assert len([c for c in frame.columns if c not in {"record_key", "source_row"}]) == 29

def test_baseline_and_json_validation():
    result = extract("Worker fell from a scaffold while using a ladder near a crane.")
    assert "fall_from_height" in result.cause
    parsed = parse_output('{"cause":["fall_from_height"],"activity":["scaffolding"],"equipment":["ladder"],"missing_control":["fall protection"],"evidence":[{"quote":"fell from a scaffold"}]}')
    assert parsed.activity == ["scaffolding"]

def test_retrieval_quote_validation():
    frame = pd.DataFrame({"summary_nr": [1, 2], "Abstract Text": ["worker fell from scaffold", "forklift struck worker"], "Event type": ["Fall", "Struck-by"], "Construction End Use": ["Bridge", "Warehouse"]})
    result = HybridRetriever(frame).search("scaffold fall", 1)
    assert len(result) == 1
    assert validate_quote(frame, result[0].record_id, result[0].quote)
