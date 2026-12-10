"""Reads and writes of offers, user states and runs. The only module that queries the tables."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    ColumnElement,
    Select,
    and_,
    func,
    literal_column,
    or_,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import distinct_on, insert
from sqlalchemy.orm import Session

from aurelijob.db.models import Offer, OfferState, SourceRun, Status

BATCH_SIZE = 500
# Columns a new collection may refresh. A missing incoming value never erases a stored one.
_REFRESHED = (
    "url",
    "apply_url",
    "title",
    "company",
    "dedupe_key",
    "workplace_type",
    "remote_scope",
    "location_raw",
    "regions",
    "timezones",
    "eligible",
    "employment_type",
    "seniority",
    "salary_min",
    "salary_max",
    "salary_currency",
    "salary_period",
    "categories",
    "description_html",
    "description_text",
    "content_hash",
    "passed_filters",
    "reject_reason",
    "posted_at",
    "expires_at",
    "last_seen_at",
    "gone_at",
    "raw",
)
# Columns that are legitimately reset to NULL by a new collection.
_NULLABLE_ON_PURPOSE = frozenset({"reject_reason", "gone_at"})
# A source run that would retire more than this share of its open offers is suspicious (a
# layout change, a partial answer): nothing is retired then.
# Below MIN_GUARDED_OFFERS open offers, a small source may legitimately empty out.
MAX_GONE_SHARE = 0.5
MIN_GUARDED_OFFERS = 10


@dataclass(frozen=True)
class UpsertCounts:
    added: int = 0
    updated: int = 0


def upsert_offers(session: Session, rows: Sequence[dict[str, Any]]) -> UpsertCounts:
    """Insert new offers and refresh known ones, keyed on (source, source_job_id).
    `first_seen_at` and the user's own data are never changed."""
    unique = list({(r["source"], r["source_job_id"]): r for r in rows}.values())
    added = updated = 0
    for start in range(0, len(unique), BATCH_SIZE):
        statement = insert(Offer).values(unique[start : start + BATCH_SIZE])
        excluded = statement.excluded
        refreshed: dict[str, Any] = {
            name: excluded[name]
            if name in _NULLABLE_ON_PURPOSE
            else func.coalesce(excluded[name], Offer.__table__.c[name])
            for name in _REFRESHED
        }
        upsert = statement.on_conflict_do_update(
            index_elements=["source", "source_job_id"], set_=refreshed
        ).returning(literal_column("xmax = 0", Boolean))
        for (inserted,) in session.execute(upsert):
            if inserted:
                added += 1
            else:
                updated += 1
    return UpsertCounts(added, updated)


def link_duplicates(session: Session) -> None:
    """Point every kept offer to the oldest kept offer with the same dedupe key, or to nothing
    when it is that oldest one. Duplicates are linked, never deleted."""
    canonical = (
        select(Offer.dedupe_key, func.min(Offer.id).label("id"))
        .where(Offer.passed_filters)
        .group_by(Offer.dedupe_key)
        .subquery()
    )
    target = func.nullif(canonical.c.id, Offer.id)
    session.execute(
        update(Offer)
        .where(
            Offer.dedupe_key == canonical.c.dedupe_key,
            Offer.passed_filters,
            Offer.duplicate_of_id.is_distinct_from(target),
        )
        .values(duplicate_of_id=target)
    )
    session.execute(
        update(Offer)
        .where(~Offer.passed_filters, Offer.duplicate_of_id.is_not(None))
        .values(duplicate_of_id=None)
    )


def mark_gone(session: Session, source: str, seen_before: datetime, now: datetime) -> int | None:
    """Retire the open offers of `source` last seen before `seen_before`. Returns how many,
    or None when that would retire more than MAX_GONE_SHARE of many (nothing is changed)."""
    open_offers = and_(Offer.source == source, Offer.gone_at.is_(None))
    total = session.scalar(select(func.count()).where(open_offers)) or 0
    stale = and_(open_offers, Offer.last_seen_at < seen_before)
    gone = session.scalar(select(func.count()).where(stale)) or 0
    if total >= MIN_GUARDED_OFFERS and gone / total > MAX_GONE_SHARE:
        return None
    if gone:
        session.execute(update(Offer).where(stale).values(gone_at=now))
    return gone


@dataclass(frozen=True)
class OfferQuery:
    """The dashboard filters. The defaults show what I want to see first."""

    text: str = ""
    sources: tuple[str, ...] = ()
    statuses: tuple[Status, ...] = ()
    """Empty means every status except `hidden`."""
    eligible_only: bool = True
    posted_within_days: int | None = None
    starred_only: bool = False
    include_rejected: bool = False
    include_duplicates: bool = False
    include_expired: bool = False
    """Also show offers past their expiry date or gone from their source."""
    limit: int = 50
    offset: int = 0


