"""Pydantic v2 request and response schemas for BriefReady."""

from __future__ import annotations

import re
from typing import Literal
from pydantic import BaseModel, Field, field_validator

from app.config import settings


ConfidenceLevel = Literal["high", "medium"]
PriorityLevel = Literal["critical", "high", "medium", "low"]
ReadinessStatus = Literal["Ready for Scoping", "Needs Clarification", "Insufficient Detail"]
RequirementKind = Literal["functional", "constraint"]


class AnalyzeBriefRequest(BaseModel):
    """Request payload for analyzing a raw text project brief."""

    project_name: str | None = Field(
        default=None,
        max_length=120,
        description="Optional client or project title.",
    )
    client_name: str | None = Field(
        default=None,
        max_length=120,
        description="Optional client or organization name.",
    )
    brief_text: str = Field(
        ...,
        min_length=settings.min_brief_chars,
        max_length=settings.max_brief_chars,
        description="Unstructured client project request or brief text.",
    )

    @field_validator("project_name", "client_name", mode="before")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("brief_text", mode="before")
    @classmethod
    def validate_brief_text(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("brief_text must be a string.")
        cleaned = value.strip()
        if len(cleaned) < settings.min_brief_chars:
            raise ValueError(
                f"Please provide at least {settings.min_brief_chars} characters of meaningful project brief text."
            )
        words = re.findall(r"[A-Za-z0-9]{2,}", cleaned)
        if len(words) < 3:
            raise ValueError("Please provide at least 3 meaningful words describing the project request.")
        return cleaned


class ConfirmedRequirement(BaseModel):
    """An explicit, actionable requirement or delivery constraint stated in the brief."""

    id: str
    title: str
    description: str
    category: str
    requirement_kind: RequirementKind = "functional"
    evidence: str
    confidence: ConfidenceLevel
    rationale: str


class ExtractedProjectFacts(BaseModel):
    """Concrete quantitative facts and constraints extracted verbatim from the brief."""

    budgets: list[str] = Field(default_factory=list)
    deadlines: list[str] = Field(default_factory=list)
    platforms: list[str] = Field(default_factory=list)
    payment_providers: list[str] = Field(default_factory=list)
    user_volumes: list[str] = Field(default_factory=list)
    tech_stack: list[str] = Field(default_factory=list)


class UnclearRequirement(BaseModel):
    """A requirement mentioned in the brief that lacks concrete engineering detail."""

    id: str
    title: str
    description: str
    category: str
    evidence: str
    ambiguity_reason: str
    impact: PriorityLevel
    clarification_question: str


class MissingRequirement(BaseModel):
    """An essential project discovery area absent or insufficiently covered in the brief."""

    id: str
    title: str
    category: str
    priority: PriorityLevel
    why_it_matters: str
    clarification_question: str


class ClarificationQuestion(BaseModel):
    """Actionable question prioritized for client follow-up."""

    id: str
    question: str
    category: str
    priority: PriorityLevel
    source: Literal["unclear_requirement", "missing_gap"]
    related_item_id: str


class ClarificationAnswerInput(BaseModel):
    """Single stakeholder answer submitted during interactive clarification."""

    question_id: str = Field(..., min_length=2, max_length=32)
    answer: str = Field(..., min_length=2, max_length=2000)

    @field_validator("question_id", "answer", mode="before")
    @classmethod
    def strip_text(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("Value must be a string.")
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Clarification answer must contain at least 2 characters.")
        return cleaned


class ClarifyBriefRequest(BaseModel):
    """Request payload for applying stakeholder clarification answers and re-analyzing."""

    analysis_id: str = Field(..., min_length=4, max_length=64)
    answers: list[ClarificationAnswerInput] = Field(..., min_length=1, max_length=50)
    brief_text: str | None = Field(default=None, max_length=settings.max_brief_chars)
    project_name: str | None = Field(default=None, max_length=120)
    client_name: str | None = Field(default=None, max_length=120)


class ResolvedClarification(BaseModel):
    """Outcome record for an answered clarification question."""

    question_id: str
    related_item_id: str
    category: str
    question: str
    answer: str
    resolution_status: Literal["resolved", "still_unclear"]
    resolution_note: str


RiskType = Literal["conflict", "security_risk", "delivery_risk", "scope_risk", "technical_risk"]
RiskEvidenceType = Literal["brief_evidence", "potential_gap", "conflict_pair"]


class RiskItem(BaseModel):
    """Explainable risk or requirement conflict linked to evidence or explicit gaps."""

    id: str
    title: str
    risk_type: RiskType
    severity: PriorityLevel
    explanation: str
    evidence_type: RiskEvidenceType
    evidence: list[str]
    related_item_ids: list[str] = Field(default_factory=list)
    mitigation: str


class RiskAnalysisRequest(BaseModel):
    """Request payload for standalone risk & conflict detection."""

    analysis_id: str | None = Field(default=None, max_length=64)
    project_name: str | None = Field(default=None, max_length=120)
    brief_text: str | None = Field(default=None, max_length=settings.max_brief_chars)


class RiskAnalysisResponse(BaseModel):
    """Standalone response for explainable risk & conflict detection."""

    analysis_id: str
    project_name: str
    risk_count: int = Field(..., ge=0)
    risks: list[RiskItem]


class BlueprintArchitectureLayer(BaseModel):
    """Recommended stack layer clearly labeled as client-confirmed or assumed."""

    layer: str
    recommendation: str
    source_status: Literal["confirmed_by_client", "assumption"]
    rationale: str


class BlueprintFeature(BaseModel):
    """Feature item mapped from confirmed functional scope or pending clarification items."""

    source_id: str
    title: str
    category: str
    original_text: str | None = None
    priority: Literal["mvp_core", "pending_clarification"]


class BlueprintConstraint(BaseModel):
    """Delivery, timeline, budget, or operational constraint separated from functional features."""

    source_id: str
    category: str
    constraint_type: Literal["timeline", "budget", "platform", "scale", "security", "general"]
    text: str


class BlueprintEntity(BaseModel):
    """Core domain data entity derived from analyzed brief requirements (never treated as client-confirmed)."""

    name: str
    purpose: str
    key_fields: list[str]
    source_status: Literal["suggested_from_brief", "assumption"]


class BlueprintEndpoint(BaseModel):
    """REST API endpoint mapped from confirmed requirements or clearly labeled as suggested/assumed."""

    method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
    path: str
    summary: str
    source_status: Literal["confirmed_from_requirements", "suggested_extension", "assumption"]
    linked_requirement_ids: list[str] = Field(default_factory=list)


class BlueprintPhase(BaseModel):
    """Phased delivery milestone separating engineering stages, linked requirements, and dependencies."""

    phase: str
    stage: str
    focus: str
    deliverables: list[str]
    linked_requirement_ids: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    unresolved_decisions: list[str] = Field(default_factory=list)


class BlueprintAssumption(BaseModel):
    """Explicit assumption documented wherever client input was missing or unclear."""

    id: str
    category: str
    assumption: str
    reason: str


class BlueprintRequest(BaseModel):
    """Request payload for generating an automated project blueprint."""

    analysis_id: str | None = Field(default=None, max_length=64)
    brief_text: str | None = Field(default=None, max_length=settings.max_brief_chars)
    project_name: str | None = Field(default=None, max_length=120)
    client_name: str | None = Field(default=None, max_length=120)


class ProjectBlueprintResponse(BaseModel):
    """Structured technical blueprint synthesized from actual brief analysis."""

    blueprint_id: str
    based_on_analysis_id: str
    project_name: str
    client_name: str | None = None
    generated_at: str
    readiness_score: int = Field(..., ge=0, le=100)
    readiness_status: ReadinessStatus
    executive_summary: str
    architecture: list[BlueprintArchitectureLayer]
    in_scope_features: list[BlueprintFeature]
    delivery_constraints: list[BlueprintConstraint] = Field(default_factory=list)
    extracted_facts: ExtractedProjectFacts = Field(default_factory=ExtractedProjectFacts)
    pending_clarification_items: list[BlueprintFeature]
    data_entities: list[BlueprintEntity]
    suggested_endpoints: list[BlueprintEndpoint]
    delivery_roadmap: list[BlueprintPhase]
    explicit_assumptions: list[BlueprintAssumption]
    blueprint_markdown: str


class AnalysisSummary(BaseModel):
    """High-level summary metrics and readiness assessment."""

    readiness_score: int = Field(..., ge=0, le=100)
    readiness_status: ReadinessStatus
    score_explanation: str
    confirmed_count: int = Field(..., ge=0)
    unclear_count: int = Field(..., ge=0)
    missing_count: int = Field(..., ge=0)
    question_count: int = Field(..., ge=0)
    risk_count: int = Field(default=0, ge=0)
    word_count: int = Field(..., ge=0)
    clause_count: int = Field(..., ge=0)
    detected_domains: list[str]
    covered_dimensions: list[str]
    extracted_facts: ExtractedProjectFacts = Field(default_factory=ExtractedProjectFacts)


class EngineMetadata(BaseModel):
    """Honest disclosure of which analysis engine produced the output."""

    engine_id: str
    engine_label: str
    is_llm: bool
    llm_ready_interface: bool
    note: str
    analysis_time_ms: float = Field(..., ge=0)


class SourceDocumentMetadata(BaseModel):
    """Metadata describing the analyzed text or uploaded file."""

    source_type: Literal["text", "file"]
    filename: str | None = None
    file_format: str | None = None
    character_count: int = Field(..., ge=0)


class BriefAnalysisResponse(BaseModel):
    """Complete structured requirement analysis response."""

    analysis_id: str
    project_name: str
    client_name: str | None = None
    analyzed_at: str
    clarification_round: int = Field(default=0, ge=0)
    score_delta_from_previous: int | None = None
    summary: AnalysisSummary
    confirmed_requirements: list[ConfirmedRequirement]
    unclear_requirements: list[UnclearRequirement]
    missing_requirements: list[MissingRequirement]
    clarification_questions: list[ClarificationQuestion]
    resolved_clarifications: list[ResolvedClarification] = Field(default_factory=list)
    risks: list[RiskItem] = Field(default_factory=list)
    engine: EngineMetadata
    source: SourceDocumentMetadata


class SampleBrief(BaseModel):
    """Prebuilt realistic client brief for instant demo and testing."""

    id: str
    title: str
    client_name: str
    tag: str
    description: str
    brief_text: str


class HealthResponse(BaseModel):
    """Health check response for frontend connection verification."""

    status: Literal["ok"]
    service: str
    version: str
    team: str
    active_engine: str
    is_llm: bool
    supported_upload_formats: list[str]
    timestamp: str


class ErrorResponse(BaseModel):
    """Consistent error envelope returned on validation or processing failures."""

    error: str
    detail: str
    code: str
