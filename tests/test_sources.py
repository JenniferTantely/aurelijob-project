from datetime import UTC, datetime
from decimal import Decimal

import respx

from aurelijob.http import PoliteClient
from aurelijob.offers import WorkplaceType
from aurelijob.sources import himalayas, jobicy
from aurelijob.sources.himalayas import Himalayas
from aurelijob.sources.jobicy import Jobicy
from tests.helpers import fixture


def polite() -> PoliteClient:
    return PoliteClient(min_interval=0.0, sleep=lambda _: None)


def test_himalayas_maps_every_field() -> None:
    job = fixture("himalayas_search.json")["jobs"][0]
    offer = himalayas.to_offer(job)
    assert offer.source == "himalayas"
    assert offer.source_job_id == job["guid"]
    assert str(offer.apply_url) == job["applicationLink"]
    assert offer.title == job["title"]
    assert offer.workplace_type is WorkplaceType.REMOTE
    assert offer.location_raw == "Worldwide"
    assert 3.0 in offer.timezones
    assert offer.categories == ("Developer",)
    assert offer.posted_at == datetime.fromtimestamp(int(job["pubDate"]), UTC)


@respx.mock
def test_himalayas_stops_when_every_offer_is_read() -> None:
    payload = fixture("himalayas_search.json")
    route = respx.get(himalayas.SEARCH_URL).respond(json=payload)
    with polite() as client:
        result = Himalayas().fetch(client)
    assert route.call_count == 1
    assert result.complete
    assert len(result.offers) == len(payload["jobs"])


@respx.mock
def test_himalayas_reports_an_incomplete_fetch_at_the_page_limit() -> None:
    payload = fixture("himalayas_search.json") | {"totalCount": 10_000}
    respx.get(himalayas.SEARCH_URL).respond(json=payload)
    with polite() as client:
        result = Himalayas(max_pages=2).fetch(client)
    assert not result.complete
    assert "page limit" in result.warnings[0]


@respx.mock
def test_himalayas_skips_a_broken_offer_with_a_warning() -> None:
    payload = fixture("himalayas_search.json")
    payload["jobs"][0] = {"guid": "broken"}
    respx.get(himalayas.SEARCH_URL).respond(json=payload)
    with polite() as client:
        result = Himalayas().fetch(client)
    assert len(result.offers) == len(payload["jobs"]) - 1
    assert result.warnings[0].startswith("skipped broken")


def test_jobicy_maps_every_field() -> None:
    job = fixture("jobicy_jobs.json")["jobs"][5]
    offer = jobicy.to_offer(job)
    assert offer.source == "jobicy"
    assert offer.source_job_id == str(job["id"])
    assert str(offer.url) == job["url"]
    assert offer.apply_url is None
    assert offer.regions == ("EMEA",)
    assert offer.categories == ("Software Engineering",)
    assert offer.posted_at == datetime.fromisoformat(job["pubDate"])


def test_jobicy_splits_a_list_of_regions() -> None:
    job = fixture("jobicy_jobs.json")["jobs"][0] | {"jobGeo": "EMEA,  LATAM,  USA"}
    assert jobicy.to_offer(job).regions == ("EMEA", "LATAM", "USA")


def test_jobicy_reads_salaries_as_decimals() -> None:
    job = fixture("jobicy_jobs.json")["jobs"][0] | {"salaryMin": "50000", "salaryMax": ""}
    offer = jobicy.to_offer(job)
    assert offer.salary_min == Decimal(50000)
    assert offer.salary_max is None


@respx.mock
def test_jobicy_follows_the_cursor() -> None:
    first = fixture("jobicy_jobs.json") | {"hasMore": True, "nextCursor": "abc"}
    second = fixture("jobicy_jobs.json")
    route = respx.get(jobicy.JOBS_URL)
    route.side_effect = [respx.MockResponse(json=first), respx.MockResponse(json=second)]
    with polite() as client:
        result = Jobicy().fetch(client)
    assert route.call_count == 2
    assert route.calls.last.request.url.params["cursor"] == "abc"
    assert result.complete
