from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=_connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables and add columns introduced after a database was first created.

    Alembic is the proper migration path (see migrations/); this keeps a dev database
    created by an older version working without a manual step.
    """
    from sqlalchemy import inspect, text
    Base.metadata.create_all(bind=engine)
    insp = inspect(engine)
    if "handoffs" in insp.get_table_names():
        have = {c["name"] for c in insp.get_columns("handoffs")}
        with engine.begin() as conn:
            if "ai_summary" not in have:
                conn.execute(text("ALTER TABLE handoffs ADD COLUMN ai_summary TEXT NOT NULL DEFAULT ''"))
            if "ai_model" not in have:
                conn.execute(text("ALTER TABLE handoffs ADD COLUMN ai_model VARCHAR(80) NOT NULL DEFAULT ''"))
