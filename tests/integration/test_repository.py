from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from aurelijob import repository
from aurelijob.collect import collect, judge_offer, refilter, to_row
from aurelijob.db.models import Offer, SourceRun, Status
from aurelijob.http import PoliteClient
from aurelijob.offers import OfferIn
from aurelijob.repository import OfferQuery
from aurelijob.sources import FetchResult
from tests.helpers import make_offer, project_profile

NOW = datetime(2026, 12, 10, tzinfo=UTC)


def row(when: datetime = NOW, **changes: Any) -> dict[str, Any]:
    offer = make_offer(**changes)
    return to_row(offer, judge_offer(offer, project_profile()), when)


def stored(session: Session) -> list[Offer]:
    return list(session.scalars(select(Offer).order_by(Offer.id)))


def test_upsert_counts_new_and_updated_offers(session: Session) -> None:
    first = repository.upsert_offers(session, [row(), row(source_job_id="2")])
    again = repository.upsert_offers(session, [row(), row(source_job_id="3")])
    assert (first.added, first.updated) == (2, 0)
    assert (again.added, again.updated) == (1, 1)


def test_upsert_keeps_first_seen_and_refreshes_last_seen(session: Session) -> None:
    later = NOW + timedelta(days=2)
    repository.upsert_offers(session, [row()])
    repository.upsert_offers(session, [row(later, title="Senior Python Developer")])
    (offer,) = stored(session)
    assert offer.first_seen_at == NOW
    assert offer.last_seen_at == later
    assert offer.title == "Senior Python Developer"


def test_upsert_never_erases_a_value_with_a_missing_one(session: Session) -> None:
    repository.upsert_offers(session, [row(seniority="Senior")])
    repository.upsert_offers(session, [row(seniority=None)])
    assert stored(session)[0].seniority == "Senior"


def test_same_job_from_two_sources_is_shown_once(session: Session) -> None:
    repository.upsert_offers(session, [row(source="himalayas"), row(source="jobicy")])
    repository.link_duplicates(session)
    offers, total = repository.search_offers(session, OfferQuery(), NOW)
    assert total == 1
    assert offers[0].source == "himalayas"
    assert offers[0].duplicates == ["jobicy"]


def test_search_hides_rejected_expired_and_hidden_offers(session: Session) -> None:
    repository.upsert_offers(
        session,
        [
            row(source_job_id="kept", title="Kept Python Developer"),
            row(source_job_id="closed", regions=("UK",)),
            row(source_job_id="old", expires_at=NOW - timedelta(days=1)),
            row(source_job_id="hidden", title="Hidden Python Developer"),
        ],
    )
    hidden = next(o for o in stored(session) if o.source_job_id == "hidden")
    repository.save_state(session, hidden.id, status=Status.HIDDEN, starred=False, notes="")
    offers, _ = repository.search_offers(session, OfferQuery(), NOW)
    assert [o.title for o in offers] == ["Kept Python Developer"]

    everything = OfferQuery(
        include_rejected=True,
        include_expired=True,
        eligible_only=False,
        statuses=tuple(Status),
    )
    assert repository.search_offers(session, everything, NOW)[1] == 4


def test_search_matches_text_in_the_description(session: Session) -> None:
    repository.upsert_offers(
        session,
        [
            row(source_job_id="1", description_html="<p>We use Django.</p>"),
            row(source_job_id="2", title="Go Developer"),
        ],
    )
    offers, _ = repository.search_offers(session, OfferQuery(text="django"), NOW)
    assert [o.title for o in offers] == ["Python Developer"]


def test_state_is_saved_and_read_back(session: Session) -> None:
    repository.upsert_offers(session, [row()])
    offer_id = stored(session)[0].id
    repository.save_state(session, offer_id, status=Status.APPLIED, starred=True, notes="Sent")
    repository.save_state(session, offer_id, status=Status.INTERVIEW, starred=True, notes="Call")
    (view,) = repository.search_offers(session, OfferQuery(), NOW)[0]
    assert (view.status, view.starred, view.notes) == (Status.INTERVIEW, True, "Call")


