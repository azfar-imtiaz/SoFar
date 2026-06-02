#!/bin/bash
set -e

if [ "$COMMAND" = "worker" ]; then
    echo "Starting Celery worker..."
    exec uv run celery -A app.workers.celery_app worker --loglevel=info
else
    echo "Running database migrations..."
    uv run alembic upgrade head
    echo "Starting API server..."
    exec uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
fi