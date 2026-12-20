from datetime import timezone
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.orm import Session
from .db import UserRow, BookRow, ChapterRow, VersionRow, ReleaseRow, OutboxRow
from .domain import Account, VersionContext, Release, OutboxRecord


def as_utc(value):
    return (
        value.replace(tzinfo=timezone.utc)
        if value.tzinfo is None
        else value.astimezone(timezone.utc)
    )


class SqlAlchemyUserReader:
    def __init__(self, session: Session):
        self._session = session

    def get(self, user_id: UUID) -> Account | None:
        row = self._session.get(UserRow, user_id)
        return Account(row.id, row.role, row.active) if row else None


class SqlAlchemyPublicationRepository:
    def __init__(self, session: Session):
        self._session = session

    def get_context_for_update(self, version_id: UUID) -> VersionContext | None:
        version = self._session.scalar(
            select(VersionRow).where(VersionRow.id == version_id).with_for_update()
        )
        if version is None:
            return None
        chapter = self._session.get(ChapterRow, version.chapter_id)
        book = self._session.get(BookRow, chapter.book_id)
        return VersionContext(
            version.id, chapter.id, book.id, book.is_beta, version.state
        )

    def find_release(self, version_id: UUID) -> Release | None:
        row = self._session.scalar(
            select(ReleaseRow).where(ReleaseRow.version_id == version_id)
        )
        return (
            Release(row.id, row.version_id, row.publisher_id, as_utc(row.released_at))
            if row
            else None
        )

    def add_release(self, release: Release) -> None:
        self._session.add(
            ReleaseRow(
                id=release.id,
                version_id=release.version_id,
                publisher_id=release.publisher_id,
                released_at=release.released_at,
            )
        )
        self._session.flush()


class SqlAlchemyOutboxStore:
    def __init__(self, session: Session):
        self._session = session

    def add(self, record: OutboxRecord) -> None:
        self._session.add(
            OutboxRow(
                id=record.id,
                release_id=record.release_id,
                event_type=record.event_type,
                schema_version=record.schema_version,
                payload=record.payload,
                occurred_at=record.occurred_at,
                published_at=None,
            )
        )
        self._session.flush()
