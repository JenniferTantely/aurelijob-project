# 0004. No release automation

- **Status**: accepted
- **Date**: 2026-12-10
- **Milestone**: M1 (see [PLAN.md](../PLAN.md))

## Context

ADR 0001 took release-please from the starter: after each push to `main` it opens a release
pull request that bumps the version and writes the CHANGELOG. Aurelijob is a private personal
project with no users and no package to publish, so that pull request is one more thing to
handle after every merge, and the workflow spends Actions minutes even in a private repository.

## Decision

We remove release-please (workflow, config and manifest). The version in `pyproject.toml` stays
at 0.1.0 and changes by hand if it ever matters. The history of changes is the git log, readable
thanks to Conventional Commits, plus `docs/PROGRESS.md` for each milestone.

## Alternatives considered

- **Keep release-please**: clean versions and CHANGELOG, useful for a public project or a
  portfolio; not worth the extra pull requests here.
- **Tag milestones by hand** (`git tag v0.2.0`): possible at any time without a tool.

## Consequences

- No CHANGELOG file and no GitHub releases.
- If the project goes public, adding release-please back is a matter of restoring three files.
