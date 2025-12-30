#!/usr/bin/env bash
set -euo pipefail

# Run AQQuant Industry CLI quick report
# Usage: scripts/run_cli.sh [--top 8] [--min-strength 5] [--refresh] [--json]

TOP=${TOP:-10}
MIN_STRENGTH=${MIN_STRENGTH:-5}
REFRESH_FLAG=${REFRESH_FLAG:-}
JSON_FLAG=${JSON_FLAG:-}

# Activate venv if exists
if [ -d ".venv" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

exec python -m aqquant.industry.cli --top "$TOP" --min-strength "$MIN_STRENGTH" ${REFRESH_FLAG} ${JSON_FLAG} "$@"

