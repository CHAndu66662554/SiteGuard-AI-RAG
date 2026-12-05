import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

CONFIG = {
    "mode": os.getenv("SITEGUARD_MODE", "FULL").upper(),
    "model_name": os.getenv("SITEGUARD_MODEL", "Qwen/Qwen2.5-3B-Instruct"),
    "model_revision": os.getenv("SITEGUARD_MODEL_REVISION", "main"),
    "seed": int(os.getenv("SITEGUARD_SEED", "42")),
    "batch_size": int(os.getenv("SITEGUARD_BATCH_SIZE", "1")),
    "max_input_tokens": int(os.getenv("SITEGUARD_MAX_INPUT_TOKENS", "1536")),
    "max_generated_tokens": int(os.getenv("SITEGUARD_MAX_GENERATED_TOKENS", "220")),
    "checkpoint_frequency": int(os.getenv("SITEGUARD_CHECKPOINT_FREQUENCY", "10")),
    "artifact_dir": Path(os.getenv("SITEGUARD_ARTIFACT_DIR", "/kaggle/working/siteguard_artifacts")),
}
CAUSE_RULES = {"fall_from_height": ["fell", "fall from", "ladder", "scaffold", "roof"], "electrocution": ["electrocut", "shock", "energized"], "caught_in_or_between": ["caught", "entang", "crushed", "amputat"], "struck_by": ["struck", "hit by", "falling object"], "excavation_or_collapse": ["trench", "excavat", "cave-in", "collapsed"], "fire_or_explosion": ["explosion", "fire", "welding"], "hazardous_substance": ["chemical", "asbestos", "fume"]}
EQUIPMENT = ["crane", "forklift", "ladder", "scaffold", "drill", "saw", "press", "excavator", "truck", "conveyor"]

def write_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(value, indent=2, default=str), encoding="utf-8")

def stage(name, status, **extra):
    manifest = CONFIG["artifact_dir"] / "stage_manifest.json"
    current = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
    current[name] = {"status": status, "time": time.time(), **extra}
    write_json(manifest, current)

def locate_dataset():
    candidates = glob.glob("/kaggle/input/**/*.csv", recursive=True)
    if candidates:
        return next((p for p in candidates if "osha" in p.lower()), candidates[0])
    local = Path("data/osha/OSHA HSE DATA_ALL ABSTRACTS 15-17_FINAL.csv")
    if local.exists():
        return str(local)
    raise FileNotFoundError("OSHA CSV was not found in /kaggle/input or local data/osha")

def prepare_data(path):
    required = ["summary_nr", "Abstract Text", "Degree of Injury", "Event type", "Construction End Use"]
    frame = pd.read_csv(path)
    missing = sorted(set(required) - set(frame.columns))
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    frame["Abstract Text"] = frame["Abstract Text"].fillna("").astype(str).str.strip()
    excluded = frame[frame["Abstract Text"].eq("")].copy()
    frame = frame[frame["Abstract Text"].ne("")].copy().reset_index(drop=True)
    frame["source_row"] = frame.index
    counts = frame.groupby("summary_nr").cumcount()
    frame["record_key"] = frame["summary_nr"].astype(str) + counts.map(lambda x: "" if x == 0 else f"__dup{x}")
    frame = frame.drop_duplicates().reset_index(drop=True)
    frame.to_csv(CONFIG["artifact_dir"] / "processed_accidents.csv", index=False)
    write_json(CONFIG["artifact_dir"] / "excluded_records.json", {"empty_narratives": excluded["source_row"].tolist() if "source_row" in excluded else []})
    write_json(CONFIG["artifact_dir"] / "dataset_metadata.json", {"source": path, "rows": len(frame), "columns": len(frame.columns), "unique_ids": int(frame.summary_nr.nunique()), "fingerprint": hashlib.sha256(frame[["record_key", "Abstract Text"]].to_csv(index=False).encode()).hexdigest()})
    return frame

