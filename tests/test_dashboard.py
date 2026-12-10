from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from aurelijob import db

APP = Path(__file__).parents[1] / "src" / "aurelijob" / "dashboard" / "app.py"


def run_app() -> AppTest:
    app = AppTest.from_file(str(APP))
    app.run()
    return app


def test_shows_the_title() -> None:
    app = run_app()
    assert not app.exception
    assert app.title[0].value == "Aurelijob"


def test_reports_a_reachable_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "ping", lambda: True)
    assert run_app().success[0].value == "Database reachable."


def test_reports_an_unreachable_database(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(db, "ping", lambda: False)
    assert "Database unreachable" in run_app().error[0].value
