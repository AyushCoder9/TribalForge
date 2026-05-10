.PHONY: help install up down logs api worker fmt lint type test eval ingest synth golden migrate revision clean

help:
	@echo "TribalForge — make targets"
	@echo ""
	@echo "  install    install all deps via uv"
	@echo "  up         start docker compose (pg, redis, jaeger)"
	@echo "  down       stop docker compose"
	@echo "  logs       tail compose logs"
	@echo "  api        run FastAPI locally (uvicorn reload)"
	@echo "  worker     run worker locally"
	@echo "  fmt        ruff format + fix"
	@echo "  lint       ruff check"
	@echo "  type       mypy"
	@echo "  test       pytest"
	@echo "  eval       run eval golden suite + gates"
	@echo "  ingest     run full ingest pipeline"
	@echo "  synth      generate synthetic incidents"
	@echo "  golden     seed initial golden eval set"
	@echo "  migrate    apply alembic migrations"
	@echo "  revision   create new alembic revision (m='msg')"

install:
	uv sync --all-packages --all-extras

up:
	docker compose -f infra/docker-compose.yml up -d
	@echo "Postgres: localhost:5432 | Redis: localhost:6379 | Jaeger UI: localhost:16686"

down:
	docker compose -f infra/docker-compose.yml down

logs:
	docker compose -f infra/docker-compose.yml logs -f --tail=100

api:
	uv run uvicorn apps.api.main:app --host 0.0.0.0 --port 8000 --reload

worker:
	uv run python -m apps.worker.runner

fmt:
	uv run ruff format .
	uv run ruff check --fix .

lint:
	uv run ruff check .
	uv run ruff format --check .

type:
	uv run mypy apps packages

test:
	uv run pytest -v

eval:
	uv run python -m evalkit.cli run --suite golden --gates

fetch-manuals:
	bash scripts/fetch_manuals_curl.sh

fetch-forums:
	python3 scripts/fetch_forums_stdlib.py

fetch-failure-db:
	uv run python -m scripts.fetch_failure_db

fetch-all: fetch-manuals fetch-forums

ingest:
	uv run python -m scripts.ingest --emit-sample

ingest-forums:
	uv run python -m scripts.ingest_forum_incidents

synth:
	uv run python -m scripts.synth_incidents --n 400

golden:
	uv run python -m scripts.seed_golden

migrate:
	uv run alembic -c apps/api/alembic.ini upgrade head

revision:
	@if [ -z "$(m)" ]; then echo "usage: make revision m='message'"; exit 1; fi
	uv run alembic -c apps/api/alembic.ini revision --autogenerate -m "$(m)"

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type d -name .pytest_cache -exec rm -rf {} +
	find . -type d -name .mypy_cache -exec rm -rf {} +
	find . -type d -name .ruff_cache -exec rm -rf {} +
