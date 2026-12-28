from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, JSON, String, Text, Uuid, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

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
    generations: Mapped[list["Generation"]] = relationship(back_populates="draft")


class Generation(Base):
    __tablename__ = "generations"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    draft_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("drafts.id", ondelete="CASCADE"), nullable=False, index=True)
    subject: Mapped[str | None] = mapped_column(String(255))
    body: Mapped[str] = mapped_column(Text)
    edited_subject: Mapped[str | None] = mapped_column(String(255))
    edited_body: Mapped[str | None] = mapped_column(Text)
    warnings: Mapped[list[str]] = mapped_column(JSON, default=list)
    model_name: Mapped[str] = mapped_column(String(100))
    provider: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    draft: Mapped[Draft] = relationship(back_populates="generations")


class GenerationFailure(Base):
    __tablename__ = "generation_failures"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    draft_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("drafts.id", ondelete="CASCADE"), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(20))
    status_code: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
