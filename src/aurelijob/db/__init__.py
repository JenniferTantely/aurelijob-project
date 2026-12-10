"""Database access: the SQLAlchemy engine and a connectivity check."""

from functools import lru_cache

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from aurelijob.config import get_settings


@lru_cache
def get_engine() -> Engine:
    """Return the shared engine, created on first use."""
    url = str(get_settings().database_url)
    return create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 3})


def ping() -> bool:
    """Tell whether the database answers a trivial query."""
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return False
    return True
