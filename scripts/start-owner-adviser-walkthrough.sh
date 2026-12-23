#!/usr/bin/env bash
# Launch a disposable, loopback-only owner/adviser walkthrough.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export ACCOUNTIQ_USABILITY_FRONTEND_PORT="${ACCOUNTIQ_USABILITY_FRONTEND_PORT:-3560}"
export ACCOUNTIQ_USABILITY_BACKEND_PORT="${ACCOUNTIQ_USABILITY_BACKEND_PORT:-18767}"
export ACCOUNTIQ_USABILITY_DIST_DIR="${ACCOUNTIQ_USABILITY_DIST_DIR:-.next-e2e-usability-owner-walkthrough}"
exec "$ROOT/scripts/start-usability-sandbox.sh"
