#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND_PORT="${ACCOUNTIQ_E2E_BACKEND_PORT:-8765}"
TEMP_ROOT=""
if [[ -z "${ACCOUNTIQ_E2E_DB_PATH:-}" || -z "${ACCOUNTIQ_E2E_DATA_DIR:-}" ]]; then
  TEMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/accountiq-e2e.XXXXXX")"
fi
DATA_DIR="${ACCOUNTIQ_E2E_DATA_DIR:-$TEMP_ROOT/data}"
DB="${ACCOUNTIQ_E2E_DB_PATH:-$DATA_DIR/accountiq_e2e.db}"

rm -f "$DB" "$DB-wal" "$DB-shm"
mkdir -p "$(dirname "$DB")" "$DATA_DIR" "$DATA_DIR/pdfs"

# Never inherit a developer's real SMTP settings into E2E. Most runs disable
# email completely; the password-recovery UI test uses an unreachable loopback
# sink so the server-rendered configuration can enable the form without any
# external delivery path. Its reset request/confirm endpoints are browser-stubbed.
if [[ "${ACCOUNTIQ_E2E_PASSWORD_RESET:-false}" == "true" ]]; then
  export SMTP_HOST="127.0.0.1"
  export SMTP_PORT="1"
  export SMTP_USER="accountiq-e2e@example.invalid"
  export SMTP_PASSWORD="e2e-only-not-a-secret"
  export FROM_EMAIL="accountiq-e2e@example.invalid"
else
  export SMTP_HOST=""
  export SMTP_PORT="587"
  export SMTP_USER=""
  export SMTP_PASSWORD=""
  export FROM_EMAIL=""
fi
export APP_BASE_URL="${APP_BASE_URL:-http://localhost:3000}"

export ACCOUNTIQ_DB_PATH="$DB"
export ACCOUNTIQ_DATA_DIR="$DATA_DIR"
export ACCOUNTIQ_E2E_MODE="${ACCOUNTIQ_E2E_MODE:-true}"
export ACCOUNTIQ_DEPLOYMENT_ENV="test"
export ACCOUNTIQ_PILOT_MODE="${ACCOUNTIQ_PILOT_MODE:-false}"
export ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED="${ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED:-false}"
export SECRET_KEY="e2e-secret-key-not-for-production"
export COOKIE_SECURE=false
export OWNER_EMAIL="owner-e2e@example.com"
export OPENAI_API_KEY="sk-e2e-placeholder"
export OPENAI_MODEL="gpt-5.4-mini"

UVICORN="$ROOT/venv/bin/uvicorn"
if [[ ! -x "$UVICORN" ]]; then
  PARENT_ROOT="$(cd "$ROOT/../.." 2>/dev/null && pwd)"
  if [[ -x "$PARENT_ROOT/venv/bin/uvicorn" ]]; then
    UVICORN="$PARENT_ROOT/venv/bin/uvicorn"
  else
    UVICORN="$(command -v uvicorn)"
  fi
fi

cd "$ROOT/backend"
"$UVICORN" main:app --port "$BACKEND_PORT" &
SERVER_PID=$!

cleanup() {
  trap - EXIT INT TERM
  if kill -0 "$SERVER_PID" 2>/dev/null; then
    kill -TERM "$SERVER_PID" 2>/dev/null || true
  fi
  wait "$SERVER_PID" 2>/dev/null || true
  if [[ -n "$TEMP_ROOT" ]]; then
    rm -rf "$TEMP_ROOT"
  fi
}

trap cleanup EXIT INT TERM

wait "$SERVER_PID"
