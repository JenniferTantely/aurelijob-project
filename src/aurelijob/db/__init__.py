"""Database access: the SQLAlchemy engine and a connectivity check."""

from functools import lru_cache

from sqlalchemy import Engine, create_engine, make_url, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError

from aurelijob.config import get_settings


def database_url(raw: str) -> URL:
    """The URL with the psycopg driver: hosts such as Neon give `postgresql://` or
    `postgres://`, which SQLAlchemy would otherwise read as psycopg2."""
    url = make_url(raw)
    if url.drivername in {"postgres", "postgresql"}:
        url = url.set(drivername="postgresql+psycopg")
    return url


@lru_cache
def get_engine() -> Engine:
    """Return the shared engine, created on first use. The timeout leaves room for a hosted
    database that wakes up from sleep."""
    url = database_url(str(get_settings().database_url))
    return create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 10})


def ping() -> bool:
    """Tell whether the database answers a trivial query."""
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return False
    return True
