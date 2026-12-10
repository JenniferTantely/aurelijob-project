"""Offers page: the collected offers, filtered, with my own tracking on each."""

from datetime import UTC, datetime

import streamlit as st
from sqlalchemy.orm import Session

from aurelijob import repository
from aurelijob.dashboard.format import (
    EN_DASH,
    REJECT_LABELS,
    STATUS_LABELS,
    age,
    escape_markdown,
    paragraphs,
    salary,
)
from aurelijob.db import get_engine
from aurelijob.db.models import Status
from aurelijob.repository import OfferQuery, OfferView
from aurelijob.sources import all_sources

PAGE_SIZE = 25
AGE_CHOICES = {"Any time": None, "Last 24 hours": 1, "Last 7 days": 7, "Last 30 days": 30}


def render() -> None:
    st.title("Offers")
    query = _filters()
    now = datetime.now(UTC)
    with Session(get_engine()) as session:
        offers, total = repository.search_offers(session, query, now)
    first = query.offset + 1 if offers else 0
    st.caption(f"{total} offers · showing {first}{EN_DASH}{query.offset + len(offers)}")
    if not offers:
        st.info("No offer matches these filters. Collect offers from the Sources page.")
    for offer in offers:
        _card(offer, now)


def _filters() -> OfferQuery:
    sources = {s.name: s.label for s in all_sources()}
    with st.sidebar:
        text = st.text_input("Search", placeholder="python, data, ux…")
        picked = st.multiselect("Sources", list(sources), format_func=lambda n: sources[n])
        statuses = st.multiselect(
            "Status",
            list(Status),
            format_func=lambda s: STATUS_LABELS[s],
            help="Empty: all but hidden",
        )
        posted = st.selectbox("Posted", list(AGE_CHOICES), index=2)
        eligible_only = st.toggle("Only open from Madagascar", value=True)
        starred_only = st.toggle("Starred only")
        with st.expander("More"):
            include_rejected = st.toggle("Show offers rejected by the filters")
            include_duplicates = st.toggle("Show duplicates")
            include_expired = st.toggle("Show expired or closed offers")
        page = st.number_input("Page", min_value=1, value=1, step=1)
    return OfferQuery(
        text=text,
        sources=tuple(picked),
        statuses=tuple(statuses),
        eligible_only=eligible_only,
        posted_within_days=AGE_CHOICES[posted],
        starred_only=starred_only,
        include_rejected=include_rejected,
        include_duplicates=include_duplicates,
        include_expired=include_expired,
        limit=PAGE_SIZE,
        offset=(int(page) - 1) * PAGE_SIZE,
    )


def _card(offer: OfferView, now: datetime) -> None:
    sources = {s.name: s for s in all_sources()}
    source = sources.get(offer.source)
    with st.container(border=True):
        main, side = st.columns([4, 1])
        with main:
            star = ":material/star: " if offer.starred else ""
            st.markdown(f"{star}**{escape_markdown(offer.title)}**")
            details = [offer.company, offer.location_raw or "", age(offer.posted_at, now)]
            pay = salary(
                offer.salary_min, offer.salary_max, offer.salary_currency, offer.salary_period
            )
            if pay:
                details.append(pay)
            st.caption(" · ".join(escape_markdown(d) for d in details if d))
            if offer.status is not Status.NEW:
                st.badge(STATUS_LABELS[offer.status], color="blue")
            if not offer.passed_filters and offer.reject_reason:
                reason = REJECT_LABELS.get(offer.reject_reason, offer.reject_reason)
                st.badge(f"Rejected: {reason}", color="gray")
            if offer.duplicates:
                st.caption(f"Also on: {', '.join(offer.duplicates)}")
        with side:
            st.link_button(
                "Apply",
                offer.apply_url or offer.url,
                icon=":material/open_in_new:",
                width="stretch",
            )
            if source:
                st.markdown(f"via [{source.label}]({source.homepage})")
        with st.expander("Details and tracking"):
            _tracking_form(offer)
            if offer.categories:
                st.caption("Categories: " + escape_markdown(", ".join(offer.categories)))
            st.markdown(paragraphs(offer.description_text[:5000]))


def _tracking_form(offer: OfferView) -> None:
    with st.form(key=f"state-{offer.id}", border=False):
        left, right = st.columns([2, 1])
        status = left.selectbox(
            "Status",
            list(Status),
            index=list(Status).index(offer.status),
            format_func=lambda s: STATUS_LABELS[s],
        )
        starred = right.checkbox("Starred", value=offer.starred)
        notes = st.text_area("Notes", value=offer.notes, height=80)
        if st.form_submit_button("Save", icon=":material/save:") and status is not None:
            with Session(get_engine()) as session:
                repository.save_state(
                    session, offer.id, status=status, starred=starred, notes=notes
                )
                session.commit()
            st.toast("Saved", icon=":material/check:")
            st.rerun()
