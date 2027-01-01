import re
from datetime import date, datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.privacy import mask_aadhaar

Language = Literal["kn", "te", "ta", "ml"]
Gender = Literal["Male", "Female", "Other"]


def normalize_phone(value: str) -> str:
    """Return a 10 digit Indian mobile number, or raise ValueError."""
    digits = re.sub(r"[\s\-().]", "", value)
    digits = re.sub(r"^(\+91|0091|91(?=\d{10}$)|0(?=\d{10}$))", "", digits)
    if not re.fullmatch(r"[6-9][0-9]{9}", digits):
        raise ValueError("Enter a 10 digit Indian mobile number starting with 6-9.")
    return digits


def normalize_pin(value: str) -> str:
    digits = re.sub(r"[\s\-]", "", value)
    if not re.fullmatch(r"[1-9][0-9]{5}", digits):
        raise ValueError("PIN code must be 6 digits and cannot start with 0.")
    return digits


class SubmissionCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    original_language: Language
    idempotency_key: str = Field(default_factory=lambda: str(uuid4()), min_length=36, max_length=36)
    original_transcription: str = Field("", max_length=10000)
    english_translation: str = Field("", max_length=10000)
    full_name: str = Field(min_length=1, max_length=120)
    date_of_birth: date | None = None
    gender: Gender | None = None
    phone_number: str | None = None
    email: EmailStr | None = None
    address: str | None = Field(None, max_length=500)
    city: str | None = Field(None, max_length=80)
    state: str | None = Field(None, max_length=80)
    pin_code: str | None = None
    occupation: str | None = Field(None, max_length=100)
    land_area_acres: float | None = Field(None, gt=0, le=100000)
    crop: str | None = Field(None, max_length=80)
    survey_number: str | None = Field(None, max_length=40)

    @field_validator("idempotency_key")
    @classmethod
    def valid_idempotency_key(cls, value):
        try:
            parsed = UUID(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("Idempotency key must be a valid UUID.") from exc
        if str(parsed) != value.lower():
            raise ValueError("Idempotency key must use canonical UUID format.")
        return str(parsed)

    @field_validator(
        "date_of_birth", "gender", "phone_number", "email", "address",
        "city", "state", "pin_code", "occupation", "land_area_acres", "crop",
        "survey_number", mode="before",
    )
    @classmethod
    def blank_to_none(cls, value):
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator("original_transcription", "english_translation", "address", "occupation")
    @classmethod
    def no_full_aadhaar(cls, value):
        return mask_aadhaar(value) if value else value

    @field_validator("date_of_birth")
    @classmethod
    def plausible_date(cls, value):
        if value and not date(1900, 1, 1) <= value <= date.today():
            raise ValueError("Date of birth must be between 1900 and today.")
        return value

    @field_validator("phone_number")
    @classmethod
    def valid_phone(cls, value):
        return normalize_phone(value) if value else None

    @field_validator("pin_code")
    @classmethod
    def valid_pin(cls, value):
        return normalize_pin(value) if value else None


class SubmissionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    idempotency_key: str
    original_language: str
    original_transcription: str
    english_translation: str
    full_name: str
    date_of_birth: date | None
    gender: str | None
    phone_number: str | None
    email: str | None
    address: str | None
    city: str | None
    state: str | None
    pin_code: str | None
    occupation: str | None
    land_area_acres: float | None
    crop: str | None
    survey_number: str | None
    created_at: datetime
    updated_at: datetime


class SubmissionList(BaseModel):
    items: list[SubmissionRead]
    total: int
    limit: int
    offset: int
