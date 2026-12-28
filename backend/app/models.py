from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Enum, String, Text, Uuid, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.schemas import Length, Tone


class Base(DeclarativeBase):
    pass


class Draft(Base):
    __tablename__ = "drafts"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    subject: Mapped[str | None] = mapped_column(String(255))
    email_body: Mapped[str] = mapped_column(Text)
    instructions: Mapped[str] = mapped_column(Text)
    tone: Mapped[Tone] = mapped_column(
        Enum(Tone, values_callable=list, native_enum=False, create_constraint=True, name="draft_tone"),
    )
    length: Mapped[Length] = mapped_column(
        Enum(Length, values_callable=list, native_enum=False, create_constraint=True, name="draft_length"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(),
    )
