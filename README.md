# Freelance Aggregator

A freelance opportunity aggregation platform with personalized Telegram notifications.

## Overview

Freelance Aggregator is designed to collect freelance opportunities from authorized websites and Telegram channels, process and classify them, and deliver relevant opportunities based on individual user preferences.

The initial target market is Russia.

## Project Status

The project foundation and core infrastructure have been implemented.

### Completed

- Project initialization and dependency management.
- Code quality tools and strict static type checking.
- Automated testing and continuous integration.
- Environment-based application configuration.
- Local PostgreSQL and Redis infrastructure.
- Synchronous and asynchronous database connections.
- Database session factories and migration infrastructure.
- Celery workers, task routing, and periodic scheduling infrastructure.
- FastAPI application and resource lifecycle management.
- Centralized logging configuration.
- Application liveness and readiness endpoints.

### Next Milestone

Sources & Ingestion — source management, collection adapters, ingestion scheduling, and source execution tracking.

## Planned Features

- Opportunity collection from authorized sources.
- Data normalization and validation.
- Rule-based opportunity classification.
- Duplicate detection.
- Personalized subscriptions.
- Category, budget, cooperation type, and keyword filtering.
- Real-time Telegram notifications.
- Opportunity moderation and reporting.
- Administrative interface.
- Product analytics.

## Technology Stack

### Application

- Python 3.12
- FastAPI
- Uvicorn
- Pydantic
- Pydantic Settings
- SQLAlchemy
- Psycopg
- Alembic
- PostgreSQL
- Redis
- Celery
- Kombu
- Docker and Docker Compose

### Development Tools

- uv
- Ruff
- Mypy
- Pytest
- pytest-cov
- GitHub Actions

### Planned Technologies

- Aiogram
- Telethon
- HTTPX
- Selectolax
- SQLAdmin
- Nginx

## Architecture

The application follows a modular monolith architecture with independent runtime processes.

- FastAPI provides HTTP endpoints and will host the administrative interface.
- PostgreSQL serves as the primary persistent data store.
- Redis serves as the Celery message broker.
- Celery workers execute background tasks.
- Celery Beat schedules periodic tasks.
- The Telegram bot will provide the primary user interface.

Asynchronous database sessions are intended for asynchronous application components. Synchronous sessions are used by Celery workers and Alembic.

Celery uses three dedicated task queues:

| Queue | Responsibility |
|---|---|
| `ingestion` | Source collection tasks |
| `processing` | Opportunity processing tasks |
| `delivery` | Notification delivery tasks |

Business task implementations will be introduced in subsequent development epics.

## Getting Started

### Prerequisites

- Python 3.12
- uv
- Git
- Docker
- Docker Compose

### Installation

```bash
git clone https://github.com/SAMSONOVprodby/freelance-aggregator.git
cd freelance-aggregator
uv sync --locked
```

Verify the installation:

```bash
uv run --locked python -c "import freelance_aggregator; print('OK')"
```

### Environment Configuration

Create a local environment file:

```bash
cp .env.example .env
```

Configure the application using the variables provided in `.env.example`.

The configuration includes:

- Application environment and debug mode.
- Logging level.
- PostgreSQL connection settings.
- Database connection pool settings.
- Redis connection settings.
- Celery worker configuration.
- Task execution time limits.
- Health check timeout.

Never commit local environment files or production credentials.

### Local Infrastructure

Start PostgreSQL and Redis:

```bash
docker compose up -d --wait
```

Check service status:

```bash
docker compose ps
```

Stop the infrastructure:

```bash
docker compose down
```

PostgreSQL and Redis data are stored in Docker named volumes.

### Database Migrations

Apply available migrations:

```bash
uv run --locked alembic upgrade head
```

Check the current migration revision:

```bash
uv run --locked alembic current
```

Check for pending model changes:

```bash
uv run --locked alembic check
```

## Running the Application

Run each application component in a separate terminal.

### FastAPI

```bash
uv run --locked uvicorn \
    freelance_aggregator.api.app:app \
    --host 127.0.0.1 \
    --port 8000
```

Development endpoints:

| Endpoint | Description |
|---|---|
| `/docs` | Swagger UI |
| `/redoc` | ReDoc documentation |
| `/openapi.json` | OpenAPI schema |
| `/health/live` | Application liveness |
| `/health/ready` | Application readiness |

Interactive API documentation is disabled in production.

### Celery Worker

```bash
uv run --locked celery \
    -A freelance_aggregator.tasks.app:celery_app \
    worker \
    --loglevel=INFO \
    --pool=prefork \
    -Q ingestion,processing,delivery
```

Check worker availability:

```bash
uv run --locked celery \
    -A freelance_aggregator.tasks.app:celery_app \
    inspect ping
```

Inspect active queues:

