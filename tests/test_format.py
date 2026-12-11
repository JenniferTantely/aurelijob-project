from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurelijob.dashboard.format import (
    EN_DASH,
    age,
    badge,
    escape_markdown,
    paragraphs,
    place,
    salary,
    shorten,
)

NOW = datetime(2026, 12, 10, 12, tzinfo=UTC)


def test_markdown_from_a_posting_is_shown_literally() -> None:
    assert escape_markdown("[click](http://x) *$5*") == r"\[click\]\(http\://x\) \*\$5\*"


def test_age_reads_naturally() -> None:
    assert age(NOW, NOW) == "today"
    assert age(NOW - timedelta(days=1), NOW) == "yesterday"
    assert age(NOW - timedelta(days=9), NOW) == "9 days ago"
    assert age(None, NOW) == "date unknown"


def test_salary_shows_the_range_currency_and_period() -> None:
    assert salary(Decimal(50000), Decimal(70000), "USD", "annual") == (
        f"50,000{EN_DASH}70,000 USD/annual"
    )
    assert salary(None, None, "USD", None) is None


def test_paragraphs_keep_one_line_per_paragraph() -> None:
    assert paragraphs("About us\n\nWe build APIs.\n") == "About us\n\nWe build APIs\\."


def test_badge_escapes_text_from_a_posting() -> None:
    assert badge("C++ [remote]", "blue") == r":blue-badge[C\+\+ \[remote\]]"
    assert badge("Full Time", "blue", ":material/work:") == ":blue-badge[:material/work: Full Time]"


def test_place_says_where_the_job_can_be_done() -> None:
    assert place("worldwide", "Anywhere") == "Remote, worldwide"
    assert place("region", "EMEA") == "Remote, EMEA"
    assert place("countries", None) == "Remote"
    assert place("not_remote", "Antananarivo, Madagascar") == "Antananarivo, Madagascar"
    assert place("not_remote", None) == "On site"


def test_shorten_cuts_at_a_word_boundary() -> None:
    assert shorten("Build  APIs\nin Python", 100) == "Build APIs in Python"
    assert shorten("Build reliable APIs in Python", 16) == "Build reliable\u2026"
