"""IntentOS MCP server — exposes runtime as MCP tools for Cursor."""

import json
from typing import Any

import httpx
from intent_runtime.config import settings
from mcp.server.fastmcp import FastMCP

RUNTIME_URL = f"http://{settings.host}:{settings.port}"
mcp = FastMCP("IntentOS")


async def _post(path: str, body: dict[str, Any]) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(f"{RUNTIME_URL}{path}", json=body)
        response.raise_for_status()
        return response.json()


async def _get(path: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(f"{RUNTIME_URL}{path}")
        response.raise_for_status()
        return response.json()


@mcp.tool()
async def analyze_intent(prompt: str, skill: str | None = None) -> str:
    """Detect ambiguities and generate clarifying questions for a user prompt."""
    data = await _post("/v1/analyze", {"prompt": prompt, "skill": skill})
    lines = [
        f"Session ID: {data['session_id']}",
        "",
        "## Ambiguities",
    ]
    for amb in data.get("ambiguities", []):
        lines.append(f"- [{amb['severity']}] **{amb['topic']}**: {amb['description']}")
    lines.append("")
    lines.append("## Clarifying Questions")
