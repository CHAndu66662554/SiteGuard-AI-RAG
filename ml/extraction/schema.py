from typing import Literal
from pydantic import BaseModel, Field, field_validator

CAUSES = ["fall_from_height", "fall_same_level", "struck_by", "caught_in_or_between", "electrocution", "equipment_related", "excavation_or_collapse", "fire_or_explosion", "hazardous_substance", "other", "unknown"]

class Evidence(BaseModel):
    quote: str = Field(default="", max_length=500)
    start: int | None = None
    end: int | None = None

class Extraction(BaseModel):
    cause: list[str] = Field(default_factory=lambda: ["unknown"])
    activity: list[str] = Field(default_factory=lambda: ["unknown"])
    equipment: list[str] = Field(default_factory=lambda: ["unknown"])
    missing_control: list[str] = Field(default_factory=lambda: ["unknown"])
    evidence: list[Evidence] = Field(default_factory=list)
    model_version: str = "deterministic-baseline"

    @field_validator("cause")
    @classmethod
    def valid_causes(cls, values: list[str]) -> list[str]:
        cleaned = [v.strip().lower() for v in values if v and v.strip()]
        return [v if v in CAUSES else "other" for v in cleaned] or ["unknown"]

    @field_validator("activity", "equipment", "missing_control")
    @classmethod
    def valid_values(cls, values: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(v.strip() for v in values if v and v.strip()))
        return cleaned or ["unknown"]

class Annotation(BaseModel):
    record_id: int
    cause: list[str]
    activity: list[str]
    equipment: list[str]
    missing_control: list[str]
    annotator_id: str
    independent: bool = False
