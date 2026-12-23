#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT="${ACCOUNTIQ_PORT:-8765}"

export ACCOUNTIQ_DEMO_MODE=true
export ACCOUNTIQ_AUTH_DISABLED="${ACCOUNTIQ_AUTH_DISABLED:-true}"
export ACCOUNTIQ_SELF_REGISTRATION_ENABLED="${ACCOUNTIQ_SELF_REGISTRATION_ENABLED:-true}"
export COOKIE_SECURE="${COOKIE_SECURE:-false}"
if [[ -z "${SECRET_KEY:-}" ]]; then
  export SECRET_KEY="$(openssl rand -hex 32)"
fi

cd "$ROOT/backend"

# Limit WatchFiles to backend source so venv changes do not restart the API.
if [[ -x "$ROOT/venv/bin/python" ]]; then
  exec "$ROOT/venv/bin/python" -m uvicorn main:app \
    --reload --reload-dir "$ROOT/backend" --port "$PORT"
fi

exec python -m uvicorn main:app \
  --reload --reload-dir "$ROOT/backend" --port "$PORT"
