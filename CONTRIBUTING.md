# Contributing

## Setup

```bash
make install          # dependencies and Lefthook hooks
cp .env.example .env
make db-up
make db-migrate
make dev
```

## Branches

One branch per change, created from an up-to-date `main`, with a prefix:

- `feat/<topic>`: new feature (`feat/m<N>-<name>` for a milestone)
- `fix/<topic>`: bug fix
- `docs/<topic>`: documentation
- `chore/<topic>`: maintenance, dependencies, tooling

## Commits: Conventional Commits

Format: `type(optional scope): description in the imperative`

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`.
A `!` after the type (or `BREAKING CHANGE:` in the body) marks a breaking change.

```
feat(sources): add the remotive source
fix: skip offers without a url
```

The `commit-msg` hook (`scripts/check_commit_msg.py`) refuses messages that do not follow the
format. release-please uses these messages to compute the version and write the CHANGELOG.

## Before pushing

```bash
git pull --rebase origin main
```

Automatic hooks: `pre-commit` (Ruff on the staged files), `commit-msg` (Conventional Commits),
`pre-push` (`make ci`). Do not bypass them with `--no-verify`.

## Pull request

1. `make ci` must pass. The GitHub CI runs the same checks, but only when the repository is
   public: in a private repository, this local run is the only check.
2. The title follows Conventional Commits (squash merge: the title becomes the commit).
3. Fill in the pull request template.
