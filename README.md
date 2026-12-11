# Aurelijob

> IT and digital job offers in Madagascar, and remote ones worldwide, collected in one place and
> ranked against my profile with an open-source LLM and RAG.

[![CI](https://github.com/JenniferTantely/aurelijob-project/actions/workflows/ci.yml/badge.svg)](https://github.com/JenniferTantely/aurelijob-project/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Conventional Commits](https://img.shields.io/badge/commits-conventional-fe5196.svg)](https://www.conventionalcommits.org)

![The offers page: cards with badges, an excerpt and quick tracking](docs/images/offers.png)

## A personal tool

Aurelijob is built for one person: me. The hosted dashboard is private, behind a password,
because it holds my own tracking and notes. The code is public, and anyone can run their own copy
with the commands in [Getting started](#getting-started).

## Status

M1 done. M2 almost done: three sources and the hosted dashboard run; the daily collection is being
confirmed. Next: M3, searching offers by meaning. The roadmap is in [docs/PLAN.md](docs/PLAN.md), what actually works is in
[docs/PROGRESS.md](docs/PROGRESS.md).

## What it does

- Collects IT and digital offers from public job APIs (Himalayas, Jobicy) and the Madajob job
  pages, every day
- Keeps only offers open from Madagascar: worldwide, EMEA or Africa, UTC+3 accepted
- Shows them in a dashboard with filters, and lets me track each one (status, star, notes)

Hosting: Neon, GitHub Actions and Streamlit Community Cloud ([docs/deploy.md](docs/deploy.md)).
Next, the AI part:

- Search offers by meaning, score them against my profile and explain the score (RAG, Hugging Face
  models)

| One offer, opened | The sources and their last run |
| --- | --- |
| ![An offer with its full description and my notes](docs/images/offer-details.png) | ![The sources page](docs/images/sources.png) |

## Highlights

- **A real pipeline**: three sources behind one `Source` interface, a polite HTTP client (rate
  limit, retries, `Retry-After`), filters with a recorded reason for every rejected offer,
  cross-source duplicates, and offers retired when they leave their source (with a guard
  against mass retirement).
- **Sources chosen with care**: each site's terms and `robots.txt` were checked; the ones that
  forbid automated access are left out ([ADR 0002](docs/adr/0002-sources-policy.md)).
- **Quality checks**: mypy strict, Ruff, deptry, vulture, unit tests plus repository tests on a
  real PostgreSQL, run by git hooks and GitHub Actions.
- **Decisions written down** as [ADRs](docs/adr/), and progress recorded with what was verified
  and what was not ([PROGRESS.md](docs/PROGRESS.md)).
- **Free hosting that runs**: GitHub Actions collects every morning into Neon PostgreSQL, the
  dashboard runs on Streamlit Community Cloud ([docs/deploy.md](docs/deploy.md)).

## Tech stack

Python 3.14 · uv · Streamlit · Pydantic · SQLAlchemy + Alembic · PostgreSQL + pgvector · pytest ·
Ruff · mypy · Lefthook.

## Getting started

Prerequisites: [uv](https://docs.astral.sh/uv/), Docker with Compose, GNU Make.

```bash
make install             # dependencies and git hooks
cp .env.example .env
make db-up               # PostgreSQL + pgvector in Docker, port 5434
make db-migrate
uv run aurelijob collect # fetch the offers (about a minute)
make dev                 # http://localhost:8501
```

What counts as a digital job is set in [search.toml](search.toml). Details: [docs/setup.md](docs/setup.md).

## Commands

| Command                       | What it does                               |
| ----------------------------- | ------------------------------------------ |
| `make dev`                    | Start the dashboard                        |
| `make lint` / `lint-fix`      | Ruff: check / fix lint and formatting      |
| `make typecheck`              | mypy strict                                |
| `make test`                   | pytest                                     |
| `make deps` / `unused`        | deptry / vulture                           |
| `make ci`                     | All the CI checks, locally                 |
| `make db-up` / `db-down`      | Start / stop the local database            |
| `make db-revision m="..."`    | Generate a migration from the models       |
| `make db-migrate`             | Apply the migrations                       |

## Documentation

[Plan](docs/PLAN.md) · [Progress](docs/PROGRESS.md) · [Architecture](docs/architecture.md) ·
[Setup](docs/setup.md) · [Decisions](docs/adr/) · [Contributing](CONTRIBUTING.md)

## License

[MIT](LICENSE)
