from collections.abc import Iterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.models import Draft
from app.schemas import DraftCreate, DraftRead


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


DatabaseSession = Annotated[Session, Depends(get_session)]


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
        draft = session.get(Draft, draft_id)
        if draft is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Draft not found")
        return draft

    return application


app = create_app()
