import json
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from ml.data.pipeline import add_record_keys, load_dataset, stable_split
from ml.extraction.llm import parse_output
from ml.retrieval.hybrid import HybridRetriever, validate_quote
from backend.app import main

def test_duplicate_keys_preserve_distinct_rows():
    frame = pd.DataFrame({"summary_nr": [1, 1], "Abstract Text": ["first", "second"], "Degree of Injury": ["Fatal", "Fatal"], "Event type": ["Other", "Other"], "Construction End Use": ["Bridge", "Bridge"]})
    keyed = add_record_keys(frame)
    assert keyed.record_key.tolist() == ["1", "1__dup1"]
    assert keyed["Abstract Text"].tolist() == ["first", "second"]

def test_leakage_safe_split():
    frame = load_dataset("data/osha/OSHA HSE DATA_ALL ABSTRACTS 15-17_FINAL.csv")
    train, holdout = stable_split(frame)
    assert set(train.record_key).isdisjoint(set(holdout.record_key))

def test_invalid_json_is_rejected():
    with pytest.raises(ValueError):
        parse_output("not json")

def test_unsupported_quote_is_rejected():
    frame = pd.DataFrame({"summary_nr": [1], "Abstract Text": ["real narrative"]})
    assert not validate_quote(frame, 1, "invented quote")

def test_retrieval_has_dense_sparse_fusion_and_abstention():
    frame = pd.DataFrame({"summary_nr": [1, 2], "Abstract Text": ["worker fell from scaffold", "forklift struck worker"], "Event type": ["Fall", "Struck-by"], "Construction End Use": ["Bridge", "Warehouse"]})
    retriever = HybridRetriever(frame)
    assert len(retriever.search("scaffold fall", 1)) == 1
    assert retriever.search("unrelated phrase", 3, min_score=0.5) == []

def test_api_health_accident_and_assessment():
    client = TestClient(main.app)
    assert client.get("/api/v1/health").status_code == 200
    record_id = int(main.frame.iloc[0]["summary_nr"])
    assert client.get(f"/api/v1/accidents/{record_id}").status_code == 200
    response = client.post("/api/v1/assessments", json={"work_description": "bridge shuttering at height with crane"})
    assert response.status_code == 200
    for item in response.json()["results"]:
        assert main.retriever.frame.loc[main.retriever.frame.summary_nr == item["record_id"], "Abstract Text"].iloc[0].startswith(item["quote"][:20])

def test_phase4_artifact_and_evaluation_endpoints():
    client = TestClient(main.app)
    status = client.get("/api/v1/artifacts/status").json()
    assert status["llm_predictions"] >= 4823
    assert status["llm_failures"] >= 1
    assert client.get("/api/v1/evaluation/status").json()["status"] == "pending"
    assert len(client.get("/api/v1/retrieval/queries").json()["items"]) == 20

def test_annotation_submission_isolated_fixture(tmp_path, monkeypatch):
    template = pd.DataFrame({"summary_nr": [1], "Abstract Text": ["narrative"], "cause": [""], "activity": [""], "equipment": [""], "missing_control": [""], "status": ["pending"]})
    (tmp_path / "data/annotations").mkdir(parents=True)
    template.to_csv(tmp_path / "data/annotations/provisional_150.csv", index=False)
    template.to_csv(tmp_path / "data/annotations/independent_50.csv", index=False)
    monkeypatch.setattr(main, "ROOT", tmp_path)
    client = TestClient(main.app)
    payload = {"record_id": 1, "cause": ["unknown"], "activity": ["unknown"], "equipment": ["unknown"], "missing_control": ["unknown"], "annotator_id": "fixture"}
    assert client.post("/api/v1/annotations", json=payload).status_code == 200
    assert client.get("/api/v1/annotations/progress").json()["completed"] == 1
    saved_task = client.get("/api/v1/annotations/tasks").json()["items"][0]
    assert saved_task["saved_labels"]["cause"] == "unknown"
    assert "saved_labels" not in client.get("/api/v1/annotations/tasks?independent=true").json()["items"][0]
    assert pd.read_csv(tmp_path / "data/annotations/independent_50.csv").iloc[0]["status"] == "pending"


def test_retrieval_saves_complete_ratings_by_record_key(tmp_path, monkeypatch):
    annotations = tmp_path / "data/annotations"
    annotations.mkdir(parents=True)
    query = "Working at height on a building roof"
    (annotations / "retrieval_queries.csv").write_text(f"query_id,query\n1,{query}\n", encoding="utf-8")
    path = annotations / "retrieval_judgments.jsonl"
    path.write_text('{"query_id": 1, "relevant_record_ids": [], "annotator_id": "reviewer"}\n', encoding="utf-8")
    monkeypatch.setattr(main, "ROOT", tmp_path)
    client = TestClient(main.app)
    assert client.get("/api/v1/retrieval/judgments").json()["items"] == {}

    pool = client.get("/api/v1/retrieval/pool", params={"query": query}).json()["items"]
    hybrid = [item for item in pool if item["method"] == "hybrid"]
    assert [item["record_id"] for item in hybrid] == [item.record_id for item in main.retriever.search(query)]
    records = {item["record_key"]: item["record_id"] for item in pool}
    key = next(iter(records))
    payload = {"query_id": 1, "annotator_id": "reviewer", "ratings": {}}
    assert client.post("/api/v1/retrieval/judgments", json=payload).status_code == 422

    ratings = dict.fromkeys(records, "not_relevant")
    ratings[key] = "partial"
    assert client.post("/api/v1/retrieval/judgments", json={**payload, "ratings": ratings}).json()["saved"]
    assert client.get("/api/v1/retrieval/judgments").json()["items"] == {"1": ratings}
    assert client.get("/api/v1/retrieval/judgments?annotator_id=other").json()["items"] == {}
    assert json.loads(path.read_text(encoding="utf-8").splitlines()[-1])["relevant_record_ids"] == [records[key]]

    all_negative = dict.fromkeys(records, "not_relevant")
    assert client.post("/api/v1/retrieval/judgments", json={**payload, "ratings": all_negative}).json()["saved"]
    assert client.get("/api/v1/retrieval/judgments").json()["items"] == {"1": all_negative}
    assert json.loads(path.read_text(encoding="utf-8").splitlines()[-1])["relevant_record_ids"] == []
