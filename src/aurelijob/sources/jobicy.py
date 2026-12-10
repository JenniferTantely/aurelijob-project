"""Jobicy remote jobs, through the public API.

Terms checked on 2026-12-10 (API docs at https://jobi.cy/apidocs, and the notice in each
response): free, no key, storing and redistributing allowed with credit. Conditions: credit
Jobicy with a direct link, and send applicants to the job `url` of the feed. The API only
returns jobs from the last 7 days.
"""

from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from pydantic import ValidationError

from aurelijob.http import PoliteClient
from aurelijob.offers import OfferIn, WorkplaceType
from aurelijob.sources import FetchResult

JOBS_URL = "https://jobicy.com/api/jobs"
# Server-side filters; the location filter is approximate, so `location.py` checks again.
GEO = "anywhere,emea"
INDUSTRIES = (
    "engineering,data-science,admin,cybersecurity,qa-testing,web-app-design,technical-support,seo"
)


class Jobicy:
    name = "jobicy"
    label = "Jobicy"
    homepage = "https://jobicy.com"
    lists_every_open_offer = False

    def __init__(self, max_pages: int = 10) -> None:
        self.max_pages = max_pages

    def fetch(self, client: PoliteClient) -> FetchResult:
        result = FetchResult()
        params: dict[str, str | int] = {"count": 100, "geo": GEO, "industry": INDUSTRIES}
        for _ in range(self.max_pages):
            payload = client.get_json(JOBS_URL, params)
            for job in payload.get("jobs") or []:
                try:
                    result.offers.append(to_offer(job))
                except (ValidationError, KeyError, TypeError, ValueError) as error:
                    result.warnings.append(f"skipped {job.get('id', '?')}: {error}")
            cursor = payload.get("nextCursor")
            if not payload.get("hasMore") or not cursor:
                return result
            params = {**params, "cursor": cursor}
        result.complete = False
        result.warnings.append(f"stopped at the page limit ({self.max_pages})")
        return result


def to_offer(job: dict[str, Any]) -> OfferIn:
    geo = str(job.get("jobGeo") or "")
    regions = tuple(part.strip() for part in geo.split(",") if part.strip())
    return OfferIn(
        source=Jobicy.name,
        source_job_id=str(job["id"]),
        url=job["url"],
        title=job["jobTitle"].strip(),
        company=job["companyName"].strip(),
        workplace_type=WorkplaceType.REMOTE,
        location_raw=geo or None,
        regions=regions,
        employment_type=", ".join(job.get("jobType") or ()) or None,
        seniority=job.get("jobLevel") if job.get("jobLevel") not in (None, "", "Any") else None,
        salary_min=_decimal(job.get("salaryMin")),
        salary_max=_decimal(job.get("salaryMax")),
        salary_currency=job.get("salaryCurrency") or None,
        salary_period=job.get("salaryPeriod") or None,
        categories=tuple(job.get("jobIndustry") or ()),
        description_html=job.get("jobDescription") or "",
        posted_at=_datetime(job.get("pubDate")),
        expires_at=_datetime(job.get("expiryDate")),
        raw=job,
    )


def _decimal(value: object) -> Decimal | None:
    try:
        return Decimal(str(value)) if value not in (None, "", 0, "0") else None
    except InvalidOperation:
        return None


def _datetime(value: object) -> datetime | None:
    return datetime.fromisoformat(str(value)) if value else None
