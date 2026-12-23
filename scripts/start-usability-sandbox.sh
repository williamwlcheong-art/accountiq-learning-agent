#!/usr/bin/env bash
# Start a loopback-only, disposable AccountIQ environment for supervised usability sessions.
set -euo pipefail
umask 077

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEMP_BASE="${TMPDIR:-/tmp}"
while [ "$TEMP_BASE" != "/" ] && [ "${TEMP_BASE%/}" != "$TEMP_BASE" ]; do
  TEMP_BASE="${TEMP_BASE%/}"
done
FRONTEND_PORT="${ACCOUNTIQ_USABILITY_FRONTEND_PORT:-3000}"
BACKEND_PORT="${ACCOUNTIQ_USABILITY_BACKEND_PORT:-8765}"
USABILITY_DIST_DIR="${ACCOUNTIQ_USABILITY_DIST_DIR:-.next-e2e-usability}"
USABILITY_TEST_ENQUIRY_EMAIL="${ACCOUNTIQ_USABILITY_TEST_ENQUIRY_EMAIL:-}"
if [ -z "$USABILITY_TEST_ENQUIRY_EMAIL" ]; then
  # Read only the private local test setting using Next's environment loader.
  USABILITY_TEST_ENQUIRY_EMAIL="$(cd "$ROOT/web" && node -e '
    require("@next/env").loadEnvConfig(process.cwd(), true, { info() {}, error() {} });
    process.stdout.write(process.env.ACCOUNTIQ_USABILITY_TEST_ENQUIRY_EMAIL || "");
  ')"
fi
SESSION_ROOT=""
BACKEND_PID=""
FRONTEND_PID=""

validate_port() {
  case "$1" in
    ''|*[!0-9]*)
      printf 'Port must be a number from 1024 to 65535: %s\n' "$1" >&2
      exit 2
      ;;
  esac
  if [ "$1" -lt 1024 ] || [ "$1" -gt 65535 ]; then
    printf 'Port must be a number from 1024 to 65535: %s\n' "$1" >&2
    exit 2
  fi
}

validate_port "$FRONTEND_PORT"
validate_port "$BACKEND_PORT"
if [[ ! "$USABILITY_DIST_DIR" =~ ^\.next-e2e-usability(-[A-Za-z0-9_-]+)?$ ]]; then
  # A prepared release build may be read by the standalone server only.
  if [ "${ACCOUNTIQ_USABILITY_STANDALONE:-false}" != "true" ] || [[ ! "$USABILITY_DIST_DIR" =~ ^\.next-release-[A-Za-z0-9_-]+$ ]]; then
    printf 'Usability builds must use a dedicated usability directory or a prepared standalone release directory: %s\n' "$USABILITY_DIST_DIR" >&2
    exit 2
  fi
fi
if [ "${ACCOUNTIQ_USABILITY_STANDALONE:-false}" = "true" ] && [ ! -f "$ROOT/web/$USABILITY_DIST_DIR/standalone/server.js" ]; then
  printf 'Build and prepare the dedicated usability standalone output first: %s\n' "$USABILITY_DIST_DIR" >&2
  exit 2
fi
if [ -n "$USABILITY_TEST_ENQUIRY_EMAIL" ] && [[ ! "$USABILITY_TEST_ENQUIRY_EMAIL" =~ ^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}$ ]]; then
  printf 'The optional local test enquiry address is not a valid email address.\n' >&2
  exit 2
fi
if [ "$FRONTEND_PORT" = "$BACKEND_PORT" ]; then
  printf 'Frontend and backend need different ports.\n' >&2
  exit 2
fi

python3 - "$FRONTEND_PORT" "$BACKEND_PORT" <<'PY'
import socket
import sys

for value in sys.argv[1:]:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        try:
            listener.bind(("127.0.0.1", int(value)))
        except OSError as error:
            print(f"Local port {value} is not available: {error}", file=sys.stderr)
            raise SystemExit(1)
PY

SESSION_ROOT="$(mktemp -d "$TEMP_BASE/accountiq-usability.XXXXXX")"
case "$SESSION_ROOT" in
  "$TEMP_BASE"/accountiq-usability.*) ;;
  *)
    printf 'Refusing to use an unexpected temporary directory: %s\n' "$SESSION_ROOT" >&2
    exit 2
    ;;
esac
chmod 700 "$SESSION_ROOT"
mkdir -m 700 "$SESSION_ROOT/data"

