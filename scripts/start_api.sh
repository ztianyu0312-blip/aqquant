#!/usr/bin/env bash
set -euo pipefail

# Start AQQuant Industry API (FastAPI)
# Usage: scripts/start_api.sh [--host 0.0.0.0] [--port 8000] [--reload]

HOST=${HOST:-0.0.0.0}
PORT=${PORT:-8000}
RELOAD_FLAG=${RELOAD_FLAG:-}

# Allow override via args
EXTRA_ARGS="$@"

# Activate venv if exists
if [ -d ".venv" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

exec uvicorn aqquant.industry.api:app --host "${HOST}" --port "${PORT}" ${RELOAD_FLAG} ${EXTRA_ARGS}

