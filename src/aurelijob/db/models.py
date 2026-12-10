"""SQLAlchemy models: the source of truth of the database schema."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class of every table. Alembic compares it with the database to write migrations."""
