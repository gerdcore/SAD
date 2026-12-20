from datetime import datetime
from uuid import UUID
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    UniqueConstraint,
    Uuid,
    create_engine,
    event,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class UserRow(Base):
    __tablename__ = "users"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    role: Mapped[str] = mapped_column(String(20))
    active: Mapped[bool] = mapped_column(Boolean)
    __table_args__ = (
        CheckConstraint(
            "role IN ('author','reviewer','editor','customer','publisher')",
            name="ck_user_role",
        ),
    )


class BookRow(Base):
    __tablename__ = "books"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    is_beta: Mapped[bool] = mapped_column(Boolean)


class BookAuthorRow(Base):
    __tablename__ = "book_authors"
    book_id: Mapped[UUID] = mapped_column(ForeignKey("books.id"), primary_key=True)
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)


class ChapterRow(Base):
    __tablename__ = "chapters"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    book_id: Mapped[UUID] = mapped_column(ForeignKey("books.id"))
    position: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    __table_args__ = (
        UniqueConstraint("book_id", "position", name="uq_chapter_position"),
        CheckConstraint("position > 0", name="ck_chapter_position"),
    )


class VersionRow(Base):
    __tablename__ = "chapter_versions"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    chapter_id: Mapped[UUID] = mapped_column(ForeignKey("chapters.id"))
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    version_no: Mapped[int] = mapped_column(Integer)
    storage_key: Mapped[str] = mapped_column(String(500), unique=True)
    state: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        UniqueConstraint("chapter_id", "version_no", name="uq_chapter_version"),
        CheckConstraint("state IN ('draft','published')", name="ck_version_state"),
        CheckConstraint("version_no > 0", name="ck_version_no"),
    )


class ReleaseRow(Base):
    __tablename__ = "releases"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    version_id: Mapped[UUID] = mapped_column(
        ForeignKey("chapter_versions.id"), unique=True
    )
    publisher_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    released_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class OutboxRow(Base):
    __tablename__ = "outbox_events"
    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    release_id: Mapped[UUID] = mapped_column(ForeignKey("releases.id"), unique=True)
    event_type: Mapped[str] = mapped_column(String(100))
    schema_version: Mapped[int] = mapped_column(Integer)
    payload: Mapped[dict] = mapped_column(JSON().with_variant(JSONB, "postgresql"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    __table_args__ = (CheckConstraint("schema_version > 0", name="ck_schema_version"),)


def make_engine(url: str):
    kwargs = (
        {"connect_args": {"check_same_thread": False, "timeout": 15}}
        if url.startswith("sqlite")
        else {}
    )
    engine = create_engine(url, **kwargs)
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def configure_sqlite(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA busy_timeout=15000")

    return engine
