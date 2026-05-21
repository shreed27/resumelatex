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
