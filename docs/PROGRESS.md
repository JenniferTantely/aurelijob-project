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

## M1 — Collect remote offers

Status: complete on 2026-12-10

### What shipped

- Sources Himalayas and Jobicy (public APIs, terms checked and noted in each module), through a
  polite HTTP client: plain User-Agent, one request per second per host, retries that honor
  `Retry-After`
- Filters: digital job rules in `search.toml`; "open from Madagascar" from regions, time zones
  (UTC+3) and "<place> only" in titles
- Tables `offers`, `offer_states`, `source_runs` (migration `0002`); upsert that keeps my data
  and `first_seen_at`; duplicates linked across sources
- CLI `aurelijob collect` and `aurelijob refilter`
- Dashboard: Offers page (filters, cards, source credit, status, star, notes, rejected and
  duplicate views) and Sources page (last runs, "Collect now", "Run the filters again")

### Verified

- `make ci`: lint, format, mypy (43 files), deptry, vulture, 85 unit tests: green
- `make test-integration` on the Docker PostgreSQL: 9 tests green (upsert, dedupe, search
  filters, states, collection with a failing source, refilter)
- Real collection: Himalayas 1,088 offers fetched, Jobicy 292, in about 65 seconds; after
  tuning the keywords, 673 offers shown (digital, open from Madagascar, not expired, no
  duplicates), 302 of them AI trainer gigs
- Dashboard opened in Chrome: offer cards, details with paragraphs, source credit links,
  Sources table with the last runs

### Not verified

- Saving a status from the browser (covered by an `AppTest` test and an integration test, not
  clicked by hand)
- "Collect now" from the dashboard (the same function as the CLI, which was run)
- The GitHub CI with its PostgreSQL service: the repository is private, so the job is skipped

### Decisions

- ADR-0003: Offer model, filtering and dedupe ([link](adr/0003-offer-model-and-filtering.md))
- ADR-0004: No release automation, release-please removed ([link](adr/0004-no-release-automation.md))

### Known problems and risks

- Keyword rules still let some non-digital offers through (a source's "Design" category holds
  fashion stylists); M3 and M4 address it
- "Collect now" blocks the page for about a minute
- Offers that disappear from a source stay until they expire; a "not seen for 21 days" rule
  waits for scheduled runs (M2)
- Dates in the Sources table use the server's time zone

## M2 — Madagascar sources and scheduled collection

Status: in progress (code done; hosting to set up, see docs/deploy.md)

### What shipped

- Madajob source (HTML pages, `selectolax`): the listing, then the page of each offer that
  could be a digital job; the work mode tag sets on site, hybrid or remote
- Offers gone from a source that lists every open offer (Himalayas, Madajob) are retired after
  3 days without being seen, never more than half of them at once; they come back if listed
  again (migration `0003`)
- Hosted database URLs (`postgresql://`, as Neon gives them) work as is
- Daily collection workflow (`.github/workflows/collect.yml`): migrations, then collect
- Streamlit Cloud secrets read by the dashboard; deployment guide `docs/deploy.md`

### Verified

- `make ci`: 97 unit tests green; `make test-integration`: 13 tests green
- Real collection with the three sources in about 70 seconds: Madajob 74 offers, 6 kept;
  migration `0003` applied on the local database
- Hosted (2026-12-11): the Streamlit Cloud app runs on Python 3.14 against Neon, asks for the
  password, lists the offers and shows the three sources with a successful run
  (Himalayas 1090 fetched / 616 kept, Jobicy 266 / 82, Madajob 74 / 6)

### Not verified

- The daily schedule of the GitHub workflow: the Neon database was filled, but a run started
  by the cron has not been checked yet

### Decisions

- ADR-0005: Hosting ([link](adr/0005-hosting.md)); ADR-0002 gained the table of checked sites
- ADR-0006: Public repository and a password on the dashboard ([link](adr/0006-public-repository-and-app-password.md))

### Known problems and risks

- Madajob's category is the employer's sector; keywords still let in energy jobs ("Digital
  Power Engineer", "Solar Product Manager")
- Madajob has no API: a change of its page layout stops the source (reported as a warning and
  a `partial` run, nothing retired)
