#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ ! -f .env ]]; then
  cp .env.example .env
fi

# shellcheck disable=SC1091
source .env 2>/dev/null || true

mkdir -p data

echo "Starting IntentOS runtime on ${INTENTOS_HOST:-127.0.0.1}:${INTENTOS_PORT:-8787}..."
uv run intent-runtime
