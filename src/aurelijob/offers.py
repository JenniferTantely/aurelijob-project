"""The offer as every source delivers it, before filters and storage."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class WorkplaceType(StrEnum):
    REMOTE = "remote"
    HYBRID = "hybrid"
    ONSITE = "onsite"
    UNKNOWN = "unknown"


class RemoteScope(StrEnum):
    """How widely a remote offer is open."""

    WORLDWIDE = "worldwide"
    REGION = "region"  # a region that holds Madagascar: EMEA, Africa
    COUNTRIES = "countries"  # a list of countries or other regions
    NOT_REMOTE = "not_remote"


class OfferIn(BaseModel):
    """One offer mapped from a source payload. Each source module builds these and nothing else."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    source: str
    source_job_id: str
    url: HttpUrl
    apply_url: HttpUrl | None = None
    title: str = Field(min_length=1)
    company: str = Field(min_length=1)
    workplace_type: WorkplaceType = WorkplaceType.REMOTE
    location_raw: str | None = None
    regions: tuple[str, ...] = ()
    """Countries or regions the offer is open to, as written by the source; empty: anywhere."""
    timezones: tuple[float, ...] = ()
    """Accepted UTC offsets; empty means any."""
    employment_type: str | None = None
    seniority: str | None = None
    salary_min: Decimal | None = None
    salary_max: Decimal | None = None
    salary_currency: str | None = None
    salary_period: str | None = None
    categories: tuple[str, ...] = ()
    description_html: str = ""
    posted_at: datetime | None = None
    expires_at: datetime | None = None
    raw: dict[str, Any] = Field(default_factory=dict)
