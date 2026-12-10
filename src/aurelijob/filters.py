"""Decide whether an offer is kept, and why not when it is not."""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from aurelijob.location import Eligibility, eligibility
from aurelijob.offers import WorkplaceType
from aurelijob.search_profile import SearchProfile


class RejectReason(StrEnum):
    EXCLUDED_TITLE = "excluded_title"
    NOT_DIGITAL = "not_digital"
    LOCATION = "location"
    TIMEZONE = "timezone"


@dataclass(frozen=True)
class Verdict:
    eligibility: Eligibility
    reject_reason: RejectReason | None

    @property
    def kept(self) -> bool:
        return self.reject_reason is None


def judge(
    profile: SearchProfile,
    *,
    title: str,
    categories: Sequence[str],
    workplace_type: WorkplaceType,
    regions: Sequence[str],
    timezones: Sequence[float],
) -> Verdict:
    """Keep digital jobs open from Madagascar. The title exclusions win over everything."""
    place = eligibility(workplace_type, regions, timezones, title)
    if profile.title_is_excluded(title):
        return Verdict(place, RejectReason.EXCLUDED_TITLE)
    if not (profile.has_digital_category(tuple(categories)) or profile.title_is_digital(title)):
        return Verdict(place, RejectReason.NOT_DIGITAL)
    if not place.eligible:
        return Verdict(place, RejectReason(place.reason or RejectReason.LOCATION))
    return Verdict(place, None)
