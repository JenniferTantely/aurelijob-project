# Architecture

Overview of Aurelijob. The structuring decisions are in [`docs/adr/`](adr/).

## Principles

- **One Python package**: collection, storage, AI and dashboard live in `aurelijob`, the
  dashboard is a thin layer on top.
- **Validated at the boundaries**: settings, collected offers and LLM outputs are Pydantic models.
- **Fail early**: the environment is validated on first use of `get_settings()`.
- **One database for everything**: PostgreSQL holds the offers and, with pgvector, their
  embeddings; no separate vector store.

## Flow

Today (M0):

```
Browser ──► Streamlit (dashboard/app.py) ──► aurelijob.db ──► PostgreSQL + pgvector
```

Target (M1 to M5):

```
Job APIs / feeds / sites ──► sources/ ──► filters + dedupe ──► PostgreSQL
                                                                 │
                         Hugging Face embedding model ──► pgvector (offers, profile)
                                                                 │
Browser ──► Streamlit ──► search, match scores, questions ◄── LLM (Hugging Face) + retrieved offers
```

## Folders

| Path                         | Role                                                        |
| ---------------------------- | ----------------------------------------------------------- |
| `src/aurelijob/config.py`    | Settings from the environment and `.env`                    |
| `src/aurelijob/db/`          | Engine and `ping()`, SQLAlchemy models                      |
| `src/aurelijob/dashboard/`   | Streamlit pages                                             |
| `migrations/`                | Alembic environment and versions                            |
| `scripts/`                   | Tooling (commit message check)                              |
| `tests/`                     | pytest                                                      |

Planned: `src/aurelijob/sources/` (one module per site, M1), `src/aurelijob/ai/` (embeddings,
LLM, M3+).

## Environment

Every variable is a field of `Settings` in `src/aurelijob/config.py` and is documented in
`.env.example`. To add one: the field, `.env.example`, then the CI if it needs it.

## Database

PostgreSQL 17 with pgvector, through SQLAlchemy 2 and psycopg 3. Locally in Docker
(`compose.yaml`, port 5434, `make db-up`). To change the schema:

1. Edit `src/aurelijob/db/models.py`.
2. `make db-revision m="what changes"` and review the generated file.
3. `make db-migrate`.

## Quality and delivery

- Lefthook hooks: `pre-commit` (Ruff on the staged files), `commit-msg` (Conventional Commits,
  `scripts/check_commit_msg.py`), `pre-push` (`make ci`).
- GitHub Actions CI on pull requests, for public repositories only; `make ci` is the check
  otherwise.
- Dependabot proposes dependency updates once a month.
- release-please opens a release pull request (version + CHANGELOG) from the Conventional Commits.
