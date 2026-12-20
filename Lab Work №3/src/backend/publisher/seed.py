"""Создание схемы и демонстрационных данных без удаления существующих записей."""

import os
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy.orm import Session
from .db import (
    Base,
    UserRow,
    BookRow,
    BookAuthorRow,
    ChapterRow,
    VersionRow,
    make_engine,
)

PUBLISHER = UUID("10000000-0000-0000-0000-000000000001")
AUTHOR = UUID("10000000-0000-0000-0000-000000000002")
INACTIVE = UUID("10000000-0000-0000-0000-000000000003")
BETA_BOOK = UUID("20000000-0000-0000-0000-000000000001")
FINISHED_BOOK = UUID("20000000-0000-0000-0000-000000000002")
BETA_CHAPTER = UUID("30000000-0000-0000-0000-000000000001")
FINISHED_CHAPTER = UUID("30000000-0000-0000-0000-000000000002")
PUBLISHED_VERSION = UUID("40000000-0000-0000-0000-000000000001")
DRAFT_VERSION = UUID("40000000-0000-0000-0000-000000000002")
FINISHED_VERSION = UUID("40000000-0000-0000-0000-000000000003")


def seed_demo(engine):
    Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        for uid, email, role, active in [
            (PUBLISHER, "publisher@example.test", "publisher", True),
            (AUTHOR, "author@example.test", "author", True),
            (INACTIVE, "inactive@example.test", "publisher", False),
        ]:
            if session.get(UserRow, uid) is None:
                session.add(UserRow(id=uid, email=email, role=role, active=active))
        session.flush()
        for bid, title, beta in [
            (BETA_BOOK, "Проектирование издательской платформы", True),
            (FINISHED_BOOK, "Готовое печатное издание", False),
        ]:
            if session.get(BookRow, bid) is None:
                session.add(BookRow(id=bid, title=title, is_beta=beta))
        session.flush()
        for bid in [BETA_BOOK, FINISHED_BOOK]:
            if session.get(BookAuthorRow, (bid, AUTHOR)) is None:
                session.add(BookAuthorRow(book_id=bid, author_id=AUTHOR))
        for cid, bid in [(BETA_CHAPTER, BETA_BOOK), (FINISHED_CHAPTER, FINISHED_BOOK)]:
            if session.get(ChapterRow, cid) is None:
                session.add(
                    ChapterRow(
                        id=cid, book_id=bid, position=1, title="Архитектура системы"
                    )
                )
        session.flush()
        for vid, cid, n, state in [
            (PUBLISHED_VERSION, BETA_CHAPTER, 1, "published"),
            (DRAFT_VERSION, BETA_CHAPTER, 2, "draft"),
            (FINISHED_VERSION, FINISHED_CHAPTER, 1, "published"),
        ]:
            if session.get(VersionRow, vid) is None:
                session.add(
                    VersionRow(
                        id=vid,
                        chapter_id=cid,
                        author_id=AUTHOR,
                        version_no=n,
                        storage_key=f"demo/{vid}.pdf",
                        state=state,
                        created_at=datetime(2026, 12, 5, tzinfo=timezone.utc),
                    )
                )


if __name__ == "__main__":
    url = os.getenv("DATABASE_URL", "sqlite+pysqlite:///./publisher.db")
    engine = make_engine(url)
    seed_demo(engine)
    print(
        "Схема и демонстрационные записи подготовлены. Существующие выпуски сохранены."
    )
    engine.dispose()
