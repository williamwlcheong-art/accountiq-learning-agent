#!/usr/bin/env bash
# Private operator-run pilot. Bind only to loopback; never use this as a public deployment.
set -euo pipefail
umask 077
PILOT_PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PILOT_PROJECT_ROOT"
export ACCOUNTIQ_PILOT_MODE=true
export ACCOUNTIQ_DEPLOYMENT_ENV=local
export ACCOUNTIQ_AUTH_DISABLED=false
export ACCOUNTIQ_DEMO_MODE=false
export ACCOUNTIQ_E2E_MODE=false
export ACCOUNTIQ_REPORT_GENERATION_MODE=evidence
# Statement text stays local unless the operator explicitly opts in. In the
# default mode, clear an inherited key so the project .env cannot activate it.
export ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED="${ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED:-false}"
case "$ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED" in
  true|TRUE|True|1|yes|YES|Yes|on|ON|On) ;;
  *) export OPENAI_API_KEY="" ;;
esac
# No automated customer communications in the private pilot.
export SMTP_HOST=""
export ACCOUNTIQ_DB_PATH="${ACCOUNTIQ_PILOT_DB_PATH:-$PILOT_PROJECT_ROOT/data/pilot/accountiq.db}"
export ACCOUNTIQ_DATA_DIR="${ACCOUNTIQ_PILOT_DATA_DIR:-$PILOT_PROJECT_ROOT/data/pilot}"
mkdir -p "$ACCOUNTIQ_DATA_DIR"
PILOT_DATA_REAL="$(cd "$ACCOUNTIQ_DATA_DIR" && pwd -P)"
case "$PILOT_DATA_REAL" in
  /|"$PILOT_PROJECT_ROOT"|"$HOME")
    printf 'Refusing to use a broad directory as the private pilot data store: %s\n' "$PILOT_DATA_REAL" >&2
    exit 1
    ;;
esac
mkdir -p "$(dirname "$ACCOUNTIQ_DB_PATH")"
PILOT_DB_PARENT_REAL="$(cd "$(dirname "$ACCOUNTIQ_DB_PATH")" && pwd -P)"
case "$PILOT_DB_PARENT_REAL" in
  "$PILOT_DATA_REAL"|"$PILOT_DATA_REAL"/*) ;;
  *)
    printf 'The pilot database must be inside the private pilot data store: %s\n' "$PILOT_DB_PARENT_REAL" >&2
    exit 1
    ;;
esac
PILOT_DB_NAME="${ACCOUNTIQ_DB_PATH##*/}"
if [ "$PILOT_DB_NAME" != "accountiq.db" ]; then
  printf 'The pilot database filename must be accountiq.db: %s\n' "$ACCOUNTIQ_DB_PATH" >&2
  exit 1
fi
PILOT_DB_PARENT_RELATIVE="${PILOT_DB_PARENT_REAL#"$PILOT_DATA_REAL"}"
PILOT_DB_PARENT_RELATIVE="${PILOT_DB_PARENT_RELATIVE#/}"
if [ -n "$PILOT_DB_PARENT_RELATIVE" ]; then
  PILOT_DB_RELATIVE_PATH="$PILOT_DB_PARENT_RELATIVE/$PILOT_DB_NAME"
else
  PILOT_DB_RELATIVE_PATH="$PILOT_DB_NAME"
fi
PILOT_DB_RELATIVE_ROOT="${PILOT_DB_RELATIVE_PATH%%/*}"
PILOT_DB_RELATIVE_ROOT_LOWER="$(printf '%s' "$PILOT_DB_RELATIVE_ROOT" | tr '[:upper:]' '[:lower:]')"
if [ "$PILOT_DB_RELATIVE_PATH" != "$PILOT_DB_NAME" ]; then
  case "$PILOT_DB_RELATIVE_ROOT_LOWER" in
    accountiq.db|erasure-log.jsonl|exports|manifest.json|pdfs)
      printf 'The pilot database path must not overlap a reserved store path: %s\n' "$ACCOUNTIQ_DB_PATH" >&2
      exit 1
      ;;
  esac
fi
if [ -L "$ACCOUNTIQ_DB_PATH" ]; then
  printf 'The pilot database path must not be a symlink: %s\n' "$ACCOUNTIQ_DB_PATH" >&2
  exit 1
fi
chmod 700 "$PILOT_DATA_REAL" "$PILOT_DB_PARENT_REAL"
exec "${ACCOUNTIQ_PYTHON:-$PILOT_PROJECT_ROOT/venv/bin/python}" -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port "${ACCOUNTIQ_PILOT_PORT:-8765}"
