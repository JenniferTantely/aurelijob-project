"""Dashboard entry point: `make dev`, then http://localhost:8501."""

import streamlit as st

from aurelijob import db
from aurelijob.dashboard import offers_page, sources_page

st.set_page_config(page_title="Aurelijob", page_icon=":material/work:", layout="wide")

if not db.ping():
    st.title("Aurelijob")
    st.error("Database unreachable. Start it with `make db-up`, then check `DATABASE_URL`.")
    st.stop()

page = st.navigation(
    [
        st.Page(offers_page.render, title="Offers", icon=":material/work:", url_path="offers"),
        st.Page(sources_page.render, title="Sources", icon=":material/sync:", url_path="sources"),
    ]
)
page.run()
