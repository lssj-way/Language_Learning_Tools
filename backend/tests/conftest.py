from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

_tmp = tempfile.mkdtemp(prefix="mlp-test-")
os.environ["MLP_DATA_DIR"] = _tmp
os.environ["MLP_LLM_PROVIDER"] = "mock"
os.environ.pop("ANTHROPIC_API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402

from app.db import make_engine, set_engine  # noqa: E402
from app.migrate import upgrade_db  # noqa: E402
from app.providers import registry  # noqa: E402


@pytest.fixture()
def client(tmp_path: Path):
    engine = make_engine(f"sqlite:///{tmp_path / 'test.db'}")
    upgrade_db(engine)
    set_engine(engine)
    registry.clear_override()
    from app.main import create_app

    with TestClient(create_app(run_migrations=False)) as c:
        yield c
    registry.clear_override()
    engine.dispose()
