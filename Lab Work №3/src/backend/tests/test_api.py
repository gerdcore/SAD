from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from publisher.db import OutboxRow
from publisher.repositories import SqlAlchemyOutboxStore
from publisher.seed import (
    BETA_BOOK,
    FINISHED_BOOK,
    PUBLISHED_VERSION,
    DRAFT_VERSION,
    FINISHED_VERSION,
)
from .conftest import counts

HEADERS = {"Authorization": "Bearer demo-publisher-token"}


def endpoint(book=BETA_BOOK, version=PUBLISHED_VERSION):
    return f"/api/books/{book}/chapter-versions/{version}/release"


def test_first_release_then_replay(client, database):
    first = client.post(endpoint(), headers=HEADERS)
    repeat = client.post(endpoint(), headers=HEADERS)
    assert first.status_code == 201, first.text
    assert repeat.status_code == 200, repeat.text
    assert first.json()["created"] is True
    assert repeat.json()["created"] is False
    assert first.json()["release_id"] == repeat.json()["release_id"]
    assert counts(database[1]) == (1, 1)
    with Session(database[1]) as session:
        event = session.scalar(select(OutboxRow))
        assert event.event_type == "ChapterReleased" and event.schema_version == 1
        assert event.payload["release_id"] == first.json()["release_id"]
        assert event.published_at is None


@pytest.mark.parametrize(
    "auth,status,code",
    [
        (None, 401, None),
        ("Bearer invalid", 401, None),
        ("Bearer demo-author-token", 403, "forbidden"),
        ("Bearer demo-inactive-token", 403, "forbidden"),
        ("Bearer неверный-токен", 401, None),
    ],
)
def test_access_rejection(client, database, auth, status, code):
    # Non-ASCII authorization is sent as UTF-8 bytes to exercise robust rejection.
    headers = {} if auth is None else {b"Authorization": auth.encode("utf-8")}
    response = client.post(endpoint(), headers=headers)
    assert response.status_code == status, response.text
    if code:
        assert response.json()["code"] == code
    assert counts(database[1]) == (0, 0)


@pytest.mark.parametrize(
    "book,version,status,code",
    [
        (BETA_BOOK, uuid4(), 404, "not_found"),
        (FINISHED_BOOK, PUBLISHED_VERSION, 404, "not_found"),
        (FINISHED_BOOK, FINISHED_VERSION, 409, "not_beta"),
        (BETA_BOOK, DRAFT_VERSION, 409, "not_ready"),
    ],
)
def test_business_rejection(client, database, book, version, status, code):
    response = client.post(endpoint(book, version), headers=HEADERS)
    assert response.status_code == status, response.text
    assert response.json()["code"] == code
    assert counts(database[1]) == (0, 0)


def test_invalid_uuid(client, database):
    response = client.post(
        f"/api/books/not-a-uuid/chapter-versions/{PUBLISHED_VERSION}/release",
        headers=HEADERS,
    )
    assert response.status_code == 422
    assert counts(database[1]) == (0, 0)


def test_outbox_failure_rolls_back_release(client, database, monkeypatch):
    def fail(self, record):
        raise RuntimeError("injected outbox failure")

    monkeypatch.setattr(SqlAlchemyOutboxStore, "add", fail)
    response = client.post(endpoint(), headers=HEADERS)
    assert response.status_code == 500
    assert counts(database[1]) == (0, 0)


def test_ten_parallel_requests_create_one_release(client, database):
    def send(_):
        return client.post(endpoint(), headers=HEADERS)

    with ThreadPoolExecutor(max_workers=10) as pool:
        responses = list(pool.map(send, range(10)))
    assert sorted(r.status_code for r in responses) == [200] * 9 + [201], [
        (r.status_code, r.text) for r in responses
    ]
    assert len({r.json()["release_id"] for r in responses}) == 1
    assert counts(database[1]) == (1, 1)


def test_health(client, database):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == database[1].dialect.name
