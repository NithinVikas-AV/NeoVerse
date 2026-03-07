#!/bin/sh
# Run DB migrations then start the API server.
set -e
echo "Running DB migrations..."
alembic upgrade head 2>/dev/null || echo "Skipping migrations (alembic not configured or no changes)"
echo "Starting FastAPI server..."
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
