"""Builders shared by the tests."""

import json
from pathlib import Path
from typing import Any

from aurelijob.offers import OfferIn
from aurelijob.search_profile import SearchProfile, load_search_profile

ROOT = Path(__file__).parents[1]
FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def project_profile() -> SearchProfile:
    """The search profile committed at the root of the project."""
    return load_search_profile(ROOT / "search.toml")


def make_offer(**changes: Any) -> OfferIn:
    values: dict[str, Any] = {
        "source": "test",
        "source_job_id": "1",
        "url": "https://example.com/jobs/1",
        "title": "Python Developer",
        "company": "Acme",
        "categories": ("Developer",),
        "description_html": "<p>Build things.</p>",
    }
    return OfferIn(**(values | changes))
