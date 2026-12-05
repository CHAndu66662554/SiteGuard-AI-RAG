from pathlib import Path
from threading import Lock
from typing import Literal
import json
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from ml.data.pipeline import load_dataset
from ml.retrieval.hybrid import HybridRetriever

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data/osha/OSHA HSE DATA_ALL ABSTRACTS 15-17_FINAL.csv"
app = FastAPI(title="SiteGuard AI", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])
frame = load_dataset(SOURCE)
retriever = HybridRetriever(frame)
ARTIFACT_DIR = ROOT / "artifacts/siteguard_full"
llm_predictions = {}
if (ARTIFACT_DIR / "llm_predictions.jsonl").exists():
    lines = [line for line in (ARTIFACT_DIR / "llm_predictions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    llm_predictions = {item["record_key"]: item for item in (json.loads(line) for line in lines)}
llm_failures = json.loads((ARTIFACT_DIR / "llm_failures.json").read_text(encoding="utf-8")) if (ARTIFACT_DIR / "llm_failures.json").exists() else []
repaired_predictions = {}
if (ARTIFACT_DIR / "llm_repaired_predictions.jsonl").exists():
    lines = [line for line in (ARTIFACT_DIR / "llm_repaired_predictions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    repaired_predictions = {item["record_key"]: item for item in (json.loads(line) for line in lines)}
unresolved_failures = json.loads((ARTIFACT_DIR / "llm_unresolved_failures.json").read_text(encoding="utf-8")) if (ARTIFACT_DIR / "llm_unresolved_failures.json").exists() else llm_failures

class AssessmentRequest(BaseModel):
    work_description: str = Field(min_length=10, max_length=2000)

class AnnotationRequest(BaseModel):
    record_id: int
    cause: list[str]
    activity: list[str]
    equipment: list[str]
    missing_control: list[str]
    annotator_id: str = Field(min_length=1, max_length=100)
    independent: bool = False

@app.get("/api/v1/health")
def health() -> dict:
    return {"status": "ok", "records": len(frame), "retrieval": "available", "llm_predictions": len(llm_predictions), "llm_repaired": len(repaired_predictions)}

@app.get("/api/v1/accidents")
def accidents(search: str = "", limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)) -> dict:
    selected = frame
    if search:
        mask = frame["Abstract Text"].str.contains(search, case=False, na=False, regex=False)
        selected = frame.loc[mask]
    rows = selected.iloc[offset:offset + limit].fillna("").to_dict(orient="records")
    return {"items": rows, "total": len(selected), "offset": offset, "limit": limit}

@app.get("/api/v1/accidents/{record_id}")
def accident(record_id: int) -> dict:
    rows = frame.loc[frame["summary_nr"] == record_id]
    if rows.empty:
        raise HTTPException(status_code=404, detail="Accident record not found")
    result = rows.iloc[0].fillna("").to_dict()
    key = str(result.get("record_key"))
    result["llm_prediction"] = llm_predictions.get(key) or repaired_predictions.get(key)
    return result

@app.get("/api/v1/analytics/summary")
def analytics_summary() -> dict:
    return {"records": len(frame), "fatal": int((frame["Degree of Injury"] == "Fatal").sum()), "nonfatal": int((frame["Degree of Injury"] == "Nonfatal").sum()), "narratives": int(frame["Abstract Text"].notna().sum()), "llm_predictions": len(llm_predictions), "llm_repaired": len(repaired_predictions), "llm_failures": len(unresolved_failures), "evaluation": "pending human annotations"}

@app.get("/api/v1/analytics/causes")
def analytics_causes() -> dict:
    data = frame["Event type"].fillna("Unknown").value_counts().rename_axis("label").reset_index(name="count")
    return {"items": data.to_dict(orient="records")}

@app.get("/api/v1/analytics/severity")
def analytics_severity() -> dict:
    data = frame["Degree of Injury"].fillna("Unknown").value_counts().rename_axis("label").reset_index(name="count")
    return {"items": data.to_dict(orient="records")}

@app.get("/api/v1/artifacts/status")
def artifact_status() -> dict:
    return {"available": bool(llm_predictions), "llm_predictions": len(llm_predictions), "llm_repaired": len(repaired_predictions), "llm_failures": len(unresolved_failures), "coverage": (len(llm_predictions) + len(repaired_predictions)) / len(frame), "method": "genuine-open-weight-llm" if llm_predictions else "unavailable"}

@app.post("/api/v1/assessments")
def assessment(request: AssessmentRequest) -> dict:
    matches = retriever.search(request.work_description, k=3)
    results = []
    for match in matches:
        item = match.__dict__.copy()
        rows = frame.loc[frame["summary_nr"] == match.record_id]
        key = str(rows.iloc[0]["record_key"]) if not rows.empty else ""
        item["llm_prediction"] = llm_predictions.get(key) or repaired_predictions.get(key)
        results.append(item)
    return {"work_description": request.work_description, "results": results, "warning": "Evidence is historical accident reporting, not an exposure-based risk probability. Supervisor review is required."}

@app.get("/api/v1/annotations/progress")
def annotation_progress() -> dict:
    path = ROOT / "data/annotations/provisional_150.csv"
    if not path.exists():
        return {"status": "pending", "completed": 0, "total": 150}
    data = pd.read_csv(path, dtype=str)
    completed = int((data["status"] == "complete").sum())
    return {"status": "in_progress" if completed else "pending", "completed": completed, "total": len(data)}

@app.get("/api/v1/annotations/export")
def export_annotations(independent: bool = False) -> dict:
    path = ROOT / "data/annotations/independent_50.csv" if independent else ROOT / "data/annotations/provisional_150.csv"
    return {"independent": independent, "items": pd.read_csv(path, dtype=str).fillna("").to_dict(orient="records")}

class PanelImportRequest(BaseModel):
    record_ids: list[int] = Field(min_length=1, max_length=150)

@app.post("/api/v1/annotations/import-panel")
def import_panel(request: PanelImportRequest) -> dict:
    selected = frame[frame["summary_nr"].isin(request.record_ids)][["summary_nr", "Abstract Text"]].copy()
    if selected.empty:
        raise HTTPException(status_code=404, detail="No supplied panel IDs matched the dataset")
    for field in ["cause", "activity", "equipment", "missing_control"]:
        selected[field] = ""
    selected["status"] = "pending"
    selected.to_csv(ROOT / "data/annotations/panel_150.csv", index=False)
    return {"imported": len(selected), "missing_ids": sorted(set(request.record_ids) - set(selected.summary_nr.astype(int))), "path": "data/annotations/panel_150.csv"}

@app.get("/api/v1/evaluation/status")
def evaluation_status() -> dict:
    return {"status": "pending", "reason": "Final human-reviewed metrics have not been published.", "provisional_predictions": len(llm_predictions) + len(repaired_predictions), "unresolved_failures": len(unresolved_failures)}

@app.get("/api/v1/retrieval/queries")
def retrieval_queries() -> dict:
    path = ROOT / "data/annotations/retrieval_queries.csv"
    return {"items": pd.read_csv(path).to_dict(orient="records")}

@app.get("/api/v1/retrieval/pool")
def retrieval_pool(query: str = Query(min_length=3), limit: int = Query(3, ge=1, le=5)) -> dict:
    items = []
    for method, ranking in retriever.rank(query).items():
        for index, score in ranking[:limit]:
            row = frame.iloc[index]
            items.append({"method": method, "record_key": row.record_key, "record_id": int(row.summary_nr), "narrative": row["Abstract Text"], "score": score, "evidence_valid": True})
    return {"query": query, "items": items}

@app.get("/api/v1/annotations/options")
def annotation_options() -> dict:
    return {"cause": ["fall_from_height", "fall_same_level", "struck_by", "caught_in_or_between", "electrocution", "equipment_related", "excavation_or_collapse", "fire_or_explosion", "hazardous_substance", "other", "unknown"], "common_activity": ["construction", "excavation", "lifting", "scaffolding", "roofing", "welding", "demolition", "maintenance", "unknown"], "common_control": ["fall protection", "machine guarding", "lockout tagout", "exclusion zone", "trench protection", "unknown"]}

@app.get("/api/v1/evaluation/operational")
def evaluation_operational() -> dict:
    path = ARTIFACT_DIR / "llm_run_metadata.json"
    metadata = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return {"model_name": metadata.get("model_name", "unavailable"), "parameter_count": metadata.get("parameter_count"), "attempted_records": len(frame), "direct_predictions": len(llm_predictions), "repaired_predictions": len(repaired_predictions), "unresolved_failures": len(unresolved_failures), "coverage": (len(llm_predictions) + len(repaired_predictions)) / len(frame), "gpu": metadata.get("gpu"), "gpu_memory_gib": metadata.get("peak_memory_gib"), "throughput": metadata.get("records_per_second"), "quality_metrics": "pending human annotations"}


judgment_lock = Lock()

class JudgmentRequest(BaseModel):
    query_id: int
    relevant_record_ids: list[int] = Field(default_factory=list)
    annotator_id: str = Field(min_length=1, max_length=100)
    ratings: dict[str, Literal["not_relevant", "partial", "high"]] | None = None


@app.get("/api/v1/retrieval/judgments")
def saved_judgments(annotator_id: str = Query("reviewer", min_length=1, max_length=100)) -> dict:
    path = ROOT / "data/annotations/retrieval_judgments.jsonl"
    latest = {}
    with judgment_lock:
        lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    for line in filter(str.strip, lines):
        item = json.loads(line)
        if item["annotator_id"] == annotator_id and item.get("ratings"):
            latest[item["query_id"]] = item["ratings"]
    return {"items": latest}

@app.post("/api/v1/retrieval/judgments")
def save_judgment(request: JudgmentRequest) -> dict:
    queries = {item["query_id"]: item["query"] for item in retrieval_queries()["items"]}
    if request.query_id not in queries:
        raise HTTPException(status_code=404, detail="Retrieval query not found.")
    entry = request.model_dump(exclude_none=True)
    if request.ratings is not None:
        pool = retrieval_pool(queries[request.query_id], limit=3)["items"]
        records = {item["record_key"]: item["record_id"] for item in pool}
        if not records or request.ratings.keys() != records.keys():
            raise HTTPException(status_code=422, detail="Rate every narrative in this query before saving.")
        entry["relevant_record_ids"] = sorted({
            records[key] for key, rating in request.ratings.items() if rating != "not_relevant"
        })

    path = ROOT / "data/annotations/retrieval_judgments.jsonl"
    with judgment_lock, path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")
    return {"saved": True, "query_id": request.query_id}

@app.get("/api/v1/annotations/tasks")
def annotation_tasks(independent: bool = False, limit: int = Query(150, ge=1, le=150)) -> dict:
    path = ROOT / "data/annotations/independent_50.csv" if independent else ROOT / "data/annotations/provisional_150.csv"
    fields = ("cause", "activity", "equipment", "missing_control")
    data = pd.read_csv(path, dtype=dict.fromkeys(fields, str), keep_default_na=False).head(limit)
    items = data[["summary_nr", "Abstract Text", "status"]].to_dict(orient="records")
    for item, (_, row) in zip(items, data.iterrows()):
        if item["status"] == "complete":
            item["saved_labels"] = {field: row[field] for field in fields}
    return {"items": items, "coded_fields_hidden": True}

@app.post("/api/v1/annotations")
def save_annotation(request: AnnotationRequest) -> dict:
    path = ROOT / "data/annotations/independent_50.csv" if request.independent else ROOT / "data/annotations/provisional_150.csv"
    data = pd.read_csv(path, dtype=str)
    mask = data["summary_nr"].astype(str) == str(request.record_id)
    if not mask.any():
        raise HTTPException(status_code=404, detail="Annotation task not found")
    data.loc[mask, "cause"] = "|".join(request.cause)
    data.loc[mask, "activity"] = "|".join(request.activity)
    data.loc[mask, "equipment"] = "|".join(request.equipment)
    data.loc[mask, "missing_control"] = "|".join(request.missing_control)
    data.loc[mask, "status"] = "complete"
    data.to_csv(path, index=False)
    return {"saved": True, "record_id": request.record_id, "independent": request.independent}
