# Freelance Aggregator

A freelance opportunity aggregation platform with personalized Telegram notifications.

## Overview

Freelance Aggregator is designed to collect freelance opportunities from authorized websites and Telegram channels, process and classify them, and deliver relevant opportunities based on individual user preferences.

The initial target market is Russia.

## Project Status

Early development.

Project initialization, dependency management, code quality tools, automated testing, and continuous integration have been configured.

Application functionality is under development.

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

### Development Tools

- Python 3.12
- uv
- Ruff
- Mypy
- Pytest
- pytest-cov
- GitHub Actions

### Planned Application Stack

- FastAPI
- Aiogram
- Pydantic
- SQLAlchemy
- Alembic
- PostgreSQL
- Redis
- Celery
- HTTPX
- Docker and Docker Compose
- Nginx

## Getting Started

### Prerequisites

- Python 3.12
- uv
- Git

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

### Testing

```bash
uv run --locked pytest
```

### Test Coverage

```bash
uv run --locked pytest --cov=freelance_aggregator --cov-report=term-missing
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
├── src/
│   └── freelance_aggregator/
│       └── __init__.py
├── tests/
│   ├── __init__.py
│   └── test_smoke.py
├── .gitignore
├── .python-version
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
```

Commit messages follow the Conventional Commits format.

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