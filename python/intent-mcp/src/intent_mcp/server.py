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
async def generate_intent_contract(session_id: str) -> str:
    """Generate a finalized structured intent contract from a clarified session."""
    data = await _post("/v1/contract", {"session_id": session_id})
    contract = data["contract"]
    lines = [
        "# Intent Contract",
        "",
        f"**Alignment Score:** {data['alignment_score']:.0%}",
        "",
        f"## Summary\n{contract['intent_summary']}",
        "",
        "## Original Prompt",
        f"> {contract['original_prompt']}",
        "",
        "## Resolved Assumptions",
    ]
    for a in contract.get("assumptions_resolved", []):
        lines.append(f"- **{a['topic']}**: {a['value']} ({a['confidence']})")
    lines.append("")
    lines.append("## Constraints")
    for c in contract.get("constraints", []):
        enforce = "enforce" if c["enforce"] else "advisory"
        lines.append(f"- [{c['type']}] {c['rule']} ({enforce})")
    if contract.get("skills_applied"):
        lines.append("")
        lines.append(f"Skills: {', '.join('/' + s for s in contract['skills_applied'])}")
    lines.append("")
    lines.append("```json")
    lines.append(json.dumps(contract, indent=2))
    lines.append("```")
    return "\n".join(lines)


@mcp.tool()
async def list_skills() -> str:
    """List installed IntentOS skills."""
    data = await _get("/v1/skills")
    lines = ["# Installed Skills", ""]
    for skill in data.get("skills", []):
        lines.append(f"- **/{skill['name']}** v{skill['version']} — {skill['description']}")
    return "\n".join(lines)


@mcp.tool()
async def run_skill(name: str, prompt: str) -> str:
    """Run a named skill against a prompt to get domain-specific questions and constraints."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{RUNTIME_URL}/v1/skills/{name}/run",
            json={"prompt": prompt},
        )
        response.raise_for_status()
        data = response.json()

    lines = [
        f"# Skill: /{data['skill']}",
        f"Matched: {'yes' if data['matched'] else 'no'}",
        "",
    ]
    if data.get("constraints"):
        lines.append("## Constraints")
        for c in data["constraints"]:
            lines.append(f"- {c}")
        lines.append("")
    if data.get("questions"):
        lines.append("## Questions")
        for q in data["questions"]:
            lines.append(f"- [{q['topic']}] {q['text']}")
    return "\n".join(lines)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
