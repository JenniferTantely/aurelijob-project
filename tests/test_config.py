import pytest
from pydantic import ValidationError

from aurelijob.config import get_settings


def test_reads_the_database_url_from_the_environment() -> None:
    assert str(get_settings().database_url).startswith("postgresql+psycopg://")


def test_refuses_to_start_without_a_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL")
    get_settings.cache_clear()
    with pytest.raises(ValidationError, match="database_url"):
        get_settings()


def test_refuses_a_url_that_is_not_postgres(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "mysql://user:pass@localhost/db")
    get_settings.cache_clear()
    with pytest.raises(ValidationError):
        get_settings()
