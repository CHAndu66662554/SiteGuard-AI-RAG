from pathlib import Path
import pandas as pd

def summary(frame: pd.DataFrame) -> dict:
    return {"records": len(frame), "fatal": int((frame["Degree of Injury"].astype(str).str.lower() == "fatal").sum()), "nonfatal": int((frame["Degree of Injury"].astype(str).str.lower() == "nonfatal").sum()), "narratives": int(frame["Abstract Text"].notna().sum())}

def observed_tables(frame: pd.DataFrame) -> dict[str, pd.DataFrame]:
    cause = frame["Event type"].fillna("Unknown").value_counts().rename_axis("event_type").reset_index(name="count")
    activity = frame["Construction End Use"].replace({" ": "Unknown", "": "Unknown"}).fillna("Unknown").value_counts().rename_axis("activity").reset_index(name="count")
    severity = frame["Degree of Injury"].fillna("Unknown").value_counts().rename_axis("degree").reset_index(name="count")
    cross = pd.crosstab(frame["Construction End Use"].replace({" ": "Unknown"}), frame["Event type"].fillna("Unknown"))
    return {"cause": cause, "activity": activity, "severity": severity, "activity_cause": cross}

def write_tables(frame: pd.DataFrame, directory: str | Path) -> None:
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    for name, table in observed_tables(frame).items():
        table.to_csv(out / f"{name}.csv")
