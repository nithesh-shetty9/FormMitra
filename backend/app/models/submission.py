from datetime import date, datetime
from uuid import uuid4

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models import user  # noqa: F401  (owner_id refers to users)


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (
        CheckConstraint("original_language IN ('kn','te','ta','ml')", name="ck_language"),
        CheckConstraint("gender IS NULL OR gender IN ('Male','Female','Other')", name="ck_gender"),
        CheckConstraint("phone_number IS NULL OR phone_number ~ '^[6-9][0-9]{9}$'", name="ck_phone"),
        CheckConstraint("pin_code IS NULL OR pin_code ~ '^[1-9][0-9]{5}$'", name="ck_pin"),
        CheckConstraint("length(trim(full_name)) > 0", name="ck_name"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL", name="fk_submissions_owner"), index=True)
    idempotency_key: Mapped[str] = mapped_column(String(36), unique=True, nullable=False, default=lambda: str(uuid4()))
    original_language: Mapped[str] = mapped_column(String(2))
    original_transcription: Mapped[str] = mapped_column(Text, default="")
    english_translation: Mapped[str] = mapped_column(Text, default="")
    full_name: Mapped[str] = mapped_column(String(120))
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    gender: Mapped[str | None] = mapped_column(String(10))
    phone_number: Mapped[str | None] = mapped_column(String(10))
    email: Mapped[str | None] = mapped_column(String(254))
    address: Mapped[str | None] = mapped_column(String(500))
    city: Mapped[str | None] = mapped_column(String(80))
    state: Mapped[str | None] = mapped_column(String(80))
    pin_code: Mapped[str | None] = mapped_column(String(6))
    occupation: Mapped[str | None] = mapped_column(String(100))
    land_area_acres: Mapped[float | None] = mapped_column(Numeric(9, 3, asdecimal=False))
    crop: Mapped[str | None] = mapped_column(String(80))
    survey_number: Mapped[str | None] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
