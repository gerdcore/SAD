from sqlalchemy.orm import Session
from .events import OutboxWriter
from .repositories import (
    SqlAlchemyUserReader,
    SqlAlchemyPublicationRepository,
    SqlAlchemyOutboxStore,
)


class SqlAlchemyUnitOfWork:
    def __init__(self, engine):
        self._engine = engine
        self._session = None

    def __enter__(self):
        self._session = Session(self._engine, expire_on_commit=False)
        try:
            if self._engine.dialect.name == "sqlite":
                # SQLite does not provide row-level SELECT FOR UPDATE.
                self._session.connection().exec_driver_sql("BEGIN IMMEDIATE")
            else:
                self._session.begin()
            self.users = SqlAlchemyUserReader(self._session)
            self.publications = SqlAlchemyPublicationRepository(self._session)
            self.events = OutboxWriter(SqlAlchemyOutboxStore(self._session))
            return self
        except BaseException:
            self._session.close()
            raise

    def commit(self) -> None:
        self._session.commit()

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        # rollback is harmless after a successful commit; all other paths roll back.
        try:
            self._session.rollback()
        finally:
            self._session.close()
