"""clarify-auth skill handler — enriches auth-specific clarification."""

from intent_runtime.models import Question

QUESTIONS = [
    Question(
        id="clarify-auth-auth_strategy",
        topic="auth_strategy",
        text="Which authentication strategy should be used (OAuth2, JWT, session cookies, SSO)?",
    ),
    Question(
        id="clarify-auth-session_model",
        topic="session_model",
        text="How should sessions be managed (stateless JWT, server-side sessions, refresh tokens)?",
    ),
    Question(
        id="clarify-auth-rbac_requirements",
        topic="rbac_requirements",
        text="What roles and permissions are required (e.g., admin/user, fine-grained RBAC)?",
    ),
    Question(
        id="clarify-auth-scale_assumptions",
        topic="scale_assumptions",
        text="What scale do you expect (users, requests/sec, multi-region)?",
    ),
]

CONSTRAINTS = [
    "no_plaintext_passwords",
    "explicit_session_expiry",
    "enforce_rbac_by_default",
]


def enrich(prompt: str) -> dict:
    lower = prompt.lower()
    matched = any(k in lower for k in ("auth", "login", "session", "rbac", "oauth", "jwt"))
    return {
        "matched": matched,
        "questions": [q.model_dump() for q in QUESTIONS] if matched else [],
        "constraints": CONSTRAINTS if matched else [],
    }
