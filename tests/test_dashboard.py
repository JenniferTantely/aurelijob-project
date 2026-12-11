from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from streamlit.testing.v1 import AppTest

from aurelijob import db, repository
from aurelijob.dashboard.format import badge
from aurelijob.db.models import SourceRun, Status
from aurelijob.repository import OfferView

APP = Path(__file__).parents[1] / "src" / "aurelijob" / "dashboard" / "app.py"
NOW = datetime(2026, 12, 10, tzinfo=UTC)


def offer_view(**changes: Any) -> OfferView:
    values: dict[str, Any] = {
        "id": 1,
        "source": "himalayas",
        "url": "https://himalayas.app/companies/acme/jobs/python-developer",
        "apply_url": "https://acme.example/apply",
        "title": "Python Developer",
        "company": "Acme",
        "location_raw": "Worldwide",
        "remote_scope": "worldwide",
        "eligible": True,
        "employment_type": "Full Time",
        "seniority": None,
        "salary_min": None,
        "salary_max": None,
        "salary_currency": None,
        "salary_period": None,
        "categories": ["Developer"],
        "description_text": "Build APIs.",
        "passed_filters": True,
        "reject_reason": None,
        "posted_at": NOW,
        "expires_at": None,
        "first_seen_at": NOW,
    }
    return OfferView(**(values | changes))


def page(module: str) -> AppTest:
    app = AppTest.from_string(
        f"from aurelijob.dashboard import {module}\n{module}.render()", default_timeout=15
    )
    app.run()
    assert not app.exception
    return app


def test_app_reports_an_unreachable_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "ping", lambda: False)
    app = AppTest.from_file(str(APP), default_timeout=15)
    app.run()
    assert app.title[0].value == "Aurelijob"
    assert "Database unreachable" in app.error[0].value


def test_app_opens_the_offers_page(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "ping", lambda: True)
    monkeypatch.setattr(repository, "search_offers", lambda *_: ([], 0))
    app = AppTest.from_file(str(APP), default_timeout=15)
    app.run()
    assert not app.exception
    assert app.title[0].value == "Offers"


def test_offers_page_lists_offers_with_their_source_credit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(repository, "search_offers", lambda *_: ([offer_view()], 1))
    app = page("offers_page")
    assert app.subheader[0].value == "Python Developer"
    assert app.caption[0].value.startswith("1 offers")
    assert "via [Himalayas](https://himalayas.app)" in app.caption[1].value
    badges = app.markdown[0].value
    assert badge("Remote, worldwide", "green", ":material/public:") in badges
    assert badge("Full Time", "blue", ":material/work:") in badges
    assert "Build APIs" in app.markdown[1].value


def test_offers_page_shows_why_an_offer_was_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    rejected = offer_view(passed_filters=False, reject_reason="timezone")
    monkeypatch.setattr(repository, "search_offers", lambda *_: ([rejected], 1))
    app = page("offers_page")
    expected = badge("Rejected: time zone excludes Madagascar (UTC+3)", "gray")
    assert expected in app.markdown[0].value


def tracked(monkeypatch: pytest.MonkeyPatch, **changes: Any) -> dict[str, Any]:
    saved: dict[str, Any] = {}
    offer = offer_view(**changes)
    monkeypatch.setattr(repository, "search_offers", lambda *_: ([offer], 1))
    monkeypatch.setattr(
        repository, "save_state", lambda _session, offer_id, **values: saved.update(values)
    )
    return saved


def test_offers_page_changes_the_status_from_the_card(monkeypatch: pytest.MonkeyPatch) -> None:
    saved = tracked(monkeypatch, notes="Keep", starred=True)
    app = page("offers_page")
    app.selectbox(key="status-1").set_value(Status.APPLIED).run()
    assert saved == {"status": Status.APPLIED, "starred": True, "notes": "Keep"}


def test_offers_page_stars_from_the_card(monkeypatch: pytest.MonkeyPatch) -> None:
    saved = tracked(monkeypatch, status=Status.SAVED)
    app = page("offers_page")
    app.button(key="star-1").click().run()
    assert saved == {"status": Status.SAVED, "starred": True, "notes": ""}


def test_offers_page_saves_my_notes(monkeypatch: pytest.MonkeyPatch) -> None:
    saved = tracked(monkeypatch)
    app = page("offers_page")
    app.text_area[0].input("Good fit")
    app.button[-1].click().run()
    assert saved == {"status": Status.NEW, "starred": False, "notes": "Good fit"}


def test_sources_page_shows_the_last_run(monkeypatch: pytest.MonkeyPatch) -> None:
    run = SourceRun(
        source="jobicy",
        started_at=NOW,
        finished_at=NOW,
        status="failed",
        fetched=0,
        kept=0,
        added=0,
        updated=0,
        warnings=[],
        error="HTTPStatusError: 503",
    )
    monkeypatch.setattr(repository, "latest_runs", lambda _session: [run])
    app = page("sources_page")
    table = app.dataframe[0].value
    assert list(table["Status"]) == ["never run", "failed", "never run"]
    assert "503" in table["Problem"].iloc[1]


def test_app_asks_for_the_password_before_the_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_PASSWORD", "open sesame")
    pinged: list[bool] = []

    def ping() -> bool:
        pinged.append(True)
        return True

    monkeypatch.setattr(db, "ping", ping)
    app = AppTest.from_file(str(APP), default_timeout=15)
    app.run()
    assert app.text_input[0].label == "Password"
    assert not pinged


def test_app_refuses_a_wrong_password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_PASSWORD", "open sesame")
    monkeypatch.setattr(db, "ping", lambda: True)
    app = AppTest.from_file(str(APP), default_timeout=15)
    app.run()
    app.text_input[0].input("guess")
    app.button[0].click().run()
    assert app.error[0].value == "Wrong password."
    assert app.title[0].value == "Aurelijob"


def test_app_opens_after_the_right_password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_PASSWORD", "open sesame")
    monkeypatch.setattr(db, "ping", lambda: True)
    monkeypatch.setattr(repository, "search_offers", lambda *_: ([], 0))
    app = AppTest.from_file(str(APP), default_timeout=15)
    app.run()
    app.text_input[0].input("open sesame")
    app.button[0].click().run()
    assert not app.exception
    assert app.title[0].value == "Offers"
