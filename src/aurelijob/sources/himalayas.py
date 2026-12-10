"""Himalayas remote jobs, through the public search API.

Terms checked on 2026-12-10 (Himalayas API docs and terms): automated use allowed, no key needed
below the free limits, robots.txt allows `/jobs/api`. Conditions: keep `applicationLink`
unchanged for applying, show a visible link to Himalayas, and stop showing expired jobs.
"""

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from pydantic import ValidationError

from aurelijob.http import PoliteClient
from aurelijob.offers import OfferIn, WorkplaceType
from aurelijob.sources import FetchResult

SEARCH_URL = "https://himalayas.app/jobs/api/search"
PAGE_SIZE = 20


class Himalayas:
    name = "himalayas"
    label = "Himalayas"
    homepage = "https://himalayas.app"
    lists_every_open_offer = True

    def __init__(self, max_pages: int = 80) -> None:
        self.max_pages = max_pages

    def fetch(self, client: PoliteClient) -> FetchResult:
        """Every offer open worldwide; the digital ones are picked later by the filters."""
        result = FetchResult()
        for page in range(1, self.max_pages + 1):
            payload = client.get_json(SEARCH_URL, {"worldwide": "true", "page": page})
            jobs: list[dict[str, Any]] = payload.get("jobs") or []
            for job in jobs:
                try:
                    result.offers.append(to_offer(job))
                except (ValidationError, KeyError, TypeError, ValueError) as error:
                    result.warnings.append(f"skipped {job.get('guid', '?')}: {error}")
            if not jobs or page * PAGE_SIZE >= int(payload.get("totalCount", 0)):
                return result
        result.complete = False
        result.warnings.append(f"stopped at the page limit ({self.max_pages})")
        return result


def to_offer(job: dict[str, Any]) -> OfferIn:
    regions = tuple(job.get("locationRestrictions") or ())
    return OfferIn(
        source=Himalayas.name,
        source_job_id=job["guid"],
        url=job["guid"],
        apply_url=job.get("applicationLink") or None,
        title=job["title"].strip(),
        company=job["companyName"].strip(),
        workplace_type=WorkplaceType.REMOTE,
        location_raw=", ".join(regions) or "Worldwide",
        regions=regions,
        timezones=tuple(float(tz) for tz in job.get("timezoneRestrictions") or ()),
        employment_type=job.get("employmentType") or None,
        seniority=", ".join(job.get("seniority") or ()) or None,
        salary_min=_decimal(job.get("minSalary")),
        salary_max=_decimal(job.get("maxSalary")),
        salary_currency=job.get("currency") or None,
        salary_period=job.get("salaryPeriod") or None,
        categories=tuple(job.get("parentCategories") or ()),
        description_html=job.get("description") or "",
        posted_at=_timestamp(job.get("pubDate")),
        expires_at=_timestamp(job.get("expiryDate")),
        raw=job,
    )


def _decimal(value: object) -> Decimal | None:
    try:
        return Decimal(str(value)) if value not in (None, "", 0, "0") else None
    except InvalidOperation:
        return None


def _timestamp(value: object) -> datetime | None:
    return datetime.fromtimestamp(int(str(value)), UTC) if value else None
