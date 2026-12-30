# Review-to-Bug Mapper

Turns app store reviews into clustered, prioritised bug reports.

## Requirements

- Python 3.13 and [uv](https://docs.astral.sh/uv/)
- Docker Desktop (for PostgreSQL, Redis and Grafana)
- `make` (optional; on Windows run the commands from the Makefile directly)

## First run

```bash
cp .env.example .env          # then set DJANGO_SECRET_KEY to a long random string
uv sync                       # create .venv and install packages
docker compose up -d          # PostgreSQL, Redis, Grafana LGTM
uv run python manage.py migrate
uv run python manage.py tailwind build
uv run python manage.py createsuperuser
```

Then, in three terminals:

```bash
uv run python manage.py runserver          # http://localhost:8000
uv run celery -A config worker -l info     # background worker
uv run python manage.py tailwind watch     # rebuild CSS on template changes
```

Generate a secret key with:
`uv run python -c "import secrets; print(secrets.token_urlsafe(50))"`

## Check it works

- http://localhost:8000 - home page; press **Send ping** to run a background task
- http://localhost:8000/health/ready/ - `{"status": "ok", ...}` when PostgreSQL and Redis answer
- http://localhost:3000 - Grafana (admin / admin): Explore -> Tempo for traces,
  Loki for logs, Prometheus for metrics. Filter by `service.name = review-to-bug-mapper`.

## Quality checks

```bash
uv run pytest            # tests (needs the db container running)
uv run ruff check .      # lint
uv run ruff format .     # format
uv run mypy .            # types
```

If port 5432 is already used by a local PostgreSQL, stop it or change the port in
`compose.yaml` and `DATABASE_URL`.
