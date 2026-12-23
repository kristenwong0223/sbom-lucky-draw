#!/usr/bin/env bash
set -euo pipefail

# Simple local runner (assumes PostgreSQL is running)
export DATABASE_URL="${DATABASE_URL:-postgresql+psycopg2://lucky:lucky@localhost:5432/lucky_draw}"
export SECRET_KEY="${SECRET_KEY:-sbom-test-secret}"
export PYTHONPATH="$(pwd)"

echo "Installing dependencies..."
pip install -r requirements.txt

echo "Starting FastAPI on http://0.0.0.0:8000"
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
