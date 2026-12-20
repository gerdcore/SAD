"""Тестовый адаптер UoW: тот же контракт, без SQL и внешних зависимостей."""

from copy import deepcopy
from dataclasses import dataclass, field
from threading import RLock
from datetime import datetime, timezone
from publisher.domain import Account, VersionContext
from publisher.events import OutboxWriter
from publisher.seed import (
    PUBLISHER,
    AUTHOR,
    INACTIVE,
    BETA_BOOK,
    FINISHED_BOOK,
    BETA_CHAPTER,
    FINISHED_CHAPTER,
    PUBLISHED_VERSION,
    DRAFT_VERSION,
    FINISHED_VERSION,
)


@dataclass
class MemoryState:
    users: dict = field(default_factory=dict)
    contexts: dict = field(default_factory=dict)
    releases: dict = field(default_factory=dict)
    events: dict = field(default_factory=dict)


class MemoryStore:
    def __init__(self):
        self.lock = RLock()
        self.state = MemoryState(
            users={
                PUBLISHER: Account(PUBLISHER, "publisher", True),
                AUTHOR: Account(AUTHOR, "author", True),
                INACTIVE: Account(INACTIVE, "publisher", False),
            },
            contexts={
                PUBLISHED_VERSION: VersionContext(
                    PUBLISHED_VERSION, BETA_CHAPTER, BETA_BOOK, True, "published"
                ),
                DRAFT_VERSION: VersionContext(
                    DRAFT_VERSION, BETA_CHAPTER, BETA_BOOK, True, "draft"
                ),
                FINISHED_VERSION: VersionContext(
                    FINISHED_VERSION,
                    FINISHED_CHAPTER,
                    FINISHED_BOOK,
                    False,
                    "published",
                ),
            },
        )


class MemoryUsers:
    def __init__(self, state):
        self.state = state

    def get(self, user_id):
        return self.state.users.get(user_id)


class MemoryPublications:
    def __init__(self, state):
        self.state = state

    def get_context_for_update(self, version_id):
        return self.state.contexts.get(version_id)

    def find_release(self, version_id):
        return self.state.releases.get(version_id)

    def add_release(self, release):
        if release.version_id in self.state.releases:
            raise ValueError("duplicate version")
        self.state.releases[release.version_id] = release


class MemoryOutbox:
    def __init__(self, state):
        self.state = state

    def add(self, record):
        if record.release_id in self.state.events:
            raise ValueError("duplicate release event")
        self.state.events[record.release_id] = record


class MemoryUnitOfWork:
    def __init__(self, store):
        self.store = store

    def __enter__(self):
        self.store.lock.acquire()
        self.staged = deepcopy(self.store.state)
        self.users = MemoryUsers(self.staged)
        self.publications = MemoryPublications(self.staged)
        self.events = OutboxWriter(MemoryOutbox(self.staged))
        return self

    def commit(self):
        self.store.state = deepcopy(self.staged)

    def __exit__(self, exc_type, exc_value, traceback):
        self.store.lock.release()


class FixedClock:
    def now(self):
        return datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)
