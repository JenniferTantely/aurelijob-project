# 0003. Offer model, filtering and dedupe

- **Status**: accepted
- **Date**: 2026-12-10
- **Milestone**: M1 (see [PLAN.md](../PLAN.md))

## Context

M1 stores offers from several public job APIs and shows only digital jobs open from
Madagascar. Before writing it we studied open-source job collectors on GitHub (JobSpy,
job_search_tool, ai-job-scraper, job-board-aggregator, hiresignal, job-scraper by OmriSR) and kept
the ideas that fit ADR 0001 and ADR 0002. No code was copied.

## Decision

- **One model, mapped per source.** Each source module maps its payload to `OfferIn`
  (Pydantic, `extra="forbid"`) and returns a `FetchResult` with warnings and a `complete` flag,
  so "blocked" or "stopped early" is told apart from "no offers" (JobSpy).
- **Keep everything, flag what is rejected.** Rejected offers are stored with
  `passed_filters = false` and a `reject_reason`, so the filters can be audited in the dashboard
  and run again with `aurelijob refilter` after `search.toml` changes (job_search_tool).
- **My data apart.** Status, star and notes live in `offer_states`; a new collection never
  touches them (ai-job-scraper). The upsert never erases a stored value with a missing one and
  keeps `first_seen_at`.
- **Open from Madagascar** is decided from the structured location and time zone fields, plus
  "<place> only" in the title, which some sources leave out of their location field
  (hiresignal's remote scope idea).
- **Digital job** is decided by rules in `search.toml`: title exclusions first, then a source
  category or a title keyword. Generic words ("engineer", "ai") are not keywords: on real data
  they let in mechanical engineers. AI-trainer gigs (annotation and evaluation work, open
  worldwide) are wanted and matched by their own keywords.
- **Duplicates are linked, not deleted**: offers with the same normalized company and title
  point to the oldest one through `duplicate_of_id` and are shown once, with "Also on".
- **Every run is recorded** in `source_runs` and shown on the Sources page.

## Alternatives considered

- **Fuzzy dedupe (RapidFuzz) or embeddings**: catches more variants; left for M3, when
  embeddings exist.
- **A full scoring formula now**: the ranking belongs to M4, with the LLM and my profile.
- **Expiring offers not seen for N days**: needs scheduled runs first (M2). For now, offers past
  their `expires_at` are hidden, as Himalayas requires.

## Consequences

- Keyword rules are blunt: some non-digital offers still pass (for example a "Fashion Styling
  Expert" filed under Design). M3 and M4 replace them with semantic matching.
- Storing rejected offers grows the table (about 1,400 rows per run today); fine at this size.
