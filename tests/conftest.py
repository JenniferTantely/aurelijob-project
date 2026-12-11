"""Shared test setup: a fake environment, so no test reads `.env` or reaches a real database."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from aurelijob.config import get_settings
from aurelijob.db import get_engine


@pytest.fixture(autouse=True)
def fake_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[None]:
    monkeypatch.chdir(tmp_path)  # no `.env` in the working directory
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://test:test@localhost:1/test")
    monkeypatch.delenv("APP_PASSWORD", raising=False)
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_settings.cache_clear()
    get_engine.cache_clear()