class FakeSource:
    label = "Fake"
    homepage = "https://example.com"

    def __init__(
        self,
        name: str,
        offers: list[OfferIn] | None = None,
        fail: bool = False,
        lists_every_open_offer: bool = False,
    ):
        self.name = name
        self.lists_every_open_offer = lists_every_open_offer
        self._offers = offers or []
        self._fail = fail

    def fetch(self, client: PoliteClient) -> FetchResult:
        if self._fail:
            raise RuntimeError("blocked")
        return FetchResult(offers=self._offers)


def test_collect_records_each_run_and_survives_a_failing_source(session: Session) -> None:
    good = FakeSource(
        "good",
        [make_offer(source="good"), make_offer(source="good", regions=("UK",), source_job_id="2")],
    )
    bad = FakeSource("bad", fail=True)
    with PoliteClient() as client:
        reports = collect(session, [bad, good], project_profile(), client, now=NOW)
    assert [(r.source, r.status) for r in reports] == [("bad", "failed"), ("good", "ok")]
    assert (reports[1].fetched, reports[1].kept, reports[1].added) == (2, 1, 2)
    runs = {r.source: r for r in repository.latest_runs(session)}
    assert runs["bad"].error == "RuntimeError: blocked"
    assert session.scalar(select(SourceRun.kept).where(SourceRun.source == "good")) == 1


def test_refilter_applies_a_changed_profile(session: Session) -> None:
    repository.upsert_offers(session, [row(title="Sales Lead", categories=())])
    assert not stored(session)[0].passed_filters
    profile = project_profile().model_copy(
        update={
            "digital": project_profile().digital.model_copy(
                update={"exclude_title_keywords": (), "title_keywords": ("sales lead",)}
            )
        }
    )
    assert refilter(session, profile) == 1
    assert stored(session)[0].passed_filters


def test_offers_missing_from_an_exhaustive_source_are_retired(session: Session) -> None:
    old = NOW - timedelta(days=5)
    repository.upsert_offers(
        session, [row(old, source="good", source_job_id=str(i)) for i in range(1, 5)]
    )
    still_listed = [make_offer(source="good", source_job_id=str(i)) for i in (1, 2, 3)]
    source = FakeSource("good", still_listed, lists_every_open_offer=True)
    with PoliteClient() as client:
        (report,) = collect(session, [source], project_profile(), client, now=NOW)
    assert report.gone == 1
    gone = [o.source_job_id for o in stored(session) if o.gone_at is not None]
    assert gone == ["4"]
    # Offers 1 to 3 share a title and a company: shown once.
    assert repository.search_offers(session, OfferQuery(), NOW)[1] == 1


def test_nothing_is_retired_when_most_offers_vanish_at_once(session: Session) -> None:
    old = NOW - timedelta(days=5)
    repository.upsert_offers(
        session, [row(old, source="good", source_job_id=str(i)) for i in range(1, 13)]
    )
    source = FakeSource("good", [make_offer(source="good")], lists_every_open_offer=True)
    with PoliteClient() as client:
        (report,) = collect(session, [source], project_profile(), client, now=NOW)
    assert report.status == "partial"
    assert all(o.gone_at is None for o in stored(session))


def test_a_retired_offer_comes_back_when_it_is_listed_again(session: Session) -> None:
    repository.upsert_offers(session, [row(NOW - timedelta(days=5))])
    assert repository.mark_gone(session, "test", NOW, NOW) == 1
    repository.upsert_offers(session, [row()])
    assert stored(session)[0].gone_at is None


def test_feeds_of_recent_offers_retire_nothing(session: Session) -> None:
    repository.upsert_offers(session, [row(NOW - timedelta(days=30), source="good")])
    source = FakeSource("good", [make_offer(source="good", source_job_id="2")])
    with PoliteClient() as client:
        (report,) = collect(session, [source], project_profile(), client, now=NOW)
    assert report.gone == 0
