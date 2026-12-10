# 0002. Sources policy

- **Status**: accepted
- **Date**: 2026-12-10
- **Milestone**: M1 (see [PLAN.md](../PLAN.md))

## Context

Aurelijob collects job offers from third-party sites. Some offer an API or a feed, some only
HTML pages, and some forbid automated access in their terms. Collecting carelessly can break
those terms, overload small sites and get the client blocked.

## Decision

We add a source only in this order of preference: official API, then RSS or Atom feed, then
HTML pages. Before adding one we read its terms of use and `robots.txt` and write the result in
the module docstring; a site that forbids automated access is not added. The client sends a
plain `Aurelijob/<version>` User-Agent with no personal data, makes at most one request per
second per site, uses timeouts, and keeps only the fields it needs with a link to the original.

## Alternatives considered

- **Scraping every big job board**: more offers, but against their terms (LinkedIn, Indeed)
  and fragile.
- **A paid aggregator API**: clean, but not free.

## Sources checked

| Site | Verdict (2026-12-10) |
| --- | --- |
| Himalayas, Jobicy | APIs, automated use allowed with credit: used |
| We Work Remotely | RSS, allowed with backlinks: candidate |
| Remotive | `robots.txt` disallows `/api/*`: not used |
| Madajob (madajob.mg) | No `robots.txt`, terms silent: used |
| Asako (asako.mg) | Terms forbid access by robot or script: not used |
| MadagascarEmploi | Terms forbid extracting the database, despite an RSS feed: not used |
| PortalJob Madagascar | Terms forbid reuse, API blocked: not used |

## Consequences

- Fewer sources, but stable ones.
- Each new source costs a short check of its terms, recorded in the code.
