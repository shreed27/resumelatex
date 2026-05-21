"""IntentOS FastAPI application."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from intent_runtime.config import settings
from intent_runtime.engine.clarification import ClarificationEngine
from intent_runtime.models import (
    Ambiguity,
    AnalyzeRequest,
    AnalyzeResponse,
    ClarifyRequest,
    ClarifyResponse,
    ContractRequest,
    ContractResponse,
    IntentContract,
    Question,
    SkillInfo,
    SkillRunRequest,
    SkillRunResponse,
    SkillsListResponse,
)
from intent_runtime.skills import SkillLoader
from intent_runtime.storage import Storage

storage = Storage()
engine = ClarificationEngine()
skill_loader = SkillLoader()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await storage.init()
    yield


app = FastAPI(
    title="IntentOS Runtime",
    description=(
        "Alignment layer for AI agents — ambiguity detection, clarification, contracts"
    ),
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "intent-runtime"}


@app.post("/v1/analyze", response_model=AnalyzeResponse)
async def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    state = engine.analyze(request.prompt, request.skill)
    await storage.save_session(
        state["session_id"],
        request.prompt,
        request.skill,
        state,
    )
    return AnalyzeResponse(
        session_id=state["session_id"],
        ambiguities=[Ambiguity(**a) for a in state.get("ambiguities", [])],
        questions=[Question(**q) for q in state.get("questions", [])],
        skills_matched=state.get("skills_matched", []),
    )


@app.post("/v1/clarify", response_model=ClarifyResponse)
async def clarify(request: ClarifyRequest) -> ClarifyResponse:
    session = await storage.get_session(request.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    state = session["state"]
    answers = [a.model_dump() for a in request.answers]
    updated = engine.clarify(state, answers)
    await storage.save_session(
        request.session_id,
        session["prompt"],
        session["skill"],
        updated,
    )

    draft: IntentContract | None = None
    if updated.get("ready_for_contract"):
        draft = engine.finalize_contract(updated)

    return ClarifyResponse(
        session_id=request.session_id,
        follow_up_questions=[Question(**q) for q in updated.get("questions", [])],
        draft_contract=draft,
        ready_for_contract=updated.get("ready_for_contract", False),
    )


@app.post("/v1/contract", response_model=ContractResponse)
async def create_contract(request: ContractRequest) -> ContractResponse:
    session = await storage.get_session(request.session_id)
