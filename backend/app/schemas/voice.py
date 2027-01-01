from typing import Literal

from pydantic import BaseModel

FIELD_NAMES = (
    "full_name", "date_of_birth", "gender", "phone_number", "email",
    "address", "city", "state", "pin_code", "occupation",
    "land_area_acres", "crop", "survey_number",
)


class ExtractedField(BaseModel):
    value: str = ""
    status: Literal["confident", "needs_review", "missing"] = "missing"
    note: str = ""


class ExtractionResult(BaseModel):
    full_name: ExtractedField = ExtractedField()
    date_of_birth: ExtractedField = ExtractedField()
    gender: ExtractedField = ExtractedField()
    phone_number: ExtractedField = ExtractedField()
    email: ExtractedField = ExtractedField()
    address: ExtractedField = ExtractedField()
    city: ExtractedField = ExtractedField()
    state: ExtractedField = ExtractedField()
    pin_code: ExtractedField = ExtractedField()
    occupation: ExtractedField = ExtractedField()
    land_area_acres: ExtractedField = ExtractedField()
    crop: ExtractedField = ExtractedField()
    survey_number: ExtractedField = ExtractedField()


class VoiceResult(BaseModel):
    selected_language: str
    detected_language: str
    detected_language_probability: float
    transcription: str
    translation: str
    fields: ExtractionResult
    warnings: list[str] = []
