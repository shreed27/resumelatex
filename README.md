# IntentOS

**IntentOS is a skill runtime and marketplace for autonomous AI agents.**

As AI coding agents become more powerful, they still struggle to understand vague human intent. A small misunderstanding in prompts can lead to wrong code generation, unsafe execution, context drift, and broken workflows.

IntentOS solves this by acting as an **alignment layer** between humans and AI agents.

Instead of directly executing prompts, IntentOS:

- Detects ambiguity and hidden assumptions
- Asks intelligent clarifying questions
- Converts prompts into structured **intent contracts**
- Maintains constraints and alignment during execution
- Allows reusable **skills** to dynamically enhance agent behavior

> We are not building another AI agent. We are building the missing alignment and skill infrastructure layer for the future Agentic AI ecosystem.

## Quick Start

### Prerequisites

- [Rust](https://rustup.rs/) (for CLI)
- [uv](https://docs.astral.sh/uv/) (for Python runtime)
- Optional: OpenAI or Gemini API key for LLM-powered analysis

### 1. Install dependencies

```bash
uv sync
cargo build -p intent-cli
chmod +x scripts/dev.sh
cp .env.example .env
```

### 2. Start the runtime

```bash
make dev
# Runtime at http://127.0.0.1:8787
```

### 3. Analyze a prompt (CLI)

```bash
cargo run -p intent-cli -- analyze "Build me a scalable auth system"
```

### 4. Full clarification loop

```bash
cargo run -p intent-cli -- contract "Build me a scalable auth system"
```

### 5. Use with Cursor (MCP)

IntentOS MCP is configured in [`.cursor/mcp.json`](.cursor/mcp.json). With the runtime running:

- `analyze_intent` — detect ambiguities
- `clarify_intent` — submit answers
- `generate_intent_contract` — get structured contract
- `list_skills` / `run_skill` — skill marketplace preview

## Architecture

```
User Prompt
  → IntentOS Runtime (FastAPI + LangGraph)
  → Ambiguity & Constraint Detection
  → Clarification Engine
  → Intent Contract Generation
  → AI Agent Execution
  → Runtime Monitoring & Alignment Tracking
```

| Component | Tech | Purpose |
|-----------|------|---------|
| Runtime Engine | Python + FastAPI + LangGraph | Clarification workflows, API |
| Core Types | Rust (`intent-core`) | Schema validation, skill manifests |
| CLI | Rust (`intent-cli`) | Terminal-first developer experience |
| MCP Server | Python (`intent-mcp`) | Cursor / agent integration |
| Storage | SQLite | Sessions and contracts (v0) |

## Intent Contract

The hero artifact of IntentOS. Example output for an auth prompt:

```json
{
  "original_prompt": "Build me a scalable auth system",
  "intent_summary": "OAuth2 auth with RBAC and session constraints",
  "assumptions_resolved": [
    { "topic": "auth_strategy", "value": "OAuth2 + session cookies", "confidence": "confirmed" }
  ],
  "constraints": [
    { "type": "security", "rule": "No plaintext passwords", "enforce": true }
  ],
  "skills_applied": ["clarify-auth"]
}
```

Schema: [`schemas/intent-contract.v1.json`](schemas/intent-contract.v1.json)

## Bundled Skills

| Skill | Description |
|-------|-------------|
| `/clarify-auth` | Auth ambiguity detection, security constraints |

Install format (local v0): skills live in [`python/skills/`](python/skills/) with a `skill.yaml` manifest.

Future marketplace registry mock: [`demo/marketplace-registry.mock.json`](demo/marketplace-registry.mock.json)

## Demo Script

See [`demo/auth-ambiguous.md`](demo/auth-ambiguous.md) for the full hackathon demo walkthrough.

**Before IntentOS:** Agent guesses JWT, basic roles, no expiry policy.

**After IntentOS:** 4 ambiguities surfaced → 4 answers → structured contract → constrained execution.

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `INTENTOS_LLM_PROVIDER` | `mock` | `mock`, `openai`, or `gemini` |
| `INTENTOS_OPENAI_API_KEY` | — | OpenAI API key |
| `INTENTOS_GOOGLE_API_KEY` | — | Gemini API key |
| `INTENTOS_PORT` | `8787` | Runtime port |
| `INTENTOS_SKILLS_DIR` | `python/skills` | Skills directory |

## Development

```bash
make dev      # Start runtime
make test     # Rust + Python tests
make lint     # Clippy + ruff
make build-cli
```

## Hackathon Pitch

1. **Problem:** Agents are fast but misaligned — one vague word breaks the build.
2. **Insight:** The missing layer isn't smarter agents; it's intent alignment infrastructure.
3. **Demo:** Ambiguous auth prompt → contract → constrained execution.
4. **Moat:** Skill marketplace + cross-agent MCP standard.
5. **Path:** Open-source runtime → skill registry → hosted alignment API.

## License

MIT — see [LICENSE](LICENSE)

## Author

[shreed27](https://github.com/shreed27) — iamshreedshrivastava@gmail.com

Repository: [github.com/shreed27/Intent.OS](https://github.com/shreed27/Intent.OS)
