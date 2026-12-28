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


class GeneratedReply(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)] | None
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)]
    warnings: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]]


class GenerationRead(GeneratedReply):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    draft_id: UUID
    model_name: str
    provider: str | None
    created_at: datetime
    edited_subject: str | None
    edited_body: str | None


class GenerationEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)] | None
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)]


class DraftListItem(BaseModel):
    id: UUID
    subject: str | None
    created_at: datetime
    status: str


class DraftListRead(BaseModel):
    items: list[DraftListItem]
    total: int


class RecentReply(BaseModel):
    id: UUID
    draft_id: UUID
    subject: str | None
    provider: str
    status: str
    created_at: datetime


class TrendPoint(BaseModel):
    date: str
    count: int


class DashboardRead(BaseModel):
    total_emails: int
    total_replies: int
    successful_generations: int
    failed_generations: int
    pending_drafts: int
    completed_drafts: int
    today_replies: int
    provider_usage: dict[str, int]
    trend: list[TrendPoint]
    recent_drafts: list[DraftListItem]
    recent_replies: list[RecentReply]
    trend_from: str
    trend_to: str