@dataclass(frozen=True)
class OfferView:
    id: int
    source: str
    url: str
    apply_url: str | None
    title: str
    company: str
    location_raw: str | None
    remote_scope: str
    eligible: bool
    employment_type: str | None
    seniority: str | None
    salary_min: Decimal | None
    salary_max: Decimal | None
    salary_currency: str | None
    salary_period: str | None
    categories: list[str]
    description_text: str
    passed_filters: bool
    reject_reason: str | None
    posted_at: datetime | None
    expires_at: datetime | None
    first_seen_at: datetime
    status: Status = Status.NEW
    starred: bool = False
    notes: str = ""
    duplicates: list[str] = field(default_factory=list)


def _conditions(query: OfferQuery, now: datetime) -> list[ColumnElement[bool]]:
    status = func.coalesce(OfferState.status, Status.NEW.value)
    conditions: list[ColumnElement[bool]] = []
    if text := query.text.strip():
        conditions.append(
            or_(
                Offer.title.icontains(text, autoescape=True),
                Offer.company.icontains(text, autoescape=True),
                Offer.description_text.icontains(text, autoescape=True),
            )
        )
    if query.sources:
        conditions.append(Offer.source.in_(query.sources))
    if query.statuses:
        conditions.append(status.in_([s.value for s in query.statuses]))
    else:
        conditions.append(status != Status.HIDDEN.value)
    if query.eligible_only:
        conditions.append(Offer.eligible.is_(True))
    if query.posted_within_days is not None:
        since = now - timedelta(days=query.posted_within_days)
        conditions.append(func.coalesce(Offer.posted_at, Offer.first_seen_at) >= since)
    if query.starred_only:
        conditions.append(OfferState.starred.is_(True))
    if not query.include_rejected:
        conditions.append(Offer.passed_filters.is_(True))
    if not query.include_duplicates:
        conditions.append(Offer.duplicate_of_id.is_(None))
    if not query.include_expired:
        conditions.append(or_(Offer.expires_at.is_(None), Offer.expires_at > now))
        conditions.append(Offer.gone_at.is_(None))
    return conditions


def _base(query: OfferQuery, now: datetime) -> Select[Offer, OfferState]:
    return (
        select(Offer, OfferState)
        .outerjoin(OfferState, OfferState.offer_id == Offer.id)
        .where(and_(*_conditions(query, now)))
    )


def search_offers(
    session: Session, query: OfferQuery, now: datetime
) -> tuple[list[OfferView], int]:
    """One page of offers, newest first, and the total count for the filters."""
    base = _base(query, now)
    total = session.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = session.execute(
        base.order_by(func.coalesce(Offer.posted_at, Offer.first_seen_at).desc(), Offer.id.desc())
        .limit(query.limit)
        .offset(query.offset)
    ).all()
    offers = [_view(offer, state) for offer, state in rows]
    _attach_duplicate_sources(session, offers)
    return offers, total


def _attach_duplicate_sources(session: Session, offers: list[OfferView]) -> None:
    if not offers:
        return
    rows = session.execute(
        select(Offer.duplicate_of_id, Offer.source).where(
            Offer.duplicate_of_id.in_([o.id for o in offers])
        )
    ).all()
    by_id = {o.id: o for o in offers}
    for canonical_id, source in rows:
        if canonical_id is not None and source not in by_id[canonical_id].duplicates:
            by_id[canonical_id].duplicates.append(source)


def _view(offer: Offer, state: OfferState | None) -> OfferView:
    return OfferView(
        id=offer.id,
        source=offer.source,
        url=offer.url,
        apply_url=offer.apply_url,
        title=offer.title,
        company=offer.company,
        location_raw=offer.location_raw,
        remote_scope=offer.remote_scope,
        eligible=offer.eligible,
        employment_type=offer.employment_type,
        seniority=offer.seniority,
        salary_min=offer.salary_min,
        salary_max=offer.salary_max,
        salary_currency=offer.salary_currency,
        salary_period=offer.salary_period,
        categories=list(offer.categories),
        description_text=offer.description_text,
        passed_filters=offer.passed_filters,
        reject_reason=offer.reject_reason,
        posted_at=offer.posted_at,
        expires_at=offer.expires_at,
        first_seen_at=offer.first_seen_at,
        status=Status(state.status) if state else Status.NEW,
        starred=state.starred if state else False,
        notes=state.notes if state else "",
    )


def save_state(
    session: Session, offer_id: int, *, status: Status, starred: bool, notes: str
) -> None:
    values = {"status": status.value, "starred": starred, "notes": notes}
    statement = insert(OfferState).values(offer_id=offer_id, **values)
    session.execute(
        statement.on_conflict_do_update(
            index_elements=["offer_id"], set_={**values, "updated_at": func.now()}
        )
    )


def latest_runs(session: Session) -> list[SourceRun]:
    """The most recent run of each source."""
    statement = (
        select(SourceRun)
        .ext(distinct_on(SourceRun.source))
        .order_by(SourceRun.source, SourceRun.started_at.desc())
    )
    return list(session.scalars(statement))


def stored_offers(session: Session) -> Iterable[Offer]:
    """Every stored offer, read in chunks: for running the filters again."""
    return session.scalars(select(Offer).execution_options(yield_per=BATCH_SIZE))
