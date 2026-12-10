"""Alembic environment: runs the migrations against DATABASE_URL, online only."""

from logging.config import fileConfig

from alembic import context

from aurelijob.db import get_engine
from aurelijob.db.models import Base

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name)


def run_migrations() -> None:
    with get_engine().connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations()
