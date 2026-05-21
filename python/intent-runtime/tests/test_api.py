import json
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from intent_runtime.storage import Storage


@pytest.fixture
async def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("INTENTOS_DATABASE_PATH", str(db_path))
    monkeypatch.setenv("INTENTOS_SKILLS_DIR", str(Path(__file__).resolve().parents[3] / "skills"))

    from intent_runtime import config, main

    config.settings.database_path = str(db_path)
    config.settings.skills_dir = str(Path(__file__).resolve().parents[3] / "skills")
    main.storage = Storage(str(db_path))
    await main.storage.init()

    transport = ASGITransport(app=main.app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