cleanup() {
  trap - EXIT INT TERM
  if [ -n "$FRONTEND_PID" ] && kill -0 "$FRONTEND_PID" 2>/dev/null; then
    kill -TERM "$FRONTEND_PID" 2>/dev/null || true
  fi
  if [ -n "$BACKEND_PID" ] && kill -0 "$BACKEND_PID" 2>/dev/null; then
    kill -TERM "$BACKEND_PID" 2>/dev/null || true
  fi
  if [ -n "$FRONTEND_PID" ]; then wait "$FRONTEND_PID" 2>/dev/null || true; fi
  if [ -n "$BACKEND_PID" ]; then wait "$BACKEND_PID" 2>/dev/null || true; fi
  case "$SESSION_ROOT" in
    "$TEMP_BASE"/accountiq-usability.*) rm -rf -- "$SESSION_ROOT" ;;
  esac
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

export ACCOUNTIQ_E2E_MODE=true
export ACCOUNTIQ_E2E_REAL_INGESTION=true
export ACCOUNTIQ_USABILITY_SANDBOX=true
export ACCOUNTIQ_DEPLOYMENT_ENV=test
export ACCOUNTIQ_PILOT_MODE=false
export ACCOUNTIQ_PILOT_OPENAI_EXTRACTION_ENABLED=false
export ACCOUNTIQ_SELF_REGISTRATION_ENABLED=true
export ACCOUNTIQ_REPORT_GENERATION_MODE=evidence
export ACCOUNTIQ_E2E_BACKEND_PORT="$BACKEND_PORT"
export ACCOUNTIQ_E2E_DATA_DIR="$SESSION_ROOT/data"
export ACCOUNTIQ_E2E_DB_PATH="$SESSION_ROOT/data/accountiq_e2e.db"
export APP_BASE_URL="http://127.0.0.1:$FRONTEND_PORT"
export SMTP_HOST=""
export SMTP_USER=""
export SMTP_PASSWORD=""
export FROM_EMAIL=""
export OPENAI_API_KEY=""

"$ROOT/scripts/start-e2e-backend.sh" &
BACKEND_PID=$!

(
  cd "$ROOT/web"
  export FASTAPI_ORIGIN="http://127.0.0.1:$BACKEND_PORT"
  export ACCOUNTIQ_E2E_MODE=true
  export ACCOUNTIQ_E2E_DIST_DIR="$USABILITY_DIST_DIR"
  export ACCOUNTIQ_PILOT_MODE=false
  export ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL_APPROVED=false
  export ACCOUNTIQ_PUBLIC_PILOT_ENQUIRY_EMAIL=""
  export ACCOUNTIQ_USABILITY_TEST_ENQUIRY_EMAIL="$USABILITY_TEST_ENQUIRY_EMAIL"
  export NEXT_PUBLIC_PILOT_ENQUIRY_EMAIL=""
  if [ "${ACCOUNTIQ_USABILITY_STANDALONE:-false}" = "true" ]; then
    export HOSTNAME=127.0.0.1
    export PORT="$FRONTEND_PORT"
    exec node scripts/start-standalone.mjs
  fi
  exec ./node_modules/.bin/next dev --hostname 127.0.0.1 --port "$FRONTEND_PORT"
) &
FRONTEND_PID=$!

wait_for_url() {
  local url="$1"
  local label="$2"
  local attempt
  for attempt in $(seq 1 60); do
    if curl --fail --silent "$url" >/dev/null 2>&1; then return 0; fi
    if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
      printf 'The isolated backend stopped before %s became ready.\n' "$label" >&2
      return 1
    fi
    if [ -n "$FRONTEND_PID" ] && ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
      printf 'The local frontend stopped before %s became ready.\n' "$label" >&2
      return 1
    fi
    sleep 1
  done
  printf 'Timed out waiting for %s at %s.\n' "$label" "$url" >&2
  return 1
}

wait_for_url "http://127.0.0.1:$BACKEND_PORT/health" "backend health" || exit 1
wait_for_url "http://127.0.0.1:$FRONTEND_PORT/login" "login page" || exit 1

cat <<EOF

AccountIQ usability sandbox is ready at http://127.0.0.1:$FRONTEND_PORT
Backend: http://127.0.0.1:$BACKEND_PORT
Temporary synthetic-data store: $SESSION_ROOT

Registration and uploads are enabled only in this local E2E sandbox. SMTP,
live AI credentials and public pilot contact approval remain disabled. Any
configured local enquiry link opens an unsent draft only. Statement files use
the local extraction/OCR path. Use fictional details and the provided
synthetic statement files only. Press Ctrl-C to stop both servers and erase
this session's temporary database and files.
EOF

if [ -n "$USABILITY_TEST_ENQUIRY_EMAIL" ]; then
  printf 'A local-only private-pilot enquiry draft is configured for this test session; no email will be sent automatically.\n'
fi

wait "$FRONTEND_PID"