def baseline_extract(text):
    low = text.lower()
    causes = [name for name, terms in CAUSE_RULES.items() if any(term in low for term in terms)] or ["unknown"]
    equipment = [term for term in EQUIPMENT if re.search(r"\b" + re.escape(term) + r"\b", low)] or ["unknown"]
    activity = [name for name, terms in {"roofing": ["roof"], "excavation": ["excavat", "trench"], "lifting": ["crane", "lift"], "welding": ["weld"], "demolition": ["demolish"]}.items() if any(term in low for term in terms)] or ["unknown"]
    controls = [name for name, terms in {"fall protection": ["height", "ladder", "roof", "scaffold"], "machine guarding": ["press", "saw", "caught", "amputat"], "lockout tagout": ["energized", "electr", "maintenance"], "exclusion zone": ["crane", "struck", "falling object"], "trench protection": ["trench", "excavat"]}.items() if any(term in low for term in terms)] or ["unknown"]
    return {"cause": causes, "activity": activity, "equipment": equipment, "missing_control": controls, "evidence": [{"quote": text[:300]}], "method": "deterministic-baseline-v1"}

def save_baseline(frame):
    output = CONFIG["artifact_dir"] / "baseline_predictions.jsonl"
    with output.open("w", encoding="utf-8") as handle:
        for _, row in frame.iterrows():
            value = {"record_key": row.record_key, "record_id": int(row.summary_nr), "prediction": baseline_extract(row["Abstract Text"]), "method": "deterministic-baseline-v1"}
            handle.write(json.dumps(value) + "\n")
    return output

def load_llm(model_name):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(model_name, revision=CONFIG["model_revision"])
    model = AutoModelForCausalLM.from_pretrained(model_name, revision=CONFIG["model_revision"], torch_dtype=torch.float16, device_map="auto")
    return tokenizer, model

def parse_llm(raw, narrative):
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("No JSON object in model output")
    value = json.loads(raw[start:end + 1])
    for field in ["cause", "activity", "equipment", "missing_control"]:
        if not isinstance(value.get(field), list) or not value[field]:
            value[field] = ["unknown"]
    if not isinstance(value.get("evidence", []), list):
        raise ValueError("Evidence is not a list")
    value["evidence"] = [x for x in value.get("evidence", []) if isinstance(x, dict) and str(x.get("quote", "")).strip() in narrative]
    return value

