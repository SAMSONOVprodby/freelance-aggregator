# Freelance Aggregator

A freelance opportunity aggregation platform with personalized Telegram notifications.

## Overview

Freelance Aggregator is designed to collect freelance opportunities from authorized websites and Telegram channels, process and classify them, and deliver relevant opportunities based on individual user preferences.

The initial target market is Russia.

## Project Status

The project foundation, core infrastructure, and source ingestion pipeline have been implemented.

### Completed

- **EPIC-001 — Project Foundation:** project initialization, dependency management, code quality, automated testing, and CI.
- **EPIC-002 — Core Infrastructure:** application configuration, PostgreSQL, Redis, synchronous and asynchronous database sessions, Alembic, Celery, FastAPI, logging, and health checks.
- **EPIC-003 — Sources & Ingestion:** source registry, permission management, execution tracking, common adapter contract, synthetic, JSON API, HTML and Telegram adapters, scheduling, atomic source claiming, retry backoff, timeout handling, and stale run recovery.

### Quality Metrics

| Metric | Result |
|---|---|
| Automated tests | 228 passed |
| Test coverage | 96.47% |
| Minimum coverage threshold | 80% |
| Static type checking | Passed |
| Linting and formatting | Passed |

### Next Milestone

EPIC-004 — Opportunity Processing: opportunity persistence, normalization, duplicate detection, rule-based classification, and moderation.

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
- HTTPX
- Selectolax
- Telethon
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
- SQLAdmin
- Nginx

## Architecture

The application follows a modular monolith architecture with independent runtime processes.

- FastAPI provides HTTP endpoints and will host the administrative interface.
- PostgreSQL serves as the primary persistent data store.
- Redis serves as the Celery message broker.
- Celery workers execute background tasks.
- Celery Beat schedules periodic tasks.
- Source adapters provide a common interface for collecting opportunities.
- The Telegram bot will provide the primary user interface.

Asynchronous database sessions are intended for asynchronous application components. Synchronous sessions are used by Celery workers and Alembic.

Database entities use UUID-based internal identifiers. External identifiers are stored separately.

### Task Queues

Celery uses three dedicated task queues:

| Queue | Responsibility | Status |
|---|---|---|
| `ingestion` | Source collection and scheduling | Implemented |
| `processing` | Opportunity processing | Planned |
| `delivery` | Notification delivery | Planned |

### Ingestion Pipeline

```text
Celery Beat
    |
    v
Ingestion Scheduler --> Stale Run Recovery
    |
    v
Due Source Selection
    |
    v
Redis / Ingestion Queue
    |
    v
Celery Worker
    |
    v
Atomic Source Claim
    |
    v
Source Adapter --> CollectionResult
    |
    v
Source Run Finalization --> PostgreSQL
```

The current pipeline collects raw opportunities and persists source execution metadata. Opportunity persistence and downstream processing will be implemented in EPIC-004.

## Sources & Ingestion

### Source Registry

The registry stores source configuration, permission status, collection intervals, scheduling information, and cursors. Collection requires an enabled source, approved permission status, and explicit `collection_allowed: true` permission.

Collection permission does not automatically grant permission to store, redistribute, or commercially use collected content.

### Source Adapters

All adapters implement a common collection contract and return a structured `CollectionResult`.

| Adapter | Key | Description |
|---|---|---|
| Synthetic | `synthetic` | Generates deterministic test identifiers and sample content |
| JSON API | `api` | Collects opportunities from configurable JSON endpoints |
| HTML | `html` | Extracts opportunities using configurable CSS selectors |
| Telegram | `telegram` | Collects messages from authorized Telegram channels |

Adapters collect and convert data into raw opportunity objects. Persistence, classification, duplicate detection, and notification delivery are handled outside adapters.

### Collection Contract

A raw opportunity contains an external identifier, title, original URL, optional description, and optional publication timestamp. A collection result contains a list of raw opportunities and an optional next cursor.

Collection cursors must only advance after the corresponding data has been successfully persisted.

### Source Execution Tracking

Each started collection creates a source run.

| Status | Description |
|---|---|
| `running` | Collection is in progress |
| `success` | Collection completed successfully |
| `failed` | Collection failed or was recovered after exceeding its execution threshold |

Source runs store collection timestamps, collected opportunity counts, and sanitized error type information.

### Scheduling

Celery Beat dispatches the ingestion scheduler every 30 seconds. The scheduler recovers stale runs, selects enabled and authorized sources that are due, excludes sources with active runs, and dispatches eligible synthetic source tasks to the ingestion queue.

