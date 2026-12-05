import glob
import json
import re
import time
from pathlib import Path
import pandas as pd
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_NAME = "Qwen/Qwen2.5-3B-Instruct"
SYSTEM = "Extract construction accident cause, activity, equipment and missing_control. Return JSON only with arrays for each field and evidence as exact narrative quotes. Use unknown when unsupported."

def parse_json(text, narrative):
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("model output did not contain JSON")
    value = json.loads(text[start:end + 1])
    for field in ["cause", "activity", "equipment", "missing_control"]:
        if not isinstance(value.get(field), list) or not value[field]:
            value[field] = ["unknown"]
    evidence = value.get("evidence", [])
    if not isinstance(evidence, list):
        raise ValueError("evidence is not a list")
    value["evidence"] = [x for x in evidence if isinstance(x, dict) and str(x.get("quote", "")).strip() in narrative]
    value["model_version"] = MODEL_NAME
    return value

def generate(model, tokenizer, narrative):
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": narrative}]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=220, do_sample=False, pad_token_id=tokenizer.eos_token_id)
    text = tokenizer.decode(output[0][inputs.input_ids.shape[1]:], skip_special_tokens=True)
    return text

def main():
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable; genuine LLM smoke test cannot proceed")
    paths = glob.glob("/kaggle/input/**/*.csv", recursive=True)
    source = next(p for p in paths if "osha" in p.lower())
    frame = pd.read_csv(source).drop_duplicates("summary_nr").head(10)
    print("model_name:", MODEL_NAME)
    print("torch_version:", torch.__version__)
    print("cuda_device:", torch.cuda.get_device_name(0))
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, torch_dtype=torch.float16, device_map="auto")
    parameters = sum(p.numel() for p in model.parameters())
    print("parameter_count:", parameters)
    print("model_device:", model.device)
    torch.cuda.reset_peak_memory_stats()
    rows = []
    started = time.perf_counter()
    for _, row in frame.iterrows():
        raw = generate(model, tokenizer, str(row["Abstract Text"]))
        parsed = parse_json(raw, str(row["Abstract Text"]))
        rows.append({"record_id": int(row["summary_nr"]), "raw": raw, "prediction": parsed, "method": "qwen2.5-3b-instruct"})
        print("record_id:", int(row["summary_nr"]), "json_valid:", True, "evidence_count:", len(parsed["evidence"]))
    elapsed = time.perf_counter() - started
    output = Path("/kaggle/working/siteguard_qwen_smoke.jsonl")
    output.write_text("\n".join(json.dumps(x) for x in rows), encoding="utf-8")
    print("generated_records:", len(rows))
    print("seconds:", round(elapsed, 2))
    print("records_per_second:", round(len(rows) / elapsed, 4))
    print("peak_gpu_memory_gib:", round(torch.cuda.max_memory_allocated() / 1024 ** 3, 3))
    print("LLM_SMOKE_STATUS: PASS")

if __name__ == "__main__":
    main()
