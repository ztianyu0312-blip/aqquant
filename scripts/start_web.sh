#!/usr/bin/env bash
set -euo pipefail

# Start AQQuant Web (FastAPI + Jinja pages)
# - Loads environment variables from .env if present (DASHSCOPE_API_KEY etc.)
# - Optionally kills existing process on the same port
#
# Usage:
#   scripts/start_web.sh
#   HOST=0.0.0.0 PORT=8000 RELOAD=1 scripts/start_web.sh
#   KILL_PORT=1 scripts/start_web.sh

HOST=${HOST:-0.0.0.0}
PORT=${PORT:-8000}
RELOAD=${RELOAD:-0}
KILL_PORT=${KILL_PORT:-1}

# Activate venv if exists
if [ -d ".venv" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

# Load .env (simple KEY=VALUE lines)
if [ -f ".env" ]; then
  set -a
  # shellcheck disable=SC1091
  source ".env"
  set +a
  echo "[start_web] Loaded .env"
else
  echo "[start_web] No .env found in project root" >&2
fi

if [ "${KILL_PORT}" = "1" ]; then
  if command -v lsof >/dev/null 2>&1; then
    PIDS=$(lsof -ti tcp:"${PORT}" || true)
    if [ -n "${PIDS}" ]; then
      echo "[start_web] Killing processes on port ${PORT}: ${PIDS}" >&2
      kill -9 ${PIDS} || true
    fi
  fi
fi

ARGS=("aqquant.web.app:app" "--host" "${HOST}" "--port" "${PORT}")
if [ "${RELOAD}" = "1" ]; then
  ARGS+=("--reload")
fi

echo "[start_web] Starting web at http://${HOST}:${PORT} (reload=${RELOAD})"
exec uvicorn "${ARGS[@]}"

