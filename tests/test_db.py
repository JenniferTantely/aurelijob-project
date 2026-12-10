import pytest

from aurelijob.db import database_url


@pytest.mark.parametrize(
    "raw",
    [
        "postgresql://user:pw@ep-x.neon.tech/app?sslmode=require",
        "postgres://user:pw@ep-x.neon.tech/app?sslmode=require",
        "postgresql+psycopg://user:pw@ep-x.neon.tech/app?sslmode=require",
    ],
)
def test_hosted_urls_use_the_psycopg_driver(raw: str) -> None:
    url = database_url(raw)
    assert url.drivername == "postgresql+psycopg"
    assert url.query["sslmode"] == "require"
