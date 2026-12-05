import json
from typing import Any
from .baseline import extract
from .schema import Extraction

PROMPT = """Extract cause, activity, equipment and missing_control from the construction accident narrative. Return JSON only with arrays for each field and an evidence array containing exact quotes. Use unknown when unsupported."""

def parse_output(raw: str, model_version: str = "qwen2.5-3b-instruct") -> Extraction:
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("No JSON object found")
    try:
        return Extraction.model_validate({**json.loads(raw[start:end + 1]), "model_version": model_version})
    except Exception as exc:
        raise ValueError(f"Invalid extraction JSON: {exc}") from exc

def extract_with_model(text: str, generator: Any | None = None) -> Extraction:
    if generator is None:
        return extract(text, model_version="deterministic-fallback-v1")
    raw = generator(PROMPT + "\nNarrative:\n" + text)
    return parse_output(raw)
