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
    badge,
    escape_markdown,
    paragraphs,
    place,
    salary,
    shorten,
)
from aurelijob.db import get_engine
from aurelijob.db.models import Status
from aurelijob.offers import RemoteScope
from aurelijob.repository import OfferQuery, OfferView
from aurelijob.sources import all_sources

PAGE_SIZE = 25
EXCERPT_LENGTH = 280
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
            st.subheader(escape_markdown(offer.title), anchor=False)
            meta = [escape_markdown(offer.company), age(offer.posted_at, now)]
            if source:
                meta.append(f"via [{source.label}]({source.homepage})")
            st.caption(" · ".join(meta))
            st.markdown(" ".join(_badges(offer)))
            if offer.description_text:
                st.markdown(escape_markdown(shorten(offer.description_text, EXCERPT_LENGTH)))
        with side:
            st.link_button(
                "Apply",
                offer.apply_url or offer.url,
                icon=":material/open_in_new:",
                type="primary",
                width="stretch",
            )
            _quick_tracking(offer)
        with st.expander("Full description and notes"):
            _notes_form(offer)
            if offer.duplicates:
                st.caption(f"Also on: {', '.join(offer.duplicates)}")
            if offer.categories:
                st.caption("Categories: " + escape_markdown(", ".join(offer.categories)))
            st.markdown(paragraphs(offer.description_text[:5000]))


def _badges(offer: OfferView) -> list[str]:
    remote = offer.remote_scope != RemoteScope.NOT_REMOTE
    badges = [
        badge(
            place(offer.remote_scope, offer.location_raw),
            "green" if remote else "orange",
            ":material/public:" if remote else ":material/location_on:",
        )
    ]
    if offer.employment_type:
        badges.append(badge(offer.employment_type, "blue", ":material/work:"))
    if offer.seniority:
        badges.append(badge(offer.seniority, "violet"))
    pay = salary(offer.salary_min, offer.salary_max, offer.salary_currency, offer.salary_period)
    if pay:
        badges.append(badge(pay, "green", ":material/payments:"))
    if offer.status is not Status.NEW:
        badges.append(badge(STATUS_LABELS[offer.status], "primary", ":material/bookmark:"))
    if not offer.passed_filters and offer.reject_reason:
        reason = REJECT_LABELS.get(offer.reject_reason, offer.reject_reason)
        badges.append(badge(f"Rejected: {reason}", "gray"))
    return badges


def _quick_tracking(offer: OfferView) -> None:
    star, status = st.columns([1, 3], vertical_alignment="center")
    star.button(
        "",
        key=f"star-{offer.id}",
        icon=":material/star:" if offer.starred else ":material/star_border:",
        help="Unstar" if offer.starred else "Star",
        type="primary" if offer.starred else "secondary",
        on_click=_save,
        args=(offer,),
        kwargs={"starred": not offer.starred},
    )
    status.selectbox(
        "Status",
        list(Status),
        index=list(Status).index(offer.status),
        format_func=lambda s: STATUS_LABELS[s],
        key=f"status-{offer.id}",
        label_visibility="collapsed",
        on_change=_save_status,
        args=(offer,),
    )


def _save_status(offer: OfferView) -> None:
    _save(offer, status=st.session_state[f"status-{offer.id}"])


def _save(
    offer: OfferView,
    *,
    status: Status | None = None,
    starred: bool | None = None,
    notes: str | None = None,
) -> None:
    """Save one change of my tracking, keeping the other values of the offer."""
    with Session(get_engine()) as session:
        repository.save_state(
            session,
            offer.id,
            status=offer.status if status is None else status,
            starred=offer.starred if starred is None else starred,
            notes=offer.notes if notes is None else notes,
        )
        session.commit()
    st.toast("Saved", icon=":material/check:")


def _notes_form(offer: OfferView) -> None:
    with st.form(key=f"notes-{offer.id}", border=False):
        notes = st.text_area("Notes", value=offer.notes, height=80)
        if st.form_submit_button("Save notes", icon=":material/save:"):
            _save(offer, notes=notes)
            st.rerun()
