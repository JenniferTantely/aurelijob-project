# Local setup

Complete guide to run Aurelijob on your machine.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) (it installs Python 3.14 if needed, see `.python-version`)
- Docker with Compose, for the database
- GNU Make

## 1. Dependencies

```bash
make install       # uv sync, then the git hooks (Lefthook)
```

## 2. Environment variables

```bash
cp .env.example .env
```

The values of `.env.example` work as they are with the Docker database. They are validated on
first use (`src/aurelijob/config.py`): a missing or invalid variable is named in the error.

## 3. Database

```bash
make db-up         # PostgreSQL 17 + pgvector in Docker on port 5434, data kept in a volume
make db-migrate    # applies the migrations
```

`make db-down` stops it and keeps the data. `docker compose down -v` also deletes the data.
To use another port, set `POSTGRES_PORT` and the same port in `DATABASE_URL`.

## 4. Run

```bash
make dev           # http://localhost:8501
```

## Common problems

- **"Database unreachable" in the dashboard**: `docker compose ps`, then compare `.env` with
  `.env.example`.
- **`ValidationError ... database_url`**: `.env` is missing, or `DATABASE_URL` is not a
  PostgreSQL URL.
- **Port 8501 in use**: `uv run streamlit run src/aurelijob/dashboard/app.py --server.port 8502`.
