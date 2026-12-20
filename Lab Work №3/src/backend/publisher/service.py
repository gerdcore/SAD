from datetime import datetime, timezone
from uuid import UUID, uuid4
from .domain import ChapterReleased, PublicationError, PublicationResult, Release
from .policies import AccessPolicy
from .ports import Clock, UnitOfWorkFactory


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(timezone.utc)


class PublicationService:
    def __init__(
        self, uow_factory: UnitOfWorkFactory, policy: AccessPolicy, clock: Clock
    ):
        self._uow_factory = uow_factory
        self._policy = policy
        self._clock = clock

    def publish(
        self, actor_id: UUID, book_id: UUID, version_id: UUID
    ) -> PublicationResult:
        with self._uow_factory() as uow:
            self._policy.require_publisher(uow.users.get(actor_id))
            context = uow.publications.get_context_for_update(version_id)
            if context is None or context.book_id != book_id:
                raise PublicationError(
                    "not_found", "Версия не найдена в указанной книге"
                )
            existing = uow.publications.find_release(version_id)
            if existing is not None:
                return PublicationResult(existing, created=False)
            release = Release.create(context, actor_id, self._clock.now(), uuid4())
            uow.publications.add_release(release)
            uow.events.record(ChapterReleased(uuid4(), release, context))
            uow.commit()
            return PublicationResult(release, created=True)
