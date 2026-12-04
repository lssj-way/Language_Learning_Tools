# Agent guide (Claude Code, Codex, other coding agents)

This repository is designed for multi-agent collaboration. Read `README.md`, `docs/ARCHITECTURE.md`,
`docs/DECISIONS.md` and `docs/STATUS.md` before changing behaviour.

## Ownership boundaries (avoid editing the same files in parallel)

| Area | Paths | Typical agent |
|---|---|---|
| Backend API & data | `backend/app/api/`, `backend/app/models.py`, `backend/alembic/`, `backend/app/services/` | Backend |
| NLP & AI providers | `backend/app/nlp/`, `backend/app/providers/` | AI/NLP |
| Audio | `backend/app/tts/`, `backend/app/services/audio.py` | Audio |
| Frontend | `frontend/src/` | Frontend |
| Tests & CI | `backend/tests/`, `frontend/e2e/`, `frontend/src/**/*.test.*`, `.github/` | QA |
| Docs | `docs/`, `README.md` | any (append, don't rewrite others' entries) |

`frontend/src/lib/types.ts` mirrors `backend/app/schemas.py` + `providers/base.py`; change both together.

## Rules
1. Never commit secrets. Keys come from env vars (`.env.example` documents them).
2. Do not make mock behaviour look real. Anything mocked must set `is_mock` and show a badge.
3. Schema changes need an Alembic migration: `cd backend && uv run alembic revision --autogenerate -m "..."`,
   then replace `app.models.UTCDateTime()` with `sa.DateTime()` in the generated file.
4. Record significant design decisions as a new ADR in `docs/DECISIONS.md`, and update `docs/STATUS.md`.
5. Run before pushing: `./scripts/test.sh` (or the subset you touched: `uv run pytest`, `npm test`,
   `npm run typecheck`, `npm run e2e`).
6. No paid external services, deployments or production changes without the owner's approval.

## Commands
```bash
cd backend && uv sync && uv run pytest && uv run ruff check app tests alembic
cd frontend && npm install && npm run typecheck && npm test && npm run e2e
```
