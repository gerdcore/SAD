"""Один поведенческий контракт для in-memory и SQL-адаптеров (LSP)."""

import os
from uuid import uuid4
import pytest
from publisher.db import Base, make_engine
from publisher.domain import ChapterReleased, PublicationError, Release
from publisher.policies import AccessPolicy
from publisher.seed import (
    seed_demo,
    PUBLISHER,
    AUTHOR,
    BETA_BOOK,
    PUBLISHED_VERSION,
    DRAFT_VERSION,
)
from publisher.service import PublicationService
from publisher.uow import SqlAlchemyUnitOfWork
from .fakes import MemoryStore, MemoryUnitOfWork, FixedClock
from .support import fresh_sql_engine

ADAPTERS = ["memory", "sqlite"] + (
    ["postgresql"] if os.getenv("TEST_DATABASE_URL") else []
)


@pytest.fixture(params=ADAPTERS)
def uow_factory(request, tmp_path):
    if request.param == "memory":
        store = MemoryStore()
        yield lambda: MemoryUnitOfWork(store)
    else:
        url = (
            f"sqlite+pysqlite:///{tmp_path}/contract.db"
            if request.param == "sqlite"
            else os.environ["TEST_DATABASE_URL"]
        )
        engine = fresh_sql_engine(url)
        yield lambda: SqlAlchemyUnitOfWork(engine)
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_contract_commit_and_idempotency(uow_factory):
    service = PublicationService(uow_factory, AccessPolicy(), FixedClock())
    first = service.publish(PUBLISHER, BETA_BOOK, PUBLISHED_VERSION)
    second = service.publish(PUBLISHER, BETA_BOOK, PUBLISHED_VERSION)
    assert first.created and not second.created
    assert first.release == second.release
    assert first.release.released_at == FixedClock().now()


def test_contract_rollback_without_commit(uow_factory):
    with uow_factory() as uow:
        context = uow.publications.get_context_for_update(PUBLISHED_VERSION)
        release = Release.create(context, PUBLISHER, FixedClock().now(), uuid4())
        uow.publications.add_release(release)
        uow.events.record(ChapterReleased(uuid4(), release, context))
    with uow_factory() as uow:
        assert uow.publications.find_release(PUBLISHED_VERSION) is None


def test_contract_forbidden(uow_factory):
    service = PublicationService(uow_factory, AccessPolicy(), FixedClock())
    with pytest.raises(PublicationError, match="издателю") as result:
        service.publish(AUTHOR, BETA_BOOK, PUBLISHED_VERSION)
    assert result.value.code == "forbidden"


def test_contract_draft_rejected(uow_factory):
    service = PublicationService(uow_factory, AccessPolicy(), FixedClock())
    with pytest.raises(PublicationError) as result:
        service.publish(PUBLISHER, BETA_BOOK, DRAFT_VERSION)
    assert result.value.code == "not_ready"
    with uow_factory() as uow:
        assert uow.publications.find_release(DRAFT_VERSION) is None


def test_test_database_guard_rejects_non_test_name():
    with pytest.raises(ValueError, match="_test"):
        fresh_sql_engine("postgresql+psycopg://user:example@localhost/production")
