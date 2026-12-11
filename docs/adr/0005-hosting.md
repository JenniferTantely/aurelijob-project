# 0005. Hosting: Neon, GitHub Actions and Streamlit Community Cloud

- **Status**: accepted
- **Date**: 2026-12-10
- **Milestone**: M2 (see [PLAN.md](../PLAN.md))

## Context

M2 makes collection run every day without my machine, and the dashboard reachable from
anywhere. Everything must be free, and the dashboard holds my own tracking and notes, so it
must stay private.

## Decision

- **Database: Neon** PostgreSQL (free tier, 0.5 GB, pgvector available). The plain
  `postgresql://` URL it gives is accepted and mapped to the psycopg driver.
- **Collection: a GitHub Actions cron** (`.github/workflows/collect.yml`), daily at 03:00 UTC.
  It applies pending migrations, then runs `aurelijob collect`. About two minutes a day, far
  below the free quota of a private repository.
- **Dashboard: Streamlit Community Cloud**, deployed from the private repository as a private
  app (invited viewers sign in with Google). Superseded by ADR 0006: public repository, app
  behind a password. Dependencies come from `uv.lock`; the secrets
  hold `DATABASE_URL`, exposed to the app as an environment variable.

Steps: [deploy.md](../deploy.md).

## Alternatives considered

- **Supabase**: also free with pgvector, but pauses after a week without activity.
- **Hugging Face Spaces**: private Spaces fit the AI side, but Streamlit runs there through a
  Dockerfile; possible later if the models must run next to the app.
- **Local database and a systemd timer**: no account, but runs only when the PC is on.

## Consequences

- Two accounts (Neon, Streamlit) and two copies of the secret (GitHub, Streamlit).
- The free Streamlit tier allows one private app and puts it to sleep after 12 hours.
- Neon's 0.5 GB limits how long rejected offers and raw payloads can be kept; watch the size
  and prune old rejected offers if needed.
