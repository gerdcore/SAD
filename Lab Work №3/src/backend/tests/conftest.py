import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from publisher.api import create_app
from publisher.db import Base, make_engine, ReleaseRow, OutboxRow
from publisher.seed import seed_demo
from .support import fresh_sql_engine

URLS = ["sqlite"] + (["postgresql"] if os.getenv("TEST_DATABASE_URL") else [])


@pytest.fixture(params=URLS)
def database(request, tmp_path):
    url = (
        f"sqlite+pysqlite:///{tmp_path}/publication.db"
        if request.param == "sqlite"
        else os.environ["TEST_DATABASE_URL"]
    )
    engine = fresh_sql_engine(url)
    yield url, engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def client(database):
    url, _ = database
    with TestClient(create_app(url), raise_server_exceptions=False) as client:
        yield client


def counts(engine):
    with Session(engine) as session:
        return (
            session.scalar(select(func.count()).select_from(ReleaseRow)),
            session.scalar(select(func.count()).select_from(OutboxRow)),
        )