Workers recheck source permissions, scheduling conditions, and active runs before starting collection.

### Concurrent Collection Protection

PostgreSQL row-level locking is used to atomically claim sources. Source claiming and run creation occur in the same transaction. Network operations execute outside that transaction.

Duplicate task messages may still occur, but redundant collection attempts are rejected during source claiming.

### Retry Policy

Temporary collection failures use exponential backoff.

| Consecutive failures | Retry delay |
|---|---|
| 1 | 30 seconds |
| 2 | 60 seconds |
| 3 | 120 seconds |
| 4 | 240 seconds |
| 5 | 480 seconds |
| 6 | 960 seconds |
| 7 or more | 1800 seconds |

Retryable failures include network and connection errors, request timeouts, HTTP 429 and 5xx responses, Telegram FloodWait errors, Celery soft time limit exceptions, and stale run recovery errors.

External retry delays take precedence when they exceed the calculated delay. Non-retryable failures use the configured collection interval, subject to applicable external retry delays. Successful collection resets the consecutive failure sequence.

Retry scheduling is persisted through `next_fetch_at` in PostgreSQL rather than Celery task retries.

### Timeout Handling

| Setting | Default |
|---|---|
| HTTP operation timeout | 10 seconds |
| Celery soft time limit | 240 seconds |
| Celery hard time limit | 300 seconds |
| Recovery grace period | 60 seconds |

Soft time limit exceptions can be handled by the collection service. Hard time limits may terminate worker processes before source execution metadata is finalized.

### Stale Source Run Recovery

A running source execution becomes eligible for recovery after exceeding the configured hard time limit plus the recovery grace period (360 seconds by default).

Recovered runs are marked as failed and rescheduled using the retry policy. Recovery is idempotent. Late finalization attempts cannot overwrite the status of an already finalized run. Recovery does not itself terminate a still-running adapter.

### Current Limitations

- Periodic collection is currently restricted to synthetic sources.
- Real external sources must remain disabled until authorization and integration requirements are satisfied.
- Collected opportunities are not yet persisted, and collection cursors are not yet advanced.
- Shared Telegram session concurrency protection and global FloodWait coordination are not yet implemented.
- External retry delay validation requires additional hardening.
- Production URL validation, response size limits, and source-specific rate limiting require further implementation.

The ingestion pipeline is intended for local development and controlled testing at this stage.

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
- Telegram API credentials and session configuration.

Telegram credentials are optional for local development with synthetic sources.

Never commit local environment files, Telegram session strings, API credentials, or other sensitive configuration.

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

The ingestion scheduler runs every 30 seconds. Each scheduling cycle recovers stale source runs and dispatches eligible synthetic source collection tasks.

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

Run integration tests against a dedicated local development or test database, never a production database. Stop Celery Worker and Celery Beat before running integration tests to avoid interference with test data. Recovery tests can modify stale runs in the configured database.

Start the local infrastructure and apply migrations before running integration tests:

```bash
docker compose up -d --wait
uv run --locked alembic upgrade head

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
│       ├── sources/
│       │   ├── adapters/
│       │   │   ├── api.py
│       │   │   ├── base.py
│       │   │   ├── html.py
│       │   │   ├── registry.py
│       │   │   ├── synthetic.py
│       │   │   └── telegram.py
│       │   ├── enums.py
│       │   ├── exceptions.py
│       │   ├── http.py
│       │   ├── models.py
│       │   ├── permissions.py
│       │   ├── recovery.py
│       │   ├── retry.py
│       │   ├── runs.py
│       │   ├── scheduler.py
│       │   ├── schemas.py
│       │   ├── service.py
│       │   └── telegram_client.py
│       └── tasks/
│           ├── app.py
│           ├── ingestion.py
│           └── lifecycle.py
├── tests/
│   ├── integration/
│   │   ├── test_collection_service.py
│   │   ├── test_database.py
│   │   ├── test_source_models.py
│   │   └── test_source_scheduler.py
│   ├── conftest.py
│   ├── test_api_adapter.py
│   ├── test_celery.py
│   ├── test_config.py
│   ├── test_database.py
│   ├── test_health.py
│   ├── test_html_adapter.py
│   ├── test_ingestion_tasks.py
│   ├── test_logging.py
│   ├── test_retry.py
│   ├── test_smoke.py
│   ├── test_source_adapters.py
│   ├── test_source_permissions.py
│   ├── test_synthetic_adapter.py
│   └── test_telegram_adapter.py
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
| EPIC-003 | Sources & Ingestion | Completed |
| EPIC-004 | Opportunity Processing | Next |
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