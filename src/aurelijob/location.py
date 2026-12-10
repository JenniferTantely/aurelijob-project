"""Can someone living in Madagascar apply? Decided from the regions and time zones of an offer."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from aurelijob.normalize import fold
from aurelijob.offers import RemoteScope, WorkplaceType

MADAGASCAR_UTC_OFFSET = 3.0
MADAGASCAR_NAMES = frozenset({"madagascar", "mg"})
WORLDWIDE_NAMES = frozenset({"anywhere", "worldwide", "global", "remote", "world"})
# Regions that hold Madagascar.
REGIONS_WITH_MADAGASCAR = frozenset(
    {"emea", "africa", "sub-saharan africa", "east africa", "indian ocean"}
)


# "Ukraine only", "(US ONLY)", "- LATAM only": a restriction written in the title, which some
# sources leave out of their location field.
_TITLE_ONLY = re.compile(r"(?:^|[(\[\-|,/:]\s*)([a-z][a-z .&]{0,30}?)\s+only\b")
# Words before "only" that do not close the offer to Madagascar.
_HARMLESS_BEFORE_ONLY = frozenset(
    {"english", "french", "native", "speakers", "speaker", "contract", "freelance", "part time"}
)


@dataclass(frozen=True)
class Eligibility:
    scope: RemoteScope
    eligible: bool
    reason: str | None = None
    """Why the offer is not open from Madagascar, when it is not."""


def _clean(regions: Sequence[str]) -> set[str]:
    return {" ".join(fold(r).replace("only", " ").split()) for r in regions if r.strip()}


def title_restriction(title: str) -> str | None:
    """The place a title restricts the offer to ("ukraine" in "PHP Developer - UKRAINE ONLY"),
    or None when the title says nothing that closes it to Madagascar."""
    for match in _TITLE_ONLY.finditer(fold(title)):
        place = " ".join(match.group(1).replace("remote", " ").split())
        words = set(place.split())
        if not place or words & (WORLDWIDE_NAMES | MADAGASCAR_NAMES | REGIONS_WITH_MADAGASCAR):
            continue
        if place in _HARMLESS_BEFORE_ONLY or words & _HARMLESS_BEFORE_ONLY:
            continue
        return place
    return None


def eligibility(
    workplace: WorkplaceType,
    regions: Sequence[str],
    timezones: Sequence[float],
    title: str = "",
) -> Eligibility:
    """Remote offers: open worldwide, to a region holding Madagascar, or to Madagascar itself,
    within an accepted time zone, and with no other place named "only" in the title.
    Other offers: only when they are in Madagascar."""
    names = _clean(regions)
    if workplace is not WorkplaceType.REMOTE:
        in_madagascar = bool(names & MADAGASCAR_NAMES)
        return Eligibility(
            RemoteScope.NOT_REMOTE, in_madagascar, None if in_madagascar else "location"
        )

    if not names or names & WORLDWIDE_NAMES:
        scope = RemoteScope.WORLDWIDE
    elif names & REGIONS_WITH_MADAGASCAR:
        scope = RemoteScope.REGION
    else:
        scope = RemoteScope.COUNTRIES

    if scope is RemoteScope.COUNTRIES and not names & MADAGASCAR_NAMES:
        return Eligibility(scope, eligible=False, reason="location")
    if title_restriction(title):
        return Eligibility(RemoteScope.COUNTRIES, eligible=False, reason="location")
    if timezones and MADAGASCAR_UTC_OFFSET not in timezones:
        return Eligibility(scope, eligible=False, reason="timezone")
    return Eligibility(scope, eligible=True)
