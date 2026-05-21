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


@pytest.mark.asyncio
async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_analyze_auth_prompt(client):
    response = await client.post(
        "/v1/analyze",
        json={"prompt": "Build me a scalable auth system"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"]
    assert len(data["ambiguities"]) >= 1
    assert len(data["questions"]) >= 1
    assert "clarify-auth" in data["skills_matched"]


@pytest.mark.asyncio
async def test_full_clarification_flow(client):
    analyze = await client.post(
