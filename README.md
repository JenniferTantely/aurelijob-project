# Aurelijob

> IT and digital job offers in Madagascar, and remote ones worldwide, collected in one place and
> ranked against my profile with an open-source LLM and RAG.

[![CI](https://github.com/JenniferTantely/aurelijob-project/actions/workflows/ci.yml/badge.svg)](https://github.com/JenniferTantely/aurelijob-project/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Conventional Commits](https://img.shields.io/badge/commits-conventional-fe5196.svg)](https://www.conventionalcommits.org)

## Status

M1 done, M2 in progress: three sources, daily runs and hosting being set up. The roadmap is in [docs/PLAN.md](docs/PLAN.md), what actually works is in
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
