#!/usr/bin/env bash
# Start backend (FastAPI :8000) and frontend (Vite :5173) for local development.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend" && uv sync --quiet
cd "$ROOT/frontend" && [ -d node_modules ] || npm install
trap 'kill 0' EXIT
(cd "$ROOT/backend" && uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000) &
(cd "$ROOT/frontend" && npm run dev -- --host) &
wait
