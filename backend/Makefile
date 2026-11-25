COMPOSE := docker compose

.DEFAULT_GOAL := help

.PHONY: help env up down reset logs migrate seed grants bootstrap-test-db lint test eval-mock eval-live smoke

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | sort

env: ## Create .env from the committed example (does not overwrite)
	@test -f .env || cp .env.example .env

up: env ## Build and start db, redis, migrate, api, and worker
	$(COMPOSE) up -d --build

down: ## Stop containers while keeping database volumes
	$(COMPOSE) down --remove-orphans

reset: ## Stop containers and delete database volumes (destructive)
	$(COMPOSE) down -v --remove-orphans

logs: ## Follow API and worker logs
	$(COMPOSE) logs -f api worker

migrate: ## Apply Alembic migrations
	$(COMPOSE) run --rm migrate alembic upgrade head

grants: ## Refresh SELECT grants for the read-only tools role
	$(COMPOSE) run --rm migrate python -m app.db.grants

seed: ## Insert idempotent demo data
	$(COMPOSE) run --rm migrate python -m app.seed

bootstrap-test-db: ## Recreate the isolated test database with migrations, grants, and seed data
	$(COMPOSE) --profile test run --rm --build test python scripts/bootstrap_test_db.py

lint: ## Run Ruff
	$(COMPOSE) --profile test run --rm --build test python -m ruff check .

test: ## Run Ruff and the full pytest suite against real Postgres
	$(COMPOSE) --profile test run --rm --build test sh -c "python -m ruff check . && python -m pytest"

eval-mock: bootstrap-test-db ## Run offline assistant evals against a fresh test database
	$(COMPOSE) --profile test run --rm --build test python scripts/run_evals.py --mode mock

eval-live: bootstrap-test-db ## Run assistant evals through the configured live LLM provider
	$(COMPOSE) --profile test run --rm --build test python scripts/run_evals.py --mode live

smoke: ## Check docs, OpenAPI, auth, health, and read endpoints on localhost:8000
	python scripts/smoke.py
