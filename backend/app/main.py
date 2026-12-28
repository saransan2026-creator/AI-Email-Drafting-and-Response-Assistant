from collections.abc import Iterator
from contextlib import asynccontextmanager
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from sqlalchemy import create_engine, exists, func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.generation import GenerationError, generate_bedrock_reply, generate_gemini_reply, generate_ollama_reply, generate_reply
from app.models import Draft, Generation, GenerationFailure
from app.schemas import DashboardRead, DraftCreate, DraftListItem, DraftListRead, DraftRead, GenerationEdit, GenerationRead, RecentReply, TrendPoint


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


DatabaseSession = Annotated[Session, Depends(get_session)]


def select_provider(config: Settings) -> str:
    if config.use_gemini is True:
        return "gemini"
    if config.use_aws_bedrock is True:
        return "bedrock"
    if config.use_aws_bedrock is False or (config.use_gemini is False and config.ai_provider == "gemini"):
        return "ollama"
    return config.ai_provider


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI):
        config = settings if settings is not None else Settings()
        engine = create_engine(config.postgres_url(), pool_pre_ping=True)
        application.state.session_factory = sessionmaker(engine, expire_on_commit=False)
        try:
            yield
        finally:
            engine.dispose()

    application = FastAPI(title="AI Email Drafting Assistant", lifespan=lifespan)

    def get_draft_or_404(draft_id: UUID, session: Session) -> Draft:
        draft = session.get(Draft, draft_id)
        if draft is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Draft not found")
        return draft

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/ready")
    def ready(session: DatabaseSession) -> dict[str, str]:
        try:
            session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Database unavailable") from None
        return {"status": "ready"}

    @application.post("/api/v1/drafts", response_model=DraftRead, status_code=status.HTTP_201_CREATED)
    def create_draft(payload: DraftCreate, session: DatabaseSession, response: Response) -> Draft:
        draft = Draft(**payload.model_dump())
        session.add(draft)
        session.commit()
        response.headers["Location"] = f"/api/v1/drafts/{draft.id}"
        return draft

    @application.get("/api/v1/drafts/{draft_id}", response_model=DraftRead)
    def get_draft(draft_id: UUID, session: DatabaseSession) -> Draft:
        return get_draft_or_404(draft_id, session)

    @application.put("/api/v1/drafts/{draft_id}", response_model=DraftRead)
    def update_draft(draft_id: UUID, payload: DraftCreate, session: DatabaseSession) -> Draft:
        draft = get_draft_or_404(draft_id, session)
        for field, value in payload.model_dump().items():
            setattr(draft, field, value)
        session.commit()
        return draft

    @application.get("/api/v1/drafts", response_model=DraftListRead)
    def list_drafts(
        session: DatabaseSession,
        status_filter: Literal["all", "pending", "completed"] = Query("all", alias="status"),
        limit: int = Query(20, ge=1, le=100),
        offset: int = Query(0, ge=0),
    ) -> DraftListRead:
        has_reply = exists(select(Generation.id).where(Generation.draft_id == Draft.id))
        condition = has_reply if status_filter == "completed" else ~has_reply if status_filter == "pending" else True
        total = session.scalar(select(func.count()).select_from(Draft).where(condition)) or 0
        drafts = session.execute(select(Draft, has_reply).where(condition).order_by(Draft.created_at.desc(), Draft.id.desc()).limit(limit).offset(offset))
        return DraftListRead(items=[
            DraftListItem(id=draft.id, subject=draft.subject, created_at=draft.created_at,
                          status="completed" if completed_flag else "pending")
            for draft, completed_flag in drafts
        ], total=total)

    @application.get("/api/v1/dashboard", response_model=DashboardRead)
    def dashboard(
        session: DatabaseSession,
        from_date: date | None = Query(None, alias="from"),
        to_date: date | None = Query(None, alias="to"),
    ) -> DashboardRead:
        today = datetime.now(timezone.utc).date()
        start = from_date or today - timedelta(days=6)
        end = to_date or today
        if end < start or (end - start).days > 365:
            raise HTTPException(422, "Choose a date range of up to 366 days in ascending order.")
        start_at = datetime.combine(start, time.min, timezone.utc)
        end_at = datetime.combine(end + timedelta(days=1), time.min, timezone.utc)
        today_at = datetime.combine(today, time.min, timezone.utc)
        tomorrow_at = today_at + timedelta(days=1)

        total_emails = session.scalar(select(func.count()).select_from(Draft)) or 0
        total_replies = session.scalar(select(func.count()).select_from(Generation)) or 0
        failed = session.scalar(select(func.count()).select_from(GenerationFailure)) or 0
        completed = session.scalar(select(func.count(func.distinct(Generation.draft_id)))) or 0
        today_replies = session.scalar(select(func.count()).select_from(Generation).where(
            Generation.created_at >= today_at, Generation.created_at < tomorrow_at,
        )) or 0

        provider_usage = {"ollama": 0, "bedrock": 0, "gemini": 0, "other": 0}
        for provider, count in session.execute(select(Generation.provider, func.count()).group_by(Generation.provider)):
            provider_usage[provider if provider in {"ollama", "bedrock", "gemini"} else "other"] += count

        utc_day = func.date(func.timezone("UTC", Generation.created_at))
        counts = {day: count for day, count in session.execute(select(utc_day, func.count()).where(
            Generation.created_at >= start_at, Generation.created_at < end_at,
        ).group_by(utc_day))}
        trend = [TrendPoint(date=(start + timedelta(days=index)).isoformat(),
                            count=counts.get(start + timedelta(days=index), 0))
                 for index in range((end - start).days + 1)]

        has_reply = exists(select(Generation.id).where(Generation.draft_id == Draft.id))
        recent_drafts = [DraftListItem(
            id=draft.id, subject=draft.subject, created_at=draft.created_at,
            status="completed" if completed_flag else "pending",
        ) for draft, completed_flag in session.execute(
            select(Draft, has_reply).order_by(Draft.created_at.desc(), Draft.id.desc()).limit(6)
        )]
        recent_replies = [RecentReply(
            id=reply.id, draft_id=reply.draft_id,
            subject=reply.edited_subject or reply.subject or draft_subject,
            provider=reply.provider or "unknown",
            status="edited" if reply.edited_body is not None or reply.edited_subject is not None else "generated",
            created_at=reply.created_at,
        ) for reply, draft_subject in session.execute(
            select(Generation, Draft.subject).join(Draft, Generation.draft_id == Draft.id)
            .order_by(Generation.created_at.desc(), Generation.id.desc()).limit(6)
        )]
        return DashboardRead(
            total_emails=total_emails, total_replies=total_replies, successful_generations=total_replies,
            failed_generations=failed, pending_drafts=total_emails - completed,
            completed_drafts=completed, today_replies=today_replies,
            provider_usage=provider_usage, trend=trend, recent_drafts=recent_drafts,
            recent_replies=recent_replies, trend_from=start.isoformat(), trend_to=end.isoformat(),
        )

    @application.post("/api/v1/drafts/{draft_id}/generate", response_model=GenerationRead, status_code=201)
    def create_generation(draft_id: UUID, session: DatabaseSession) -> Generation:
        draft = get_draft_or_404(draft_id, session)
        config = settings if settings is not None else Settings()
        provider = select_provider(config)
        try:
            if provider == "bedrock":
                reply = generate_bedrock_reply(draft, config)
                model_name = config.bedrock_model_id
            elif provider == "ollama":
                reply = generate_ollama_reply(draft, config.ollama_base_url, config.ollama_model)
                model_name = config.ollama_model
            elif provider == "gemini":
                if config.gemini_api_key is None or not config.gemini_api_key.get_secret_value():
                    raise GenerationError("Gemini API key is not configured in the backend.", 503)
                reply = generate_gemini_reply(draft, config.gemini_api_key.get_secret_value(), config.gemini_model)
                model_name = config.gemini_model
            else:
                if config.openai_api_key is None or not config.openai_api_key.get_secret_value():
                    raise GenerationError("AI provider key is not configured", 503)
                reply = generate_reply(draft, config.openai_api_key.get_secret_value(), config.openai_model)
                model_name = config.openai_model
        except GenerationError as error:
            session.add(GenerationFailure(draft_id=draft.id, provider=provider, status_code=error.status_code))
            session.commit()
            raise HTTPException(error.status_code, str(error)) from None
        generation = Generation(draft_id=draft.id, model_name=model_name, provider=provider, **reply.model_dump())
        session.add(generation)
        session.commit()
        return generation

    @application.get("/api/v1/drafts/{draft_id}/generations", response_model=list[GenerationRead])
    def list_generations(draft_id: UUID, session: DatabaseSession) -> list[Generation]:
        get_draft_or_404(draft_id, session)
        return list(session.scalars(select(Generation).where(Generation.draft_id == draft_id).order_by(Generation.created_at.desc(), Generation.id.desc())))

    @application.patch("/api/v1/drafts/{draft_id}/generations/{generation_id}", response_model=GenerationRead)
    def edit_generation(draft_id: UUID, generation_id: UUID, payload: GenerationEdit, session: DatabaseSession) -> Generation:
        get_draft_or_404(draft_id, session)
        generation = session.get(Generation, generation_id)
        if generation is None or generation.draft_id != draft_id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Reply not found")
        generation.edited_subject = payload.subject
        generation.edited_body = payload.body
        session.commit()
        return generation

    return application


app = create_app()
