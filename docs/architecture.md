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

Today (M1):

```
Himalayas, Jobicy APIs,
Madajob pages ──────────► sources/ (PoliteClient) ──► filters (search.toml, location.py)
                                                          │
                              collect.py ──► repository.py ──► PostgreSQL
                                   ▲                              ▲
         `aurelijob collect` ──────┘   (daily: GitHub Actions; hosted: Neon + Streamlit Cloud, ADR 0005)                              │
Browser ──► Streamlit (Offers, Sources pages) ────────────────────┘
```

Target (M2 to M5):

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
| `src/aurelijob/offers.py`    | `OfferIn`, the offer every source returns                   |
| `src/aurelijob/sources/`     | One module per job site, `Source` protocol, `FetchResult`   |
| `src/aurelijob/http.py`      | `PoliteClient`: User-Agent, pacing, retries                 |
| `src/aurelijob/location.py`  | Open from Madagascar: regions, time zones, title            |
| `src/aurelijob/search_profile.py`, `filters.py` | Digital job rules (`search.toml`) and the verdict |
| `src/aurelijob/normalize.py` | Text folding, dedupe key, HTML to text                      |
| `src/aurelijob/repository.py`| Every query on the tables                                   |
| `src/aurelijob/collect.py`   | Fetch, judge, store, link duplicates; refilter              |
| `src/aurelijob/cli.py`       | `aurelijob collect`, `aurelijob refilter`                   |
| `src/aurelijob/db/`          | Engine and `ping()`, SQLAlchemy models                      |
| `src/aurelijob/dashboard/`   | Streamlit app, Offers and Sources pages, display helpers    |
| `search.toml`                | Which offers count as digital jobs                          |
| `migrations/`                | Alembic environment and versions                            |
| `scripts/`                   | Tooling (commit message check)                              |
| `tests/`                     | pytest                                                      |

Planned: `src/aurelijob/ai/` (embeddings, LLM, M3+).

## Tables

- `offers`: every collected offer, kept or rejected (`passed_filters`, `reject_reason`), unique
  per `(source, source_job_id)`; `duplicate_of_id` links the same job seen elsewhere.
- `offer_states`: my status, star and notes per offer; never written by a collection.
- `source_runs`: one row per source and run, with counts, warnings and error.
- `offers.gone_at`: set when an offer left a source that lists every open offer.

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
