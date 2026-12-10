# Plan — Aurelijob

The brief: an agent or a person can build one milestone from it without asking what "done"
means. Update it when the scope changes, and record the reason in an ADR (`docs/adr/`).

## Goal

Which job offers are worth my time this week? Aurelijob collects IT and digital job offers in
Madagascar, and remote ones open to someone living in Madagascar, keeps them in one place and,
step by step, ranks them against my profile with an open-source LLM and RAG.

One user: me. I get a dashboard with fresh offers, filtered and ranked, each linking to the
original posting.

## Out of scope

- Applying to offers automatically, or sending anything on my behalf.
- On-site offers outside Madagascar.
- Sites that forbid automated access in their terms or `robots.txt` (LinkedIn, Indeed…).
- Accounts and multiple users.
- Paid LLM APIs: the models come from Hugging Face (see open questions).

## Constraints

- Free: free tiers for hosting, the database and model inference.
- Python only, managed with uv.
- Polite collection: official APIs and feeds first, one request per second at most per site
  (ADR 0002).
- Offers are public data; my profile and CV are personal and never leave my machine or my own
  database.

## Milestones

One milestone = one branch (`feat/m<N>-<name>`), one pull request, one release. Each one ends
with something that runs and is verified, and its results go in [PROGRESS.md](PROGRESS.md).

### M0 — Foundations

No feature work. The project can be cloned, installed, checked and run.

- [x] `make install && make db-up && make db-migrate && make dev` works on a fresh clone, with
      `.env.example` up to date
- [x] `make ci` is green
- [x] The dashboard shows whether the database is reachable
- [x] `docs/architecture.md` describes the real structure

### M1 — Collect remote offers

I can collect offers from public remote job APIs and browse them in the dashboard.

- [ ] An `Offer` model (title, company, location, remote, url, published date, source,
      description, tags) and its table, with a migration
- [ ] At least two remote job sources through their public API or feed, each with recorded
      test fixtures
- [ ] Only IT and digital offers are kept (keyword rules, tested on examples)
- [ ] Only offers in Madagascar or remote and open worldwide (or Africa) are kept
- [ ] The same offer collected twice is stored once (dedupe on the url, then on title and company)
- [ ] `uv run aurelijob collect` runs every source and prints how many offers were added
- [ ] The dashboard lists the offers, newest first, with filters (source, keyword, remote) and a
      link to each posting

### M2 — Madagascar sources and scheduled collection

- [ ] At least one Madagascar job site, after checking its terms and `robots.txt`
- [ ] The collection runs every day without me (scheduler to choose, ADR)
- [ ] The database and the dashboard are hosted for free (choice in an ADR)

### M3 — Semantic search (the R of RAG)

- [ ] Each offer gets an embedding from a multilingual Hugging Face model, stored with pgvector
- [ ] I can search offers by meaning ("backend role with data work") in the dashboard
- [ ] An ADR records the model choice, with a small evaluation on real offers

### M4 — My profile and matching

- [ ] I describe what I want in plain text; an LLM turns it into search criteria
- [ ] My profile (description and CV) is embedded; each offer gets a match score
- [ ] An LLM explains each score in two or three lines (what matches, what is missing)

### M5 — Ask questions about the offers (full RAG)

- [ ] I ask a question in the dashboard; the answer cites the offers it is based on

Later, not planned yet: send the best offers to jen-cv-automation to tailor the CV.

## Open questions

Move each answer to an ADR.

- Which remote job APIs for M1? Candidates to check: Remotive, Jobicy, Arbeitnow, Himalayas,
  We Work Remotely (RSS).
- Which Madagascar sites allow automated access?
- Hosting for the dashboard: Hugging Face Spaces or Streamlit Community Cloud? And the database:
  Neon (with pgvector)?
- Models: which embedding model (multilingual, French and English), and is the LLM run locally
  with `transformers` or through Hugging Face Inference Providers (free quota)?
