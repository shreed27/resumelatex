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
    for i, q in enumerate(data.get("questions", []), 1):
        lines.append(f"{i}. [{q['topic']}] {q['text']}")
    if data.get("skills_matched"):
        lines.append("")
        lines.append(f"Skills matched: {', '.join('/' + s for s in data['skills_matched'])}")
    lines.append("")
    lines.append("Use `clarify_intent` with session_id and answers to continue.")
    return "\n".join(lines)


@mcp.tool()
async def clarify_intent(session_id: str, answers_json: str) -> str:
    """Submit clarifying answers as JSON array of {question_id, value}."""
    answers = json.loads(answers_json)
    data = await _post("/v1/clarify", {"session_id": session_id, "answers": answers})
    lines = [f"Session ID: {data['session_id']}", ""]
    if data.get("ready_for_contract"):
        lines.append("Ready for contract generation.")
        if data.get("draft_contract"):
            lines.append("")
            lines.append("## Draft Contract Preview")
            lines.append(f"Summary: {data['draft_contract']['intent_summary']}")
    if data.get("follow_up_questions"):
        lines.append("## Follow-up Questions")
        for i, q in enumerate(data["follow_up_questions"], 1):
            lines.append(f"{i}. [{q['topic']}] {q['text']}")
    return "\n".join(lines)


@mcp.tool()
