
# Freelance Aggregator

A Python-based freelance opportunity aggregator designed to help
freelancers discover relevant projects through personalized
Telegram notifications.

## Project Status

Early development (MVP).

## Planned Features

- Opportunity collection from authorized websites and Telegram channels.
- Rule-based opportunity classification.
- Duplicate detection.
- Personalized subscriptions and filtering.
- Real-time Telegram notifications.
- Automated and manual moderation.
- Administrative panel.
- Basic product analytics.

## Planned Technology Stack

- Python 3.12
- FastAPI
- Aiogram
- PostgreSQL
- SQLAlchemy
- Alembic
- Redis
- Celery
- Docker Compose

## Getting Started

### Prerequisites

- Python 3.12
- uv
- Git

### Installation

Clone the repository, navigate to the project directory, and run:

```bash
uv sync --locked
```

### Verify Installation

```bash
uv run python -c "import freelance_aggregator; print('OK')"
```

## Development Principles

- Keep It Simple (KISS).
- You Aren't Gonna Need It (YAGNI).
- Modular monolith architecture.
- Explicit and predictable business logic.
- Automated testing.
- Security and data privacy by design.
- Authorized data collection only.
