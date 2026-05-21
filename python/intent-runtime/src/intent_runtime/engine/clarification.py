"""LangGraph-based clarification engine with mock and LLM backends."""

from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, datetime
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from intent_runtime.config import settings
from intent_runtime.models import (
    Ambiguity,
    AssumptionResolved,
    Confidence,
    Constraint,
    ConstraintType,
    IntentContract,
    Question,
)
from intent_runtime.skills import SkillLoader, SkillManifest


class SessionState(TypedDict, total=False):
    session_id: str
    prompt: str
    skill: str | None
    ambiguities: list[dict]
    questions: list[dict]
    answers: list[dict]
    skills_matched: list[str]
    assumptions_resolved: list[dict]
    constraints: list[dict]
    open_questions: list[str]
    ready_for_contract: bool


AUTH_AMBIGUITIES = [
    Ambiguity(
        topic="auth_strategy",
        description="Authentication mechanism not specified (OAuth2, JWT, sessions, SSO)",
        severity="high",
    ),
    Ambiguity(
        topic="rbac_requirements",
        description="Role-based access control requirements unclear",
        severity="high",
    ),
    Ambiguity(
        topic="session_model",
        description="Session handling and token lifecycle undefined",
        severity="medium",
    ),
    Ambiguity(
        topic="scale_assumptions",
        description="Scalability targets and deployment constraints missing",
        severity="medium",
    ),
]

GENERIC_PATTERNS: list[tuple[re.Pattern[str], Ambiguity]] = [
    (
        re.compile(r"\b(scalable|scale|production|enterprise)\b", re.I),
        Ambiguity(
            topic="scale_assumptions",
            description="Scalability and production requirements not defined",
            severity="medium",
        ),
    ),
    (
        re.compile(r"\b(secure|security|safe|auth)\b", re.I),
        Ambiguity(
            topic="security_requirements",
            description="Security constraints and compliance needs unspecified",
            severity="high",
        ),
    ),
    (
        re.compile(r"\b(fast|performance|latency|optimize)\b", re.I),
        Ambiguity(
            topic="performance_targets",
            description="Performance targets and SLAs not specified",
            severity="medium",
        ),
    ),
    (
        re.compile(r"\b(simple|basic|minimal)\b", re.I),
        Ambiguity(
            topic="scope_boundaries",
            description="Scope boundaries unclear — what is explicitly out of scope?",
            severity="low",
        ),
    ),
]


class ClarificationEngine:
    def __init__(self) -> None:
        self.skill_loader = SkillLoader()
        self._graph = self._build_graph()

    def analyze(self, prompt: str, skill: str | None = None) -> SessionState:
        state: SessionState = {
            "session_id": str(uuid.uuid4()),
            "prompt": prompt,
            "skill": skill,
            "answers": [],
            "skills_matched": [],
            "assumptions_resolved": [],
            "constraints": [],
            "open_questions": [],
            "ready_for_contract": False,
        }
        return self._graph.invoke(state)

    def clarify(self, state: SessionState, answers: list[dict]) -> SessionState:
        state = dict(state)
        existing = {a["question_id"]: a for a in state.get("answers", [])}
        for answer in answers:
            existing[answer["question_id"]] = answer
        state["answers"] = list(existing.values())
        return self._graph.invoke(state)

    def finalize_contract(self, state: SessionState) -> IntentContract:
        contract_data = self._generate_contract(state)
        return IntentContract.model_validate(contract_data)

    def _build_graph(self):
        graph = StateGraph(SessionState)
        graph.add_node("detect", self._detect_node)
        graph.add_node("question", self._question_node)
        graph.add_node("resolve", self._resolve_node)
        graph.set_entry_point("detect")
        graph.add_edge("detect", "question")
        graph.add_conditional_edges(
            "question",
            self._route_after_questions,
            {"resolve": "resolve", "end": END},
        )
        graph.add_edge("resolve", END)
        return graph.compile()

    def _route_after_questions(self, state: SessionState) -> str:
        if state.get("answers") or state.get("ready_for_contract"):
            return "resolve"
        return "end"

    def _detect_node(self, state: SessionState) -> SessionState:
        prompt = state["prompt"]
        matched = self.skill_loader.match_skills(prompt, state.get("skill"))
        state["skills_matched"] = [s.name for s in matched]

        ambiguities: list[Ambiguity] = []
        if any(s.name == "clarify-auth" for s in matched) or re.search(
            r"\b(auth|login|session|rbac|oauth)\b", prompt, re.I
        ):
            ambiguities.extend(AUTH_AMBIGUITIES)
        else:
            seen: set[str] = set()
            for pattern, ambiguity in GENERIC_PATTERNS:
                if pattern.search(prompt) and ambiguity.topic not in seen:
                    ambiguities.append(ambiguity)
                    seen.add(ambiguity.topic)

        if not ambiguities:
            ambiguities.append(
                Ambiguity(
                    topic="requirements",
                    description="Requirements are underspecified for safe agent execution",
                    severity="medium",
                )
            )

        llm_ambiguities = self._llm_analyze(prompt, matched)
        if llm_ambiguities:
            existing_topics = {a.topic for a in ambiguities}
            for item in llm_ambiguities:
                if item["topic"] not in existing_topics:
                    ambiguities.append(Ambiguity(**item))

        state["ambiguities"] = [a.model_dump() for a in ambiguities[: settings.max_questions]]
        return state

    def _question_node(self, state: SessionState) -> SessionState:
        if state.get("answers"):
            state["ready_for_contract"] = True
            state["questions"] = []
            return state

        prompt = state["prompt"]
        matched = self.skill_loader.match_skills(prompt, state.get("skill"))
        questions: list[Question] = []

        for skill in matched:
            questions.extend(skill.to_questions())

        if not questions:
            for amb in state.get("ambiguities", []):
