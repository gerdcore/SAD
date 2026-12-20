import hmac
import os
from contextlib import asynccontextmanager
from datetime import datetime
from uuid import UUID
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy import text
from .db import make_engine
from .domain import PublicationError
from .policies import AccessPolicy
from .seed import PUBLISHER, AUTHOR, INACTIVE
from .service import PublicationService, SystemClock
from .uow import SqlAlchemyUnitOfWork


class ReleaseResponse(BaseModel):
    release_id: UUID
    version_id: UUID
    publisher_id: UUID
    released_at: datetime
    created: bool
    notification_status: str = "recorded_in_outbox"


def create_app(database_url: str | None = None, tokens: dict[str, UUID] | None = None):
    engine = make_engine(
        database_url or os.getenv("DATABASE_URL", "sqlite+pysqlite:///./publisher.db")
    )
    configured_tokens = (
        tokens
        if tokens is not None
        else {
            os.getenv("PUBLISHER_TOKEN", "demo-publisher-token"): PUBLISHER,
            os.getenv("AUTHOR_TOKEN", "demo-author-token"): AUTHOR,
            os.getenv("INACTIVE_TOKEN", "demo-inactive-token"): INACTIVE,
        }
    )
    if len(configured_tokens) != 3 and tokens is None:
        raise ValueError("Демонстрационные токены разных аккаунтов должны отличаться")

    @asynccontextmanager
    async def lifespan(app):
        yield
        engine.dispose()

    app = FastAPI(
        title="ПАПС ЛР-3: выпуск бета-главы",
        version="1.0",
        lifespan=lifespan,
        description="Учебный UC-12. Перед запуском выполните python -m publisher.seed. "
        "Локальные демонстрационные токены приведены в README.",
    )
    app.state.engine = engine
    bearer = HTTPBearer(auto_error=False)
    service = PublicationService(
        lambda: SqlAlchemyUnitOfWork(engine), AccessPolicy(), SystemClock()
    )

    def current_actor(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    ) -> UUID:
        if credentials and credentials.scheme.lower() == "bearer":
            for token, actor_id in configured_tokens.items():
                if hmac.compare_digest(
                    token.encode(), credentials.credentials.encode()
                ):
                    return actor_id
        raise HTTPException(
            401,
            "Требуется действительный Bearer-токен",
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(PublicationError)
    async def publication_error(request, exc):
        status = {
            "forbidden": 403,
            "not_found": 404,
            "not_beta": 409,
            "not_ready": 409,
        }[exc.code]
        return JSONResponse(
            status_code=status, content={"code": exc.code, "detail": str(exc)}
        )

    @app.get("/health")
    def health():
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ok", "database": engine.dialect.name}

    @app.post(
        "/api/books/{book_id}/chapter-versions/{version_id}/release",
        response_model=ReleaseResponse,
        status_code=201,
        responses={200: {"model": ReleaseResponse}, 401: {}, 403: {}, 404: {}, 409: {}},
    )
    def publish_version(
        book_id: UUID,
        version_id: UUID,
        response: Response,
        actor_id: UUID = Depends(current_actor),
    ):
        result = service.publish(actor_id, book_id, version_id)
        response.status_code = 201 if result.created else 200
        return ReleaseResponse(
            release_id=result.release.id,
            version_id=result.release.version_id,
            publisher_id=result.release.publisher_id,
            released_at=result.release.released_at,
            created=result.created,
        )

    return app
