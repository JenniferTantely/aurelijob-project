"""Collection: fetch every source, judge each offer, store everything, link duplicates."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session

from aurelijob import repository
from aurelijob.db.models import SourceRun
from aurelijob.filters import Verdict, judge
from aurelijob.http import PoliteClient
from aurelijob.normalize import content_hash, dedupe_key, html_to_text
from aurelijob.offers import OfferIn, WorkplaceType
from aurelijob.search_profile import SearchProfile
from aurelijob.sources import Source

# An offer missing from this many days of complete runs is considered gone.
GONE_AFTER = timedelta(days=3)


@dataclass
class RunReport:
    source: str
    status: str = "ok"
    fetched: int = 0
    kept: int = 0
    added: int = 0
    updated: int = 0
    gone: int = 0
    warnings: list[str] = field(default_factory=list)
    error: str | None = None


def judge_offer(offer: OfferIn, profile: SearchProfile) -> Verdict:
    return judge(
        profile,
        title=offer.title,
        categories=offer.categories,
        workplace_type=offer.workplace_type,
        regions=offer.regions,
        timezones=offer.timezones,
    )


def to_row(offer: OfferIn, verdict: Verdict, now: datetime) -> dict[str, Any]:
    """The `offers` table values for one collected offer."""
    text = html_to_text(offer.description_html)
    return {
        "source": offer.source,
        "source_job_id": offer.source_job_id,
        "url": str(offer.url),
        "apply_url": str(offer.apply_url) if offer.apply_url else None,
        "title": offer.title,
        "company": offer.company,
        "dedupe_key": dedupe_key(offer.company, offer.title),
        "workplace_type": offer.workplace_type.value,
        "remote_scope": verdict.eligibility.scope.value,
        "location_raw": offer.location_raw,
        "regions": list(offer.regions),
        "timezones": list(offer.timezones),
        "eligible": verdict.eligibility.eligible,
        "employment_type": offer.employment_type,
        "seniority": offer.seniority,
        "salary_min": offer.salary_min,
        "salary_max": offer.salary_max,
        "salary_currency": offer.salary_currency,
        "salary_period": offer.salary_period,
        "categories": list(offer.categories),
        "description_html": offer.description_html,
        "description_text": text,
        "content_hash": content_hash(offer.title, offer.company, text),
        "passed_filters": verdict.kept,
        "reject_reason": verdict.reject_reason.value if verdict.reject_reason else None,
        "posted_at": offer.posted_at,
        "expires_at": offer.expires_at,
        "first_seen_at": now,
        "last_seen_at": now,
        "gone_at": None,
        "raw": offer.raw,
    }


def collect(
    session: Session,
    sources: Sequence[Source],
    profile: SearchProfile,
    client: PoliteClient,
    now: datetime | None = None,
) -> list[RunReport]:
    """Run every source; one failing source does not stop the others."""
    reports = [_run_source(session, source, profile, client, now) for source in sources]
    repository.link_duplicates(session)
    session.commit()
    return reports


def _run_source(
    session: Session,
    source: Source,
    profile: SearchProfile,
    client: PoliteClient,
    now: datetime | None,
) -> RunReport:
    started = now or datetime.now(UTC)
    report = RunReport(source.name)
    try:
        result = source.fetch(client)
        rows = []
        for offer in result.offers:
            verdict = judge_offer(offer, profile)
            report.kept += verdict.kept
            rows.append(to_row(offer, verdict, started))
        counts = repository.upsert_offers(session, rows)
        report.fetched = len(result.offers)
        report.added, report.updated = counts.added, counts.updated
        report.warnings = result.warnings
        report.status = "ok" if result.complete and not result.warnings else "partial"
        if source.lists_every_open_offer and result.complete and result.offers:
            gone = repository.mark_gone(session, source.name, started - GONE_AFTER, started)
            if gone is None:
                report.warnings.append("too many offers missing at once: none retired")
                report.status = "partial"
            else:
                report.gone = gone
    except Exception as error:
        session.rollback()
        report = RunReport(source.name, status="failed", error=f"{type(error).__name__}: {error}")
    session.add(
        SourceRun(
            source=source.name,
            started_at=started,
            finished_at=datetime.now(UTC),
            status=report.status,
            fetched=report.fetched,
            kept=report.kept,
            added=report.added,
            updated=report.updated,
            gone=report.gone,
            warnings=report.warnings[:50],
            error=report.error,
        )
    )
    session.commit()
    return report


def refilter(session: Session, profile: SearchProfile) -> int:
    """Judge every stored offer again, after `search.toml` changed. Returns how many changed."""
    changed = 0
    for offer in repository.stored_offers(session):
        verdict = judge(
            profile,
            title=offer.title,
            categories=offer.categories,
            workplace_type=WorkplaceType(offer.workplace_type),
            regions=offer.regions,
            timezones=offer.timezones,
        )
        reason = verdict.reject_reason.value if verdict.reject_reason else None
        if (offer.passed_filters, offer.reject_reason, offer.eligible) != (
            verdict.kept,
            reason,
            verdict.eligibility.eligible,
        ):
            offer.passed_filters = verdict.kept
            offer.reject_reason = reason
            offer.eligible = verdict.eligibility.eligible
            offer.remote_scope = verdict.eligibility.scope.value
            changed += 1
    session.flush()
    repository.link_duplicates(session)
    session.commit()
    return changed
