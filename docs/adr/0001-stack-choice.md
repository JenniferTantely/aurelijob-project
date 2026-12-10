# 0001. Stack choice

- **Status**: accepted; the Releases row is superseded by [0004](0004-no-release-automation.md)
- **Date**: 2026-12-10
- **Milestone**: M0 (see [PLAN.md](../PLAN.md))

## Context

Aurelijob is a personal project to collect job offers and to learn LLMs and RAG with open-source
models from Hugging Face. That ecosystem is in Python. The structure follows jen-starter-next
(agent instructions, milestones, ADRs, hooks, release-please), the stack does not.

## Decision

| Area               | Choice                              | Main reason                                             |
| ------------------ | ----------------------------------- | ------------------------------------------------------- |
| Language / manager | **Python 3.14 + uv**                | The Hugging Face and RAG ecosystem; uv is fast, one lockfile |
| Dashboard          | **Streamlit**                       | A data dashboard in pure Python, quick to build, free hosting options |
| Database           | **PostgreSQL 17 + pgvector**        | Offers and embeddings in one place; available on Neon   |
| ORM / migrations   | **SQLAlchemy 2 + Alembic**          | The standard, typed; Alembic generates migrations from the models |
| Settings / models  | **Pydantic 2 + pydantic-settings**  | Validation at every boundary, also for LLM outputs     |
| Lint / format      | **Ruff**                            | One fast tool for lint, format and imports             |
| Types              | **mypy strict**                     | Mature, with a Pydantic plugin                         |
| Unused code / deps | **vulture + deptry**                | The Python counterparts of Knip                        |
| Tests              | **pytest**, Streamlit `AppTest`     | The standard; `AppTest` runs pages without a browser   |
| Git hooks          | **Lefthook** (from PyPI)            | Same as the starter, installed by uv, no Node needed   |
| Commit check       | **A small script** (`scripts/`)     | commitlint would bring Node in for one rule            |
| Tasks              | **Makefile**                        | No extra dependency, same command names as the starter |
| Releases           | **release-please** (python)         | Same flow as the starter                               |

## Alternatives considered

- **Next.js front end + FastAPI back end**: a richer UI, but two stacks to maintain while the
  goal is to learn the Python side.
- **NiceGUI / Reflex / Gradio**: Gradio fits model demos more than a data dashboard; NiceGUI and
  Reflex are less widespread.
- **A separate vector store (Chroma, Qdrant)**: one more service; pgvector is enough at this size.
- **pyright / ty instead of mypy**: fine too; mypy chosen for its Pydantic plugin.

## Consequences

- Streamlit reruns the page script on each interaction: logic must stay in the package.
- Docker with Compose is needed for the local database.
- Heavy model dependencies (torch) arrive with M3; keep them in a dependency group if they slow
  the CI down.
