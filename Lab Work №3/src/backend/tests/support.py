from sqlalchemy.engine import make_url
from publisher.db import Base, make_engine
from publisher.seed import seed_demo


def fresh_sql_engine(url):
    parsed = make_url(url)
    if parsed.get_backend_name() == "postgresql" and not (
        parsed.database or ""
    ).endswith("_test"):
        raise ValueError(
            "Тесты очищают схему: используйте отдельную базу с именем, оканчивающимся на _test"
        )
    engine = make_engine(url)
    Base.metadata.drop_all(engine)
    seed_demo(engine)
    return engine
