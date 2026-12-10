"""Job sources. One module per site, each mapping its payload to `OfferIn` (ADR 0002)."""

from dataclasses import dataclass, field
from typing import Protocol

from aurelijob.http import PoliteClient
from aurelijob.offers import OfferIn
from aurelijob.search_profile import SearchProfile


@dataclass
class FetchResult:
    offers: list[OfferIn] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    complete: bool = True
    """False when the fetch stopped early (page limit): offers missing from it are not gone."""


class Source(Protocol):
    name: str
    """Stable identifier, stored with each offer."""
    label: str
    """Name shown in the dashboard, with a link to `homepage` (the sources ask for credit)."""
    homepage: str
    lists_every_open_offer: bool
    """True when a complete fetch returns every open offer, so an offer missing from a few
    runs in a row is gone. False for feeds limited to recent offers (Jobicy: 7 days)."""

    def fetch(self, client: PoliteClient) -> FetchResult: ...


def all_sources(profile: SearchProfile | None = None) -> list[Source]:
    """Every source. With a profile, sources that read one page per offer skip the offers that
    cannot be digital jobs, to spare the site."""
    from aurelijob.sources.himalayas import Himalayas
    from aurelijob.sources.jobicy import Jobicy
    from aurelijob.sources.madajob import Madajob

    return [Himalayas(), Jobicy(), Madajob(profile)]
