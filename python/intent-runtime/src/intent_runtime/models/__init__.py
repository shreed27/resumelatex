from enum import StrEnum

from pydantic import BaseModel, Field


class Confidence(StrEnum):
    CONFIRMED = "confirmed"
    INFERRED = "inferred"
    DEFAULT = "default"


class ConstraintType(StrEnum):
    SECURITY = "security"
    ARCHITECTURE = "architecture"
    PERFORMANCE = "performance"
    COMPLIANCE = "compliance"
    BEHAVIOR = "behavior"


class AssumptionResolved(BaseModel):
    topic: str
    value: str
    confidence: Confidence


class Constraint(BaseModel):
    type: ConstraintType
    rule: str
    enforce: bool = True


class IntentContract(BaseModel):
    id: str
    original_prompt: str
    intent_summary: str
    assumptions_resolved: list[AssumptionResolved] = Field(default_factory=list)
    constraints: list[Constraint] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    skills_applied: list[str] = Field(default_factory=list)
    created_at: str
    alignment_score: float | None = None


class Ambiguity(BaseModel):
    topic: str
    description: str
    severity: str = "medium"


class Question(BaseModel):
    id: str
    text: str
    topic: str


class AnalyzeRequest(BaseModel):
    prompt: str
    skill: str | None = None


class AnalyzeResponse(BaseModel):
    session_id: str
    ambiguities: list[Ambiguity]
    questions: list[Question]
    skills_matched: list[str] = Field(default_factory=list)


class Answer(BaseModel):
    question_id: str
    value: str


class ClarifyRequest(BaseModel):
    session_id: str
    answers: list[Answer]


class ClarifyResponse(BaseModel):
    session_id: str
    follow_up_questions: list[Question] = Field(default_factory=list)
    draft_contract: IntentContract | None = None
    ready_for_contract: bool = False


class ContractRequest(BaseModel):
    session_id: str


class ContractResponse(BaseModel):
    contract: IntentContract
    alignment_score: float


class SkillInfo(BaseModel):
    name: str
    description: str
    version: str


class SkillsListResponse(BaseModel):
    skills: list[SkillInfo]


class SkillRunRequest(BaseModel):
    prompt: str


class SkillRunResponse(BaseModel):
    skill: str
    questions: list[Question]
    constraints: list[str]
    matched: bool
