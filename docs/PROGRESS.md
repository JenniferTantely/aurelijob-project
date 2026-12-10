# Progress — Aurelijob

One section per milestone of [PLAN.md](PLAN.md), newest at the bottom. Only write what was
actually run or measured: when something was not checked, say so instead of claiming it.

## M0 — Foundations

Status: complete on 2026-12-10

### What shipped

- Python package `aurelijob` (uv, Python 3.14), settings validated by pydantic-settings
- PostgreSQL 17 + pgvector in Docker, SQLAlchemy engine, Alembic with a first migration that
  enables `vector`
- Streamlit dashboard showing whether the database is reachable
- Tooling: Ruff, mypy strict, deptry, vulture, pytest, Lefthook hooks (Ruff, Conventional
  Commits check, `make ci` before push), GitHub CI, Dependabot, release-please

### Verified

- `make ci`: lint, format, mypy (14 files), deptry, vulture, 19 tests: green
- `make db-up` then `make db-migrate`: migration `0001` applied, `pg_extension` lists
  `vector 1.0.0`, `db.ping()` returns `True`
- `streamlit run` on a test port: `/_stcore/health` answers `ok`, the page answers 200

### Not verified

- The GitHub CI, Dependabot and release-please: the repository is not on GitHub yet
- The dashboard was not opened in a browser; its content is covered by the `AppTest` tests

### Decisions

- ADR-0001: Stack choice ([link](adr/0001-stack-choice.md))
- ADR-0002: Sources policy ([link](adr/0002-sources-policy.md))

### Known problems and risks

- None yet
