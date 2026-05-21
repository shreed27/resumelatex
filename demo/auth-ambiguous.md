# IntentOS Demo: Ambiguous Auth Prompt

## The Problem (Without IntentOS)

**Prompt:** "Build me a scalable auth system."

A coding agent might assume:
- JWT tokens (when you wanted OAuth2 + sessions)
- Basic admin/user roles (when you need fine-grained RBAC)
- No session expiry policy
- Single-region deployment

Result: wrong architecture, security gaps, rework.

## The Solution (With IntentOS)

### Step 1 — Analyze

```bash
intent analyze "Build me a scalable auth system"
```

IntentOS detects:
- Auth strategy unspecified (high)
- RBAC requirements unclear (high)
- Session handling undefined (medium)
- Scalability assumptions missing (medium)

Skill matched: `/clarify-auth`

### Step 2 — Clarify

```bash
intent contract "Build me a scalable auth system"
```

Answer the questions:
1. **auth_strategy** → OAuth2 + session cookies
2. **session_model** → Server-side sessions with refresh tokens
3. **rbac_requirements** → Admin, user, and read-only roles
4. **scale_assumptions** → 100k users, 1k req/s, single region initially

### Step 3 — Intent Contract

IntentOS generates a structured contract with:
- Resolved assumptions
- Security constraints (no plaintext passwords, explicit session expiry)
- Alignment score

See [auth-contract.example.json](./auth-contract.example.json) for the output.

### Step 4 — Agent Execution

Pass the intent contract to your coding agent. The agent executes with explicit constraints instead of guessing.

## Cursor Demo (MCP)

1. Start runtime: `make dev`
2. Enable IntentOS MCP in Cursor (`.cursor/mcp.json`)
3. Ask Cursor to use `analyze_intent` on: "Build me a scalable auth system"
4. Answer via `clarify_intent`
5. Generate contract with `generate_intent_contract`

## Hackathon Pitch (60 seconds)

> Agents are fast but misaligned — one vague word breaks the build.
> IntentOS is the alignment layer between humans and AI agents.
> We detect ambiguity, ask smart questions, and produce intent contracts.
> Skills like `/clarify-auth` make agents safer and reusable.
> We're building the npm for AI agent skills.
