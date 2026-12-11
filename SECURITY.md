# Security policy

## Reporting a vulnerability

Please do **not** open a public issue. Use **Security > Report a vulnerability** on the
`JenniferTantely/aurelijob-project` repository, and include a description, the steps to reproduce and the
expected impact.

## Project rules

- No secret in the repository: `.env*` files are ignored, and `.env.example` only holds local
  development values.
- Environment variables are validated on first use (`src/aurelijob/config.py`).
- Personal data (profile, CV) is never committed and never sent to a third-party service.
- Dependencies are watched by Dependabot.
