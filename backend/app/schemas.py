from datetime import datetime
from enum import StrEnum
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator


class Tone(StrEnum):
    PROFESSIONAL = "professional"
    FRIENDLY = "friendly"
    FORMAL = "formal"
    CONCISE = "concise"
    EMPATHETIC = "empathetic"
    ASSERTIVE = "assertive"
    APOLOGETIC = "apologetic"


class Length(StrEnum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"


class DraftCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)] | None = None
    email_body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20_000)]
    instructions: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4_000)]
    tone: Tone = Tone.PROFESSIONAL
    length: Length = Length.MEDIUM

    @field_validator("subject", "email_body", "instructions")
    @classmethod
    def reject_null_character(cls, value: str | None) -> str | None:
        if value is not None and "\x00" in value:
            raise ValueError("Text cannot contain a null character")
        return value


class DraftRead(DraftCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
