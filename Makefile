# Shortcuts for everyday commands. Run `make help` to list them.
# On Windows without make, copy the command under each target into your terminal.

.PHONY: help install up down migrate run worker css css-watch test lint format check

help:  ## List the available commands
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

install:  ## Install Python packages
	uv sync

up:  ## Start PostgreSQL, Redis and Grafana LGTM in Docker
	docker compose up -d

down:  ## Stop the Docker services (data is kept)
	docker compose down

migrate:  ## Apply database migrations
	uv run python manage.py migrate

run:  ## Start the Django development server on :8000
	uv run python manage.py runserver

worker:  ## Start a Celery worker
	uv run celery -A config worker --loglevel=info

css:  ## Build Tailwind CSS once
	uv run python manage.py tailwind build

css-watch:  ## Rebuild Tailwind CSS whenever a template changes
	uv run python manage.py tailwind watch

test:  ## Run the test suite
	uv run pytest

lint:  ## Lint, check formatting and type-check
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy .

format:  ## Fix lint issues and format the code
	uv run ruff check --fix .
	uv run ruff format .

check: lint test  ## Everything CI would run
