"""Job sources. One module per site, each mapping its payload to `OfferIn` (ADR 0002)."""

from dataclasses import dataclass, field
from typing import Protocol

from aurelijob.http import PoliteClient
from aurelijob.offers import OfferIn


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

    def fetch(self, client: PoliteClient) -> FetchResult: ...


def all_sources() -> list[Source]:
    from aurelijob.sources.himalayas import Himalayas
    from aurelijob.sources.jobicy import Jobicy

    return [Himalayas(), Jobicy()]
