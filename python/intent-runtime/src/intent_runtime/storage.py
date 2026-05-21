import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

import aiosqlite
import jsonschema

from intent_runtime.config import settings
from intent_runtime.models import IntentContract


class Storage:
    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path or settings.database_path
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._schema: dict | None = None

    @property
    def schema(self) -> dict:
        if self._schema is None:
            with settings.schema_path.open() as f:
                self._schema = json.load(f)
        return self._schema

    async def init(self) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    prompt TEXT NOT NULL,
                    skill TEXT,
                    state_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS contracts (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    contract_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            await db.commit()

    async def save_session(
        self, session_id: str, prompt: str, skill: str | None, state: dict
    ) -> None:
        now = datetime.now(UTC).isoformat()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO sessions (id, prompt, skill, state_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    state_json = excluded.state_json,
                    updated_at = excluded.updated_at
                """,
                (session_id, prompt, skill, json.dumps(state), now, now),
            )
            await db.commit()

    async def get_session(self, session_id: str) -> dict | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM sessions WHERE id = ?", (session_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if row is None:
                    return None
                return {
                    "id": row["id"],
                    "prompt": row["prompt"],
                    "skill": row["skill"],
                    "state": json.loads(row["state_json"]),
                    "created_at": row["created_at"],
                }

    async def save_contract(self, contract: IntentContract, session_id: str) -> None:
        payload = contract.model_dump(mode="json")
        jsonschema.validate(payload, self.schema)
        now = datetime.now(UTC).isoformat()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO contracts (id, session_id, contract_json, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (contract.id, session_id, json.dumps(payload), now),
            )
            await db.commit()

    async def get_contract(self, contract_id: str) -> IntentContract | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT contract_json FROM contracts WHERE id = ?", (contract_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if row is None:
                    return None
                return IntentContract.model_validate(json.loads(row["contract_json"]))


def new_session_id() -> str:
    return str(uuid.uuid4())