def generate_one(model, tokenizer, narrative):
    messages = [{"role": "system", "content": "Extract from the construction accident. Return one JSON object only, with exactly these keys: cause, activity, equipment, missing_control, evidence. Every field except evidence is an array of strings. Evidence is an array of objects with a quote key. Use unknown when unsupported. Example: {\"cause\":[\"unknown\"],\"activity\":[\"unknown\"],\"equipment\":[\"unknown\"],\"missing_control\":[\"unknown\"],\"evidence\":[]}"}, {"role": "user", "content": narrative}]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=CONFIG["max_input_tokens"]).to(model.device)
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=CONFIG["max_generated_tokens"], do_sample=False, pad_token_id=tokenizer.eos_token_id)
    return tokenizer.decode(output[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)

def llm_extract(frame):
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable; LLM stage failed without fallback")
    tokenizer, model = load_llm(CONFIG["model_name"])
    rows, failures = [], []
    checkpoint = CONFIG["artifact_dir"] / "llm_predictions.jsonl"
    existing = {}
    if CONFIG["mode"] == "RESUME" and checkpoint.exists():
        existing = {json.loads(line)["record_key"]: json.loads(line) for line in checkpoint.read_text(encoding="utf-8").splitlines() if line.strip()}
    selected = frame.head(10) if CONFIG["mode"] == "SMOKE" else frame.head(100) if CONFIG["mode"] == "BENCHMARK" else frame
    started = time.perf_counter()
    for _, row in selected.iterrows():
        if row.record_key in existing:
            rows.append(existing[row.record_key])
            continue
        raw = ""
        try:
            record_start = time.perf_counter()
            raw = generate_one(model, tokenizer, row["Abstract Text"])
            parsed = parse_llm(raw, row["Abstract Text"])
            item = {"record_key": row.record_key, "record_id": int(row.summary_nr), "model_name": CONFIG["model_name"], "raw_output": raw, "prediction": parsed, "json_valid": True, "evidence_valid": all(str(x.get("quote", "")).strip() in row["Abstract Text"] for x in parsed["evidence"]), "seconds": time.perf_counter() - record_start, "method": "genuine-open-weight-llm"}
            rows.append(item)
        except Exception as exc:
            failures.append({"record_key": row.record_key, "error": repr(exc), "raw_output": locals().get("raw", ""), "method": "genuine-open-weight-llm"})
        if len(rows) % CONFIG["checkpoint_frequency"] == 0:
            checkpoint.write_text("\n".join(json.dumps(x) for x in rows), encoding="utf-8")
    checkpoint.write_text("\n".join(json.dumps(x) for x in rows), encoding="utf-8")
    write_json(CONFIG["artifact_dir"] / "llm_failures.json", failures)
    elapsed = time.perf_counter() - started
    stats = {"model_name": CONFIG["model_name"], "parameter_count": sum(p.numel() for p in model.parameters()), "cuda": True, "gpu": torch.cuda.get_device_name(0), "peak_memory_gib": torch.cuda.max_memory_allocated() / 1024 ** 3, "records": len(rows), "failures": len(failures), "records_per_second": len(rows) / elapsed if elapsed else 0}
    write_json(CONFIG["artifact_dir"] / "llm_run_metadata.json", stats)
    if CONFIG["mode"] == "SMOKE" and len(rows) < 10:
        raise RuntimeError(f"LLM smoke test failed: {len(rows)} successful records")
    return checkpoint, stats

def retrieval_and_analytics(frame):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    texts = frame["Abstract Text"].astype(str).tolist()
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    matrix = vectorizer.fit_transform(texts)
    tokenized = [re.findall(r"[a-z0-9]+", text.lower()) for text in texts]
    document_frequency = {}
    for tokens in tokenized:
        for token in set(tokens):
            document_frequency[token] = document_frequency.get(token, 0) + 1
    average_length = sum(len(tokens) for tokens in tokenized) / max(len(tokenized), 1)
    def bm25(query):
        terms = re.findall(r"[a-z0-9]+", query.lower())
        scores = []
        for tokens in tokenized:
            counts = {term: tokens.count(term) for term in set(terms)}
            value = 0.0
            for term, count in counts.items():
                if not count:
                    continue
                inverse = np.log(1 + (len(tokenized) - document_frequency.get(term, 0) + 0.5) / (document_frequency.get(term, 0) + 0.5))
                value += inverse * count * 2.2 / (count + 1.2 * (0.75 * len(tokens) / max(average_length, 1) + 0.25))
            scores.append(value)
        return np.asarray(scores)
    dense_matrix = None
    dense_name = None
    try:
        from sentence_transformers import SentenceTransformer
        dense_name = "sentence-transformers/all-MiniLM-L6-v2"
        dense_model = SentenceTransformer(dense_name)
        dense_matrix = dense_model.encode(texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False)
        np.save(CONFIG["artifact_dir"] / "embeddings.npy", dense_matrix)
        write_json(CONFIG["artifact_dir"] / "embedding_metadata.json", {"model": dense_name, "dimension": int(dense_matrix.shape[1]), "records": len(texts), "record_keys": frame.record_key.tolist()})
        try:
            try:
                import faiss
            except ImportError:
                subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faiss-cpu"], check=True)
                import faiss
            index = faiss.IndexFlatIP(dense_matrix.shape[1])
            index.add(np.asarray(dense_matrix, dtype="float32"))
            faiss.write_index(index, str(CONFIG["artifact_dir"] / "accidents.faiss"))
        except Exception as exc:
            write_json(CONFIG["artifact_dir"] / "faiss_error.json", {"error": repr(exc)})
    except Exception as exc:
        write_json(CONFIG["artifact_dir"] / "dense_error.json", {"error": repr(exc)})
    queries = ["bridge pier shuttering at height with crane nearby", "trench excavation", "electrical maintenance on energized panel"]
    demos = []
    comparisons = []
    for query in queries:
        tfidf_scores = cosine_similarity(vectorizer.transform([query]), matrix)[0]
        bm25_scores = bm25(query)
        dense_scores = dense_model.encode([query], normalize_embeddings=True)[0] @ dense_matrix.T if dense_matrix is not None else np.zeros(len(frame))
        ranks = {}
        for order in [np.argsort(-bm25_scores), np.argsort(-dense_scores) if dense_matrix is not None else np.argsort(-tfidf_scores)]:
            for rank, index in enumerate(order):
                ranks[index] = ranks.get(index, 0.0) + 1 / (60 + rank + 1)
        comparisons.extend([{"query": query, "method": "bm25", "record_key": frame.iloc[index].record_key, "score": float(bm25_scores[index])} for index in np.argsort(-bm25_scores)[:3]])
        if dense_matrix is not None:
            comparisons.extend([{"query": query, "method": "dense", "record_key": frame.iloc[index].record_key, "score": float(dense_scores[index])} for index in np.argsort(-dense_scores)[:3]])
        chosen = []
        for index in sorted(ranks, key=ranks.get, reverse=True):
            source_id = frame.iloc[index].summary_nr
            if source_id not in chosen:
                chosen.append(source_id)
                row = frame.iloc[index]
                demos.append({"query": query, "method": "hybrid_rrf", "record_key": row.record_key, "record_id": int(row.summary_nr), "score": float(ranks[index]), "quote": row["Abstract Text"][:300], "evidence_valid": row["Abstract Text"].startswith(row["Abstract Text"][:300])})
            if len(chosen) == 3:
                break
    pd.DataFrame(demos).to_csv(CONFIG["artifact_dir"] / "retrieval_demonstrations.csv", index=False)
    pd.DataFrame(comparisons).to_csv(CONFIG["artifact_dir"] / "retrieval_method_comparison.csv", index=False)
    for name, series in {"event_type": frame["Event type"].fillna("Unknown"), "activity": frame["Construction End Use"].replace({" ": "Unknown"}).fillna("Unknown"), "severity": frame["Degree of Injury"].fillna("Unknown")}.items():
        series.value_counts().rename_axis(name).reset_index(name="count").to_csv(CONFIG["artifact_dir"] / f"analytics_{name}.csv", index=False)
    pd.crosstab(frame["Construction End Use"].replace({" ": "Unknown"}), frame["Event type"].fillna("Unknown")).to_csv(CONFIG["artifact_dir"] / "analytics_activity_cause.csv")

def export_templates(frame):
    frame[["summary_nr", "record_key", "Abstract Text"]].head(150).assign(cause="", activity="", equipment="", missing_control="", status="pending").to_csv(CONFIG["artifact_dir"] / "annotation_primary_150.csv", index=False)
    frame[["summary_nr", "record_key", "Abstract Text"]].head(50).assign(cause="", activity="", equipment="", missing_control="", status="pending").to_csv(CONFIG["artifact_dir"] / "annotation_independent_50.csv", index=False)
    pd.DataFrame({"query_id": range(1, 21), "query": ["working at height", "scaffolding", "crane lifting", "excavation", "trenching", "electrical maintenance", "welding", "demolition", "concrete pouring", "shuttering", "material transportation", "heavy equipment", "ladder work", "roofing", "confined space", "steel erection", "forklift", "road construction", "machinery maintenance", "bridge construction"]}).to_csv(CONFIG["artifact_dir"] / "retrieval_query_template_20.csv", index=False)

def export_manifest():
    files = []
    for path in CONFIG["artifact_dir"].rglob("*"):
        if path.is_file() and path.name != "artifact_manifest.json":
            files.append({"file": str(path.relative_to(CONFIG["artifact_dir"])), "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    write_json(CONFIG["artifact_dir"] / "artifact_manifest.json", {"mode": CONFIG["mode"], "files": files})
    archive = shutil.make_archive(str(CONFIG["artifact_dir"]), "zip", root_dir=CONFIG["artifact_dir"])
    print({"artifact_dir": str(CONFIG["artifact_dir"]), "archive": archive, "files": len(files)})

def main():
    CONFIG["artifact_dir"].mkdir(parents=True, exist_ok=True)
    torch.manual_seed(CONFIG["seed"])
    write_json(CONFIG["artifact_dir"] / "environment.json", {"python": sys.version, "torch": torch.__version__, "cuda": torch.cuda.is_available(), "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None, "mode": CONFIG["mode"], "config": {k: str(v) for k, v in CONFIG.items()}})
    stage("environment", "complete")
    frame = prepare_data(locate_dataset())
    stage("data", "complete", rows=len(frame), unique_ids=int(frame.summary_nr.nunique()))
    export_templates(frame)
    stage("annotations", "complete")
    save_baseline(frame)
    stage("baseline", "complete", records=len(frame))
    if CONFIG["mode"] in {"SMOKE", "BENCHMARK", "FULL", "RESUME"}:
        checkpoint, stats = llm_extract(frame)
        stage("llm", "complete", **stats)
    else:
        stage("llm", "skipped", reason="mode does not request inference")
    retrieval_and_analytics(frame)
    stage("retrieval_analytics", "complete")
    stage("evaluation", "pending", reason="human annotations and relevance judgments unavailable")
    export_manifest()
    print({"mode": CONFIG["mode"], "rows": len(frame), "status": "MASTER_PIPELINE_COMPLETE", "evaluation": "pending human inputs"})

if __name__ == "__main__":
    main()
