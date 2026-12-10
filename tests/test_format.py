from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurelijob.dashboard.format import EN_DASH, age, escape_markdown, paragraphs, salary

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
