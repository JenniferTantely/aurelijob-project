"""Dashboard entry point: `make dev`, then http://localhost:8501."""

import streamlit as st

from aurelijob import db

st.set_page_config(page_title="Aurelijob", layout="wide")

st.title("Aurelijob")
st.caption("IT and digital job offers in Madagascar, and remote ones worldwide.")

if db.ping():
    st.success("Database reachable.")
else:
    st.error("Database unreachable. Start it with `make db-up`, then check `DATABASE_URL`.")
