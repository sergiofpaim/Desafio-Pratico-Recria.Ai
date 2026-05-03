# Resilient Event Mini-API

FastAPI-based API for event ingestion with idempotency, asynchronous processing, and retry with backoff.

## Stack

- Python 3.11+
- FastAPI
- Pydantic
- SQLAlchemy ORM
- PostgreSQL (docker-compose)
- Pytest

## How to run **with** Docker Compose

1. Start API + PostgreSQL:

```bash
docker compose up --build -d
```

2. Access:

- Swagger: `http://localhost:8000/docs`

## Running tests

```bash
pytest -q
```

## Type checking (mypy)

```bash
mypy app
```

## Endpoints

### POST `/events`

Payload:

```json
{
  "event_id": "string",
  "payload": { "any": "json" }
}
```

Behavior:

- Persists the event with initial status `pending`.
- Ensures idempotency via unique `event_id`.
- If duplicated, returns the existing event without reprocessing.
- Triggers asynchronous processing with retry.

### GET `/events/status?limit=10&offset=0`

Returns a paginated list of events with:

- `event_id`
- `status` (`pending`, `processed`, `failed`)
- `retries`
- `created_at`

## Architecture decisions

- **Two-layer idempotency**: existence check + `UNIQUE` constraint at the database level for concurrency safety.
- **Separation of concerns (layered architecture)**:
  - `controller/routes.py`: HTTP transport layer
  - `dtos/event_dto.py`: input/output contracts (DTOs)
  - `services/event_service.py`: business logic
  - `models/event.py`: persistence layer
  - `infra/database.py`: database connection and session
- **Dependency injection**: database session injected via `Depends(get_db)`.
- **Structured logging**: JSON logs with standardized fields (`timestamp`, `level`, `logger`, `message`) and event metadata.
- **Resilient processing**:
  - Failure simulation
  - Processing delay
  - Up to 3 retry attempts with incremental backoff
  - Final state: `processed` or `failed`

## What was simplified

- **No migrations (Alembic):** schema is created at startup via `Base.metadata.create_all` to simplify setup and reduce operational complexity for this delivery.
- **Process-local retry:** current strategy meets functional requirements, but in a real production environment it could evolve to a persistent queue with dedicated workers.
- **Out-of-scope items excluded:** authentication, cloud deployment, CI/CD, and frontend were intentionally not implemented.
