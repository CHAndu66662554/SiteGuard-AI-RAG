from pathlib import Path
import hashlib
import json
import pandas as pd

REQUIRED_COLUMNS = ["summary_nr", "Abstract Text", "Degree of Injury", "Event type", "Construction End Use"]
NARRATIVE_COLUMN = "Abstract Text"
ID_COLUMN = "summary_nr"
RECORD_KEY_COLUMN = "record_key"

def add_record_keys(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy().reset_index(drop=True)
    result["source_row"] = result.index
    counts = result.groupby(ID_COLUMN).cumcount()
    result[RECORD_KEY_COLUMN] = result[ID_COLUMN].astype(str) + counts.map(lambda value: "" if value == 0 else f"__dup{value}")
    return result

def load_dataset(path: str | Path) -> pd.DataFrame:
    frame = pd.read_csv(path)
    missing = sorted(set(REQUIRED_COLUMNS) - set(frame.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    frame = add_record_keys(frame)
    frame[NARRATIVE_COLUMN] = frame[NARRATIVE_COLUMN].fillna("").astype(str).str.strip()
    if frame[NARRATIVE_COLUMN].eq("").any():
        raise ValueError("Narrative field contains empty records")
    return frame

def stable_split(frame: pd.DataFrame, test_size: float = 0.2) -> tuple[pd.DataFrame, pd.DataFrame]:
    ordered = frame.sort_values(ID_COLUMN, kind="stable").copy()
    cut = int(len(ordered) * (1 - test_size))
    return ordered.iloc[:cut].reset_index(drop=True), ordered.iloc[cut:].reset_index(drop=True)

def dataset_fingerprint(frame: pd.DataFrame) -> str:
    values = frame[[ID_COLUMN, NARRATIVE_COLUMN]].to_csv(index=False).encode()
    return hashlib.sha256(values).hexdigest()

def write_annotation_template(frame: pd.DataFrame, path: str | Path, limit: int = 150) -> None:
    rows = frame[[ID_COLUMN, NARRATIVE_COLUMN]].head(limit).copy()
    for field in ["cause", "activity", "equipment", "missing_control"]:
        rows[field] = ""
    rows["status"] = "pending"
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    rows.to_csv(path, index=False)

def write_manifest(frame: pd.DataFrame, path: str | Path) -> None:
    payload = {"rows": len(frame), "columns": list(frame.columns), "fingerprint": dataset_fingerprint(frame)}
    Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")
