from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


class PublicationError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Account:
    id: UUID
    role: str
    active: bool


@dataclass(frozen=True)
class VersionContext:
    version_id: UUID
    chapter_id: UUID
    book_id: UUID
    is_beta: bool
    state: str


@dataclass(frozen=True)
class Release:
    id: UUID
    version_id: UUID
    publisher_id: UUID
    released_at: datetime

    @classmethod
    def create(
        cls,
        context: VersionContext,
        publisher_id: UUID,
        released_at: datetime,
        release_id: UUID,
    ) -> "Release":
        if not context.is_beta:
            raise PublicationError("not_beta", "Книга не является бета-версией")
        if context.state != "published":
            raise PublicationError("not_ready", "Автор ещё не опубликовал эту версию")
        if released_at.tzinfo is None or released_at.utcoffset() is None:
            raise ValueError("Время выпуска должно содержать часовой пояс")
        return cls(release_id, context.version_id, publisher_id, released_at)


@dataclass(frozen=True)
class ChapterReleased:
    id: UUID
    release: Release
    context: VersionContext


@dataclass(frozen=True)
class OutboxRecord:
    id: UUID
    release_id: UUID
    event_type: str
    schema_version: int
    payload: dict
    occurred_at: datetime


@dataclass(frozen=True)
class PublicationResult:
    release: Release
    created: bool
