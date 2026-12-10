"""Display helpers for the dashboard, kept free of Streamlit so they are easy to test."""

import re
from datetime import datetime
from decimal import Decimal

from aurelijob.db.models import Status

EN_DASH = "\u2013"
_MARKDOWN_SPECIALS = re.compile(r"([\\`*_{}\[\]()#+\-.!|<>$~:])")

STATUS_LABELS = {
    Status.NEW: "New",
    Status.SAVED: "Saved",
    Status.APPLIED: "Applied",
    Status.INTERVIEW: "Interview",
    Status.REJECTED: "Rejected",
    Status.HIDDEN: "Hidden",
}

REJECT_LABELS = {
    "excluded_title": "title excluded by search.toml",
    "not_digital": "not a digital job",
    "location": "not open from Madagascar",
    "timezone": "time zone excludes Madagascar (UTC+3)",
}


def escape_markdown(text: str) -> str:
    """Show source text as is: no formatting, links or LaTeX coming from a job posting."""
    return _MARKDOWN_SPECIALS.sub(r"\\\1", text)


def paragraphs(text: str) -> str:
    """Escaped Markdown that keeps one paragraph per line of the plain-text description."""
    return "\n\n".join(escape_markdown(line) for line in text.splitlines() if line.strip())


def age(moment: datetime | None, now: datetime) -> str:
    if moment is None:
        return "date unknown"
    days = (now - moment).days
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    return f"{days} days ago"


def salary(
    low: Decimal | None, high: Decimal | None, currency: str | None, period: str | None
) -> str | None:
    if low is None and high is None:
        return None
    amounts = EN_DASH.join(f"{value:,.0f}" for value in (low, high) if value is not None)
    suffix = f"/{period}" if period else ""
    return f"{amounts} {currency or ''}{suffix}".replace("  ", " ")
