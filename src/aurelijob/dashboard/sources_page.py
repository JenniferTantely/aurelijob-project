"""Sources page: where the offers come from, how the last runs went, and a manual run."""

import streamlit as st
from sqlalchemy.orm import Session

from aurelijob import repository
from aurelijob.collect import collect, refilter
from aurelijob.config import get_settings
from aurelijob.db import get_engine
from aurelijob.http import PoliteClient
from aurelijob.search_profile import load_search_profile
from aurelijob.sources import all_sources


def render() -> None:
    st.title("Sources")
    st.caption("Public job APIs. Each one asks to be credited with a link, as below.")
    sources = all_sources()
    with Session(get_engine()) as session:
        runs = {run.source: run for run in repository.latest_runs(session)}

    rows = []
    for source in sources:
        run = runs.get(source.name)
        rows.append(
            {
                "Source": source.homepage,
                "Last run": run.finished_at.astimezone() if run and run.finished_at else None,
                "Status": run.status if run else "never run",
                "Fetched": run.fetched if run else 0,
                "Kept": run.kept if run else 0,
                "New": run.added if run else 0,
                "Gone": run.gone if run else 0,
                "Problem": (run.error or "; ".join(run.warnings[:3])) if run else "",
            }
        )
    st.dataframe(
        rows,
        hide_index=True,
        column_config={
            "Source": st.column_config.LinkColumn(display_text=r"https://(?:www\.)?([^/]+)"),
            "Last run": st.column_config.DatetimeColumn(format="YYYY-MM-DD HH:mm"),
        },
    )

    collect_col, refilter_col = st.columns(2)
    if collect_col.button("Collect now", icon=":material/sync:"):
        with st.spinner("Collecting, about a minute: the sources are asked politely…"):
            profile = load_search_profile(get_settings().search_profile_path)
            with Session(get_engine()) as session, PoliteClient() as client:
                reports = collect(session, all_sources(profile), profile, client)
        for report in reports:
            message = f"{report.source}: {report.status}, {report.kept} kept, {report.added} new"
            if report.status == "failed":
                st.error(f"{message}. {report.error}")
            else:
                st.success(message)
    if refilter_col.button(
        "Run the filters again",
        icon=":material/filter_alt:",
        help="After editing search.toml: judges the stored offers again, without fetching.",
    ):
        profile = load_search_profile(get_settings().search_profile_path)
        with Session(get_engine()) as session:
            changed = refilter(session, profile)
        st.success(f"{changed} offers changed.")