```bash
uv run --locked celery \
    -A freelance_aggregator.tasks.app:celery_app \
    inspect active_queues
```

### Celery Beat

```bash
uv run --locked celery \
    -A freelance_aggregator.tasks.app:celery_app \
    beat \
    --loglevel=INFO
```

Only one Beat instance should run for a given schedule.

Periodic business tasks will be registered during subsequent development stages.

## Health Checks

### Liveness

```bash
curl -i http://127.0.0.1:8000/health/live
```

Returns HTTP 200 when the application can process HTTP requests.

The liveness endpoint does not depend on PostgreSQL or Redis.

### Readiness

```bash
curl -i http://127.0.0.1:8000/health/ready
```

Checks PostgreSQL and Redis concurrently.

Returns HTTP 200 when both dependencies are available:

```json
{
  "status": "ok",
  "checks": {
    "postgres": "ok",
    "redis": "ok"
  }
}
```

Returns HTTP 503 when at least one required dependency is unavailable.

## Logging

Application components use the standard Python logging library with a shared configuration.

Logging verbosity is controlled through the `LOG_LEVEL` environment variable.

Application logs are written to standard output using the following format:

```text
timestamp | level | logger name | message
```

Docker infrastructure logs can be inspected using:

```bash
docker compose logs -f
```

Persistent application log storage and production log rotation will be configured during deployment.

## Development Commands

### Linting

```bash
uv run --locked ruff check .
```

### Formatting

```bash
uv run --locked ruff format .
```

### Formatting Check

```bash
uv run --locked ruff format --check .
```

### Static Type Checking

```bash
uv run --locked mypy
```

### Unit Testing

```bash
uv run --locked pytest -m "not integration"
```

### Integration Testing

Start the local infrastructure before running integration tests:

```bash
docker compose up -d --wait

RUN_INTEGRATION_TESTS=1 uv run --locked pytest -m integration
```

### Test Coverage

Run the complete test suite with coverage:

```bash
RUN_INTEGRATION_TESTS=1 uv run --locked pytest \
    --cov=freelance_aggregator \
    --cov-report=term-missing
```

The minimum overall coverage threshold is 80%.

### Lockfile Validation

```bash
uv lock --check
```

## Project Structure

```text
freelance-aggregator/
├── .github/
│   └── workflows/
│       └── ci.yml
├── migrations/
│   ├── versions/
│   ├── env.py
│   └── script.py.mako
├── src/
│   └── freelance_aggregator/
│       ├── api/
│       │   ├── app.py
│       │   └── health.py
│       ├── core/
│       │   ├── config.py
│       │   └── logging.py
│       ├── db/
│       │   ├── base.py
│       │   ├── engine.py
│       │   └── session.py
│       ├── models/
│       │   └── health.py
│       └── tasks/
│           ├── app.py
│           └── lifecycle.py
├── tests/
│   ├── integration/
│   │   └── test_database.py
│   ├── conftest.py
│   ├── test_celery.py
│   ├── test_config.py
│   ├── test_database.py
│   ├── test_health.py
│   ├── test_logging.py
│   └── test_smoke.py
├── .env.example
├── .gitignore
├── .python-version
├── alembic.ini
├── compose.yml
├── README.md
├── pyproject.toml
└── uv.lock
```

## Development Workflow

Development is organized into epics and implementation tasks.

- One development branch per epic.
- One GitHub Issue per epic.
- One commit per completed implementation task.
- One Pull Request per epic.
- All CI checks must pass before merging.
- Merge commits preserve implementation history.

Branch naming examples:

```text
dev-001-project-foundation
dev-002-core-infrastructure
dev-003-sources-ingestion
```

Commit messages follow the Conventional Commits format.

## Development Roadmap

| Epic | Name | Status |
|---|---|---|
| EPIC-001 | Project Foundation | Completed |
| EPIC-002 | Core Infrastructure | Completed |
| EPIC-003 | Sources & Ingestion | Planned |
| EPIC-004 | Opportunity Processing | Planned |
| EPIC-005 | Users & Matching | Planned |
| EPIC-006 | Notification Engine | Planned |
| EPIC-007 | Telegram Bot | Planned |
| EPIC-008 | Admin & Analytics | Planned |
| EPIC-009 | Integration & Security | Planned |
| EPIC-010 | Production & Beta | Planned |

## Development Principles

- Follow KISS, DRY, and YAGNI principles.
- Use a modular monolith architecture.
- Prefer explicit behavior over unnecessary abstractions.
- Maintain strict static typing.
- Test meaningful application behavior.
- Introduce dependencies only when necessary.
- Avoid redundant tests and infrastructure.
- Keep documentation concise and up to date.
- Collect data exclusively from authorized sources.
- Prioritize security and user privacy.