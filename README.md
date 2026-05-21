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
