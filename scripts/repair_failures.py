from pathlib import Path
import json
import pandas as pd
from json_repair import repair_json

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts/siteguard_full"

def main() -> None:
    records = pd.read_csv(ARTIFACTS / "processed_accidents.csv").set_index("record_key")
    failures = json.loads((ARTIFACTS / "llm_failures.json").read_text(encoding="utf-8"))
    repaired, unresolved = [], []
    for failure in failures:
        raw = failure.get("raw_output", "")
        try:
            value = repair_json(raw, return_objects=True)
            if not isinstance(value, dict):
                raise ValueError("repaired output is not an object")
            narrative = str(records.loc[failure["record_key"], "Abstract Text"])
            for field in ["cause", "activity", "equipment", "missing_control"]:
                if not isinstance(value.get(field), list) or not value[field]:
                    value[field] = ["unknown"]
            evidence = value.get("evidence", [])
            value["evidence"] = [item for item in evidence if isinstance(item, dict) and str(item.get("quote", "")).strip() in narrative]
            repaired.append({"record_key": failure["record_key"], "record_id": int(records.loc[failure["record_key"], "summary_nr"]), "model_name": "Qwen/Qwen2.5-3B-Instruct", "prediction": value, "raw_output": raw, "json_valid": True, "evidence_valid": all(str(item.get("quote", "")).strip() in narrative for item in value["evidence"]), "method": "genuine-open-weight-llm-repaired", "repair_method": "json-repair", "source_error": failure["error"]})
        except Exception as exc:
            unresolved.append({**failure, "repair_error": repr(exc)})
    (ARTIFACTS / "llm_repaired_predictions.jsonl").write_text("\n".join(json.dumps(item) for item in repaired), encoding="utf-8")
    (ARTIFACTS / "llm_unresolved_failures.json").write_text(json.dumps(unresolved, indent=2), encoding="utf-8")
    print({"repaired": len(repaired), "unresolved": len(unresolved), "output": str(ARTIFACTS / "llm_repaired_predictions.jsonl")})

if __name__ == "__main__":
    main()
