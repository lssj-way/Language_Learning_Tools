.PHONY: setup voices dev test backend frontend build serve
setup:
	cd backend && uv sync
	cd frontend && npm install
# Natural (neural) voices for English/German/Italian
voices:
	./scripts/setup_piper.sh
dev:
	./scripts/dev.sh
test:
	./scripts/test.sh
backend:
	cd backend && uv run uvicorn app.main:app --reload --port 8000
frontend:
	cd frontend && npm run dev
build:
	cd frontend && npm run build
# Single-port mode: FastAPI serves the built frontend at http://127.0.0.1:8000
serve: build
	cd backend && uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
