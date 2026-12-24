# Freelance Aggregator

A freelance opportunity aggregation platform with personalized Telegram notifications.

## Overview

Freelance Aggregator is designed to collect freelance opportunities from authorized websites and Telegram channels, process and classify them, and deliver relevant opportunities to users based on their individual preferences.

The initial target market is Russia.

## Project Status

The project is in early development.

The initial development environment, dependency management, code quality tools, automated testing, and continuous integration have been configured.

Application functionality is currently under development.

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
- SQLAlchemy
- Alembic
- PostgreSQL
- Redis
- Celery
- HTTPX
- Pydantic
- Docker and Docker Compose
- Nginx

## Prerequisites

- Python 3.12
- uv
- Git

## Getting Started

Clone the repository:

```bash
git clone https://github.com/SAMSONOVprodby/freelance-aggregator.git
cd freelance-aggregator
```

Install project dependencies:

```bash
uv sync --locked
```

Verify the installation:

```bash
uv run --locked python -c "import freelance_aggregator; print('OK')"
```

## Development Commands

Run linting:

```bash
uv run --locked ruff check .
```

Format code:

```bash
uv run --locked ruff format .
```

Check formatting:

```bash
uv run --locked ruff format --check .
```

Run static type checking:

```bash
uv run --locked mypy
```

Run tests:

```bash
uv run --locked pytest
```

Run tests with coverage:

```bash
uv run --locked pytest --cov=freelance_aggregator --cov-report=term-missing
```

Validate the dependency lockfile:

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
├── CONTRIBUTING.md
├── README.md
├── pyproject.toml
└── uv.lock
```

## Development Principles

- Keep the architecture simple and maintainable.
- Follow KISS, DRY, and YAGNI principles.
- Prefer explicit behavior over unnecessary abstractions.
- Use a modular monolith architecture.
- Maintain strict static typing.
- Test meaningful application behavior.
- Introduce dependencies only when necessary.
- Collect data exclusively from authorized sources.
- Prioritize security and user privacy.