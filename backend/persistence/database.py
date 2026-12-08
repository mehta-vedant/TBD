"""Database engine and session-factory helpers."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def create_session_factory(database_url: str):
    """Create a short-lived-session factory and its backing engine."""
    is_sqlite = database_url.startswith("sqlite")
    is_memory_sqlite = is_sqlite and database_url.endswith(":memory:")
    engine_options = {"connect_args": {"check_same_thread": False}} if is_sqlite else {}
    if is_memory_sqlite:
        # FastAPI's TestClient serves requests on another thread. Reuse one
        # in-memory connection so its schema is visible to that request.
        engine_options["poolclass"] = StaticPool
    engine = create_engine(database_url, **engine_options)
    return sessionmaker(bind=engine, expire_on_commit=False), engine
