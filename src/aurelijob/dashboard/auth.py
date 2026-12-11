"""Password gate for the hosted dashboard, which has no accounts of its own."""

import hmac

import streamlit as st

from aurelijob.config import get_settings

_SESSION_KEY = "authenticated"


def password_matches(given: str, expected: str) -> bool:
    """Compare in constant time, so the answer time says nothing about the password."""
    return hmac.compare_digest(given.encode(), expected.encode())


def require_password() -> bool:
    """Ask for `APP_PASSWORD` once per session. Without that setting (locally) the app is open."""
    secret = get_settings().app_password
    if secret is None or st.session_state.get(_SESSION_KEY):
        return True
    st.title("Aurelijob")
    with st.form("login"):
        given = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", icon=":material/lock_open:")
    if submitted:
        if password_matches(given, secret.get_secret_value()):
            st.session_state[_SESSION_KEY] = True
            st.rerun()
        st.error("Wrong password.")
    return False
