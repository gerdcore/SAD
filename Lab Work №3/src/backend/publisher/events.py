from .domain import ChapterReleased, OutboxRecord
from .ports import OutboxStore


class OutboxWriter:
    """Реализованная часть Event Publisher / Outbox Relay из C4."""

    def __init__(self, store: OutboxStore):
        self._store = store

    def record(self, event: ChapterReleased) -> None:
        self._store.add(
            OutboxRecord(
                id=event.id,
                release_id=event.release.id,
                event_type="ChapterReleased",
                schema_version=1,
                payload={
                    "event_id": str(event.id),
                    "schema_version": 1,
                    "release_id": str(event.release.id),
                    "book_id": str(event.context.book_id),
                    "chapter_version_id": str(event.context.version_id),
                    "occurred_at": event.release.released_at.isoformat(),
                },
                occurred_at=event.release.released_at,
            )
        )
