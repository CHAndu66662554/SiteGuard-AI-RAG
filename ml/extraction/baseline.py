import re
from collections import OrderedDict
from .schema import Extraction, Evidence

RULES = OrderedDict([
    ("fall_from_height", ["fell", "fall from", "falling from", "ladder", "scaffold", "roof"]),
    ("electrocution", ["electrocut", "shock", "energized", "power line"]),
    ("caught_in_or_between", ["caught", "entang", "pinched", "crushed", "amputat"]),
    ("struck_by", ["struck", "hit by", "struck-by", "falling object"]),
    ("excavation_or_collapse", ["trench", "excavat", "collapsed", "cave-in"]),
    ("fire_or_explosion", ["explosion", "fire", "burned", "welding"]),
    ("hazardous_substance", ["chemical", "asbestos", "fume", "exposure"]),
])
EQUIPMENT = ["crane", "forklift", "ladder", "scaffold", "drill", "saw", "press", "excavator", "truck", "conveyor"]

def _terms(text: str, words: list[str]) -> list[str]:
    low = text.lower()
    return [w for w in words if re.search(r"\b" + re.escape(w) + r"\b", low)]

def extract(text: str, model_version: str = "rules-v1") -> Extraction:
    low = text.lower()
    causes = [cause for cause, words in RULES.items() if any(w in low for w in words)] or ["unknown"]
    equipment = _terms(text, EQUIPMENT) or ["unknown"]
    activity = []
    for label, words in {"construction": ["construct", "building"], "roofing": ["roof"], "excavation": ["excavat", "trench"], "lifting": ["crane", "lift"], "welding": ["weld"], "demolition": ["demolish"]}.items():
        if any(w in low for w in words):
            activity.append(label)
    controls = []
    for label, words in {"fall protection": ["height", "ladder", "roof", "scaffold"], "machine guarding": ["press", "saw", "caught", "amputat"], "lockout tagout": ["energized", "electr", "maintenance"], "exclusion zone": ["crane", "struck", "falling object"], "trench protection": ["trench", "excavat"]}.items():
        if any(w in low for w in words):
            controls.append(label)
    quote = text[:300].strip()
    return Extraction(cause=causes, activity=activity or ["unknown"], equipment=equipment, missing_control=controls or ["unknown"], evidence=[Evidence(quote=quote)], model_version=model_version)
