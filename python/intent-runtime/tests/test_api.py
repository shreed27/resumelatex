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
        "/v1/analyze",
        json={"prompt": "Build me a scalable auth system", "skill": "clarify-auth"},
    )
    session_id = analyze.json()["session_id"]
    questions = analyze.json()["questions"]

    answers = [
        {"question_id": q["id"], "value": f"answer-for-{q['topic']}"}
        for q in questions
    ]
    clarify = await client.post(
        "/v1/clarify",
        json={"session_id": session_id, "answers": answers},
    )
    assert clarify.status_code == 200
    assert clarify.json()["ready_for_contract"] is True

    contract = await client.post(
        "/v1/contract",
        json={"session_id": session_id},
    )
    assert contract.status_code == 200
    payload = contract.json()["contract"]
    assert payload["original_prompt"] == "Build me a scalable auth system"
    assert payload["skills_applied"] == ["clarify-auth"]

    schema_path = (
        Path(__file__).resolve().parents[3] / "schemas" / "intent-contract.v1.json"
    )
    schema = json.loads(schema_path.read_text())
    import jsonschema

    jsonschema.validate(payload, schema)


@pytest.mark.asyncio
async def test_list_and_run_skill(client):
    skills = await client.get("/v1/skills")
    assert skills.status_code == 200
    names = [s["name"] for s in skills.json()["skills"]]
    assert "clarify-auth" in names

    run = await client.post(
        "/v1/skills/clarify-auth/run",
        json={"prompt": "Build auth system"},
    )
    assert run.status_code == 200
    assert run.json()["matched"] is True
    assert len(run.json()["questions"]) == 4
