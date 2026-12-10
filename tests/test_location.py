import pytest

from aurelijob.location import eligibility, title_restriction
from aurelijob.offers import RemoteScope, WorkplaceType

REMOTE = WorkplaceType.REMOTE
ALL_ZONES = (-5.0, 0.0, 3.0, 8.0)


@pytest.mark.parametrize("regions", [(), ("Anywhere",), ("Worldwide",)])
def test_remote_without_restriction_is_open_worldwide(regions: tuple[str, ...]) -> None:
    result = eligibility(REMOTE, regions, ())
    assert result.scope is RemoteScope.WORLDWIDE
    assert result.eligible


@pytest.mark.parametrize("regions", [("EMEA",), ("EMEA", "LATAM", "USA"), ("Africa Only",)])
def test_regions_holding_madagascar_are_open(regions: tuple[str, ...]) -> None:
    result = eligibility(REMOTE, regions, ())
    assert result.scope is RemoteScope.REGION
    assert result.eligible


def test_country_list_without_madagascar_is_closed() -> None:
    result = eligibility(REMOTE, ("UK", "USA"), ())
    assert result.scope is RemoteScope.COUNTRIES
    assert not result.eligible
    assert result.reason == "location"


def test_country_list_with_madagascar_is_open() -> None:
    assert eligibility(REMOTE, ("France", "Madagascar"), ()).eligible


def test_time_zones_without_utc_plus_3_close_a_worldwide_offer() -> None:
    result = eligibility(REMOTE, (), (-8.0, -5.0, 0.0))
    assert not result.eligible
    assert result.reason == "timezone"


def test_time_zones_with_utc_plus_3_keep_it_open() -> None:
    assert eligibility(REMOTE, (), ALL_ZONES).eligible


def test_onsite_offer_is_open_only_in_madagascar() -> None:
    assert eligibility(WorkplaceType.ONSITE, ("Madagascar",), ()).eligible
    assert not eligibility(WorkplaceType.ONSITE, ("France",), ()).eligible


@pytest.mark.parametrize(
    ("title", "place"),
    [
        ("PHP Backend Developer (Laravel) - UKRAINE ONLY", "ukraine"),
        ("Middle Product Manager (UKRAINE only)", "ukraine"),
        ("Data Engineer | US Only", "us"),
        ("Python Developer, Remote US only", "us"),
    ],
)
def test_title_restriction_names_the_place(title: str, place: str) -> None:
    assert title_restriction(title) == place


@pytest.mark.parametrize(
    "title",
    [
        "Python Developer",
        "Data Engineer (Remote only)",
        "Support Engineer - EMEA only",
        "Translator - Native English only",
        "Backend Developer (Madagascar only)",
    ],
)
def test_title_restriction_ignores_harmless_mentions(title: str) -> None:
    assert title_restriction(title) is None


def test_a_place_only_in_the_title_closes_a_worldwide_offer() -> None:
    result = eligibility(REMOTE, (), ALL_ZONES, "PHP Developer - UKRAINE ONLY")
    assert not result.eligible
    assert result.reason == "location"
