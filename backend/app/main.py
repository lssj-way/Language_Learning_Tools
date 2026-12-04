"""FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .api import analysis, audio, documents, system, vocab
from .config import get_settings
from .db import get_engine
from .migrate import upgrade_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    upgrade_db(get_engine())
    yield


def create_app(run_migrations: bool = True) -> FastAPI:
    app = FastAPI(title="Multilingual Learning Platform API", version="0.1.0",
                  lifespan=lifespan if run_migrations else None)
    app.add_middleware(
        CORSMiddleware, allow_origins=get_settings().cors_origins, allow_credentials=False,
        allow_methods=["*"], allow_headers=["*"],
    )
    for r in (system.router, documents.router, analysis.router, audio.router, vocab.router):
        app.include_router(r)

    # Serve a production frontend build if present (single-port deployment).
    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if dist.exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def spa(full_path: str):
            if full_path.startswith("api/"):
                raise HTTPException(404, "not found")
            target = dist / full_path
            if full_path and target.is_file():
                return FileResponse(target)
            return FileResponse(dist / "index.html")

    return app


app = create_app()
