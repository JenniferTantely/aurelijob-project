"""Madajob, a recruitment agency in Madagascar, through its public job pages (no API or feed).

Checked on 2026-12-10: no robots.txt (404), and its terms of use say nothing about automated
access, scraping or reuse (ADR 0002). Asako, MadagascarEmploi and PortalJob forbid it in their
terms, so they are not sources. One listing page holds every open offer; each offer page is
read for its description, at most one request per second.
"""

from dataclasses import dataclass
from datetime import datetime
from html import escape

import httpx
from pydantic import ValidationError
from selectolax.lexbor import LexborHTMLParser, LexborNode

from aurelijob.http import PoliteClient
from aurelijob.offers import OfferIn, WorkplaceType
from aurelijob.search_profile import SearchProfile
from aurelijob.sources import FetchResult

BASE_URL = "https://madajob.mg"
LIST_URL = f"{BASE_URL}/jobs"
WORKPLACES = {
    "on_site": WorkplaceType.ONSITE,
    "remote": WorkplaceType.REMOTE,
    "hybrid": WorkplaceType.HYBRID,
}


@dataclass(frozen=True)
class Card:
    """What the listing page shows for one offer."""

    slug: str
    title: str
    company: str
    city: str
    category: str
    contract: str
    posted_at: datetime | None


@dataclass(frozen=True)
class Detail:
    workplace: WorkplaceType
    description: str


class Madajob:
    name = "madajob"
    label = "Madajob"
    homepage = BASE_URL
    lists_every_open_offer = True

    def __init__(self, profile: SearchProfile | None = None) -> None:
        self._profile = profile

    def fetch(self, client: PoliteClient) -> FetchResult:
        result = FetchResult()
        cards = parse_listing(client.get_text(LIST_URL))
        if not cards:
            result.complete = False
            result.warnings.append("no offer on the listing page: has the layout changed?")
            return result
        for card in cards:
            detail = None
            if self._wants_detail(card):
                try:
                    detail = parse_detail(client.get_text(f"{LIST_URL}/{card.slug}"))
                except httpx.HTTPError as error:
                    result.warnings.append(f"no details for {card.slug}: {error}")
            try:
                result.offers.append(to_offer(card, detail))
            except ValidationError as error:
                result.warnings.append(f"skipped {card.slug}: {error}")
        return result

    def _wants_detail(self, card: Card) -> bool:
        return self._profile is None or self._profile.could_be_digital(card.title, (card.category,))


def _text_after_icon(root: LexborNode, icon: str) -> str:
    svg = root.css_first(f"svg.lucide-{icon}")
    return svg.parent.text(strip=True) if svg and svg.parent else ""


def parse_listing(html: str) -> list[Card]:
    cards = []
    for article in LexborHTMLParser(html).css("article.tf-card-pop"):
        link = article.css_first('h3 a[href^="/jobs/"]')
        if link is None:
            continue
        time = article.css_first("time")
        company = article.css_first("p span")
        contract = article.css_first("div.mt-2 span.uppercase")
        stamp = time.attributes.get("datetime") if time else None
        cards.append(
            Card(
                slug=(link.attributes.get("href") or "").removeprefix("/jobs/"),
                title=link.text(strip=True),
                company=company.text(strip=True) if company else "",
                city=_text_after_icon(article, "map-pin"),
                category=_text_after_icon(article, "layers"),
                contract=contract.text(strip=True) if contract else "",
                posted_at=datetime.fromisoformat(stamp) if stamp else None,
            )
        )
    return cards


def parse_detail(html: str) -> Detail:
    """The offer page: work mode tag, then the description as plain text with line breaks."""
    section = LexborHTMLParser(html).css_first("main article section")
    if section is None:
        raise ValueError("no offer on the page")
    blocks = [child for child in section.iter() if child.tag == "div"]
    tags = [span.text(strip=True) for span in blocks[0].css("span")] if blocks else []
    workplace = next((WORKPLACES[t] for t in tags if t in WORKPLACES), WorkplaceType.ONSITE)
    # The description is the longest block; it keeps its line breaks as plain text.
    texts = (block.text(deep=True, separator="", strip=False).strip() for block in blocks)
    description = max(texts, key=len, default="")
    return Detail(workplace, description)


def to_offer(card: Card, detail: Detail | None) -> OfferIn:
    city = card.city.title()
    text = detail.description if detail else ""
    paragraphs = "".join(f"<p>{escape(line)}</p>" for line in text.splitlines() if line.strip())
    return OfferIn(
        source=Madajob.name,
        source_job_id=card.slug,
        url=f"{LIST_URL}/{card.slug}",
        title=card.title,
        company=card.company or "Madajob",
        workplace_type=detail.workplace if detail else WorkplaceType.ONSITE,
        location_raw=", ".join(p for p in (city, "Madagascar") if p),
        regions=("Madagascar",),
        employment_type=card.contract or None,
        categories=(card.category,) if card.category else (),
        description_html=paragraphs,
        posted_at=card.posted_at,
    )
