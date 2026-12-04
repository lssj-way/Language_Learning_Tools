#!/usr/bin/env bash
# Run all test suites: backend (pytest), frontend unit (vitest), typecheck, E2E (playwright).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
(cd "$ROOT/backend" && uv run ruff check app tests alembic && uv run pytest)
(cd "$ROOT/frontend" && npm run typecheck && npm test && npm run e2e)
