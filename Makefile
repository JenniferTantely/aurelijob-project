# Project commands. Every tool runs through uv, from the project's virtual environment.
.PHONY: install dev lint lint-fix typecheck test test-integration deps unused ci db-up db-down db-migrate db-revision

install: ## Install the dependencies and the git hooks
	uv sync
	uv run lefthook install

dev: ## Start the dashboard on http://localhost:8501
	uv run streamlit run src/aurelijob/dashboard/app.py

lint: ## Check lint and formatting
	uv run ruff check .
	uv run ruff format --check .

lint-fix: ## Fix lint and formatting
	uv run ruff format .
	uv run ruff check --fix .

typecheck: ## Static types (mypy strict)
	uv run mypy

test: ## Unit tests (the integration tests are skipped without TEST_DATABASE_URL)
	uv run pytest

test-integration: ## Repository tests on the local database (run `make db-up` first)
	TEST_DATABASE_URL=postgresql+psycopg://aurelijob:aurelijob@localhost:5434/aurelijob \
		uv run pytest tests/integration

deps: ## Missing, unused or misplaced dependencies
	uv run deptry src migrations

unused: ## Unused code
	uv run vulture

ci: lint typecheck deps unused test ## All the CI checks, locally

db-up: ## Start the local database
	docker compose up -d --wait

db-down: ## Stop the local database (keeps the data)
	docker compose down

db-migrate: ## Apply the migrations
	uv run alembic upgrade head

db-revision: ## Create a migration from the models: make db-revision m="add offers"
	uv run alembic revision --autogenerate -m "$(m)"
