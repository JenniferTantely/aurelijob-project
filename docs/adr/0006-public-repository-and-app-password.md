# 0006. Public repository and a password on the dashboard

- **Status**: accepted
- **Date**: 2026-12-11
- **Milestone**: M2 (see [PLAN.md](../PLAN.md))

## Context

The free Streamlit Community Cloud tier allows one private app, and that slot is not available
for Aurelijob. The code moves to a public repository (`JenniferTantely/aurelijob-project`) and
the app can be opened by anyone with its link. The dashboard has no accounts, and it shows and
changes my tracking and notes, and starts collections.

## Decision

- The repository is public. Secrets stay in the GitHub and Streamlit secret settings.
- The dashboard asks for `APP_PASSWORD` once per browser session, before it touches the
  database (`dashboard/auth.py`, constant-time comparison). Without the setting, as in local
  development, there is no gate.

## Alternatives considered

- **Keeping the app public without a password**: anyone could edit the tracking and start
  collections on the Neon database.
- **Read-only public app**: would hide the tracking form, which is the point of the dashboard.

## Consequences

- One more secret to set on Streamlit Cloud.
- A shared password, not accounts: fine for a single user. Use a long one.
- The GitHub CI now runs on every pull request, since the repository is public.
