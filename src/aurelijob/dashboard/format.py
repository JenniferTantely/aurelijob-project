"""Display helpers for the dashboard, kept free of Streamlit so they are easy to test."""

import re
from datetime import datetime
from decimal import Decimal

from aurelijob.db.models import Status
from aurelijob.offers import RemoteScope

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


def badge(text: str, color: str, icon: str | None = None) -> str:
    """A Streamlit Markdown badge; the text is escaped, the optional icon is `:material/<name>:`."""
    label = escape_markdown(text)
    return f":{color}-badge[{icon} {label}]" if icon else f":{color}-badge[{label}]"


def place(remote_scope: str, location_raw: str | None, limit: int = 40) -> str:
    """Where the job can be done, in a few words: "Remote, worldwide", "Remote, EMEA"…"""
    where = shorten(location_raw or "", limit)
    if remote_scope == RemoteScope.NOT_REMOTE:
        return where or "On site"
    if remote_scope == RemoteScope.WORLDWIDE or not where:
        return "Remote, worldwide" if remote_scope == RemoteScope.WORLDWIDE else "Remote"
    return f"Remote, {where}"


def shorten(text: str, limit: int) -> str:
    """The text on one line, cut at a word boundary with an ellipsis when longer than `limit`."""
    flat = " ".join(text.split())
    if len(flat) <= limit:
        return flat
    cut = flat[:limit].rsplit(" ", 1)[0] if " " in flat[:limit] else flat[:limit]
    return cut.rstrip(" ,.;:-") + "…"
