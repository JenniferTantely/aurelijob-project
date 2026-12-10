import httpx
import respx

from aurelijob.collect import judge_offer
from aurelijob.http import PoliteClient
from aurelijob.normalize import html_to_text
from aurelijob.offers import WorkplaceType
from aurelijob.sources import madajob
from aurelijob.sources.madajob import Madajob, parse_detail, parse_listing
from tests.helpers import FIXTURES, project_profile

LISTING = (FIXTURES / "madajob_jobs.html").read_text(encoding="utf-8")
DETAIL = (FIXTURES / "madajob_detail.html").read_text(encoding="utf-8")


def polite() -> PoliteClient:
    return PoliteClient(min_interval=0.0, sleep=lambda _: None)


def test_listing_reads_every_card() -> None:
    cards = parse_listing(LISTING)
    assert [c.slug for c in cards] == [
        "infographiste",
        "charge-e-de-facturation-et-de-controle-comptable",
        "charge-e-du-marketing-operationnel",
        "pupitreur-informatique",
    ]
    last = cards[-1]
    assert (last.title, last.company, last.city) == (
        "Pupitreur Informatique",
        "madajob",
        "ANTANANARIVO",
    )
    assert (last.category, last.contract) == ("INFORMATIQUE", "Intérim")
    assert last.posted_at is not None


def test_detail_reads_the_work_mode_and_the_description() -> None:
    detail = parse_detail(DETAIL)
    assert detail.workplace is WorkplaceType.ONSITE
    assert "Licence en Informatique" in detail.description
    assert "\n- Attitude proactive" in detail.description


def test_offer_text_loses_the_unicode_bold_letters() -> None:
    card = parse_listing(LISTING)[-1]
    offer = madajob.to_offer(card, parse_detail(DETAIL))
    assert html_to_text(offer.description_html).startswith("🎯 Profil recherché")
    assert offer.location_raw == "Antananarivo, Madagascar"


def test_an_it_job_in_madagascar_is_kept() -> None:
    card = parse_listing(LISTING)[-1]
    offer = madajob.to_offer(card, parse_detail(DETAIL))
    assert judge_offer(offer, project_profile()).kept


def test_the_category_of_the_employer_sector_does_not_make_a_job_digital() -> None:
    card = parse_listing(LISTING)[1]  # accounting job filed under TELECOMMUNICATION
    assert not judge_offer(madajob.to_offer(card, None), project_profile()).kept


@respx.mock
def test_reads_only_the_pages_of_offers_that_could_be_digital() -> None:
    respx.get(madajob.LIST_URL).respond(text=LISTING)
    details = respx.get(url__startswith=f"{madajob.LIST_URL}/").respond(text=DETAIL)
    with polite() as client:
        result = Madajob(project_profile()).fetch(client)
    assert len(result.offers) == 4
    assert {call.request.url.path for call in details.calls} == {
        "/jobs/infographiste",
        "/jobs/pupitreur-informatique",
    }
    assert result.complete


@respx.mock
def test_a_missing_offer_page_keeps_the_offer_with_a_warning() -> None:
    respx.get(madajob.LIST_URL).respond(text=LISTING)
    respx.get(url__startswith=f"{madajob.LIST_URL}/").mock(return_value=httpx.Response(404))
    with polite() as client:
        result = Madajob().fetch(client)
    assert len(result.offers) == 4
    assert len(result.warnings) == 4


@respx.mock
def test_an_empty_listing_is_reported_as_incomplete() -> None:
    respx.get(madajob.LIST_URL).respond(text="<html><body>Maintenance</body></html>")
    with polite() as client:
        result = Madajob().fetch(client)
    assert not result.complete
    assert "layout" in result.warnings[0]
