from datetime import datetime
from typing import Callable, Protocol, Self
from uuid import UUID
from .domain import Account, VersionContext, Release, ChapterReleased, OutboxRecord


class UserReader(Protocol):
    def get(self, user_id: UUID) -> Account | None: ...


class PublicationRepository(Protocol):
    def get_context_for_update(self, version_id: UUID) -> VersionContext | None: ...
    def find_release(self, version_id: UUID) -> Release | None: ...
    def add_release(self, release: Release) -> None: ...


class OutboxStore(Protocol):
    def add(self, record: OutboxRecord) -> None: ...


class EventPublisher(Protocol):
    def record(self, event: ChapterReleased) -> None: ...


class Clock(Protocol):
    def now(self) -> datetime: ...


class PublicationUnitOfWork(Protocol):
    users: UserReader
    publications: PublicationRepository
    events: EventPublisher

    def __enter__(self) -> Self: ...
    def commit(self) -> None: ...
    def __exit__(self, exc_type, exc_value, traceback) -> None: ...


UnitOfWorkFactory = Callable[[], PublicationUnitOfWork]
