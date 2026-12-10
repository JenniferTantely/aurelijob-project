"""Application settings, read from the environment and `.env`, validated at startup."""

from functools import lru_cache
from pathlib import Path

from pydantic import PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Every environment variable of the project. Document each one in `.env.example`."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: PostgresDsn
    search_profile_path: Path = Path("search.toml")
    """Which offers count as digital jobs; see the comments in the file."""


@lru_cache
def get_settings() -> Settings:
    """Return the settings, read once. Fails with the name of any missing or invalid variable."""
    return Settings()
