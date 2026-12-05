"""REST endpoints for requirement analysis, interactive clarification, and sample briefs."""

from __future__ import annotations

import re

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse

from app.config import settings
from app.schemas import (
    AnalyzeBriefRequest,
    BlueprintRequest,
    BriefAnalysisResponse,
    ClarifyBriefRequest,
    ErrorResponse,
    ProjectBlueprintResponse,
    RiskAnalysisRequest,
    RiskAnalysisResponse,
    SampleBrief,
    SourceDocumentMetadata,
)
from app.services.analyzer_base import BaseRequirementAnalyzer
from app.services.blueprint_generator import generate_project_blueprint
from app.services.document_parser import DocumentParseError, DocumentProcessor
from app.services.gemini_analyzer import GeminiRequirementAnalyzer
from app.services.rule_based_analyzer import (
    RuleBasedRequirementAnalyzer,
    get_sample_briefs,
)
from app.services.session_store import (
    AnalysisSession,
    StoredClarificationRecord,
    session_store,
)

router = APIRouter(prefix="/api", tags=["Analysis"])


def create_analyzer(
    engine_name: str | None = None,
    gemini_api_key: str | None = None,
) -> BaseRequirementAnalyzer:
    """Instantiate the configured requirement analyzer engine."""
    selected = (engine_name or settings.active_engine).strip().lower()
    if selected in {"rule_based", "rule-based", "rule_based_v1"}:
        return RuleBasedRequirementAnalyzer()
    if selected in {"gemini", "gemini_planned"}:
        return GeminiRequirementAnalyzer(api_key=gemini_api_key or settings.gemini_api_key)
    raise ValueError(
        f"Unsupported BRIEFREADY_ENGINE '{selected}'. Expected 'rule_based' or 'gemini'."
    )


_analyzer: BaseRequirementAnalyzer = create_analyzer()
_doc_processor = DocumentProcessor(
    max_bytes=settings.max_upload_bytes,
    min_chars=settings.min_brief_chars,
)


def _has_meaningful_brief_text(text: str | None) -> bool:
    """Verify optional fallback brief_text meets configured length and word minimums."""
    if not text:
        return False
    cleaned = text.strip()
    if len(cleaned) < settings.min_brief_chars:
        return False
    return len(re.findall(r"[A-Za-z0-9]{2,}", cleaned)) >= 3


def get_document_processor() -> DocumentProcessor:
    return _doc_processor


def get_active_analyzer() -> BaseRequirementAnalyzer:
    return _analyzer


@router.get("/samples", response_model=list[SampleBrief])
async def list_sample_briefs() -> list[SampleBrief]:
    """Return realistic client project briefs for testing and live demos."""
    return [SampleBrief(**item) for item in get_sample_briefs()]


@router.post("/analyze", response_model=BriefAnalysisResponse)
async def analyze_text_brief(payload: AnalyzeBriefRequest) -> BriefAnalysisResponse:
    """Analyze an unstructured client brief submitted as JSON text."""
    source = SourceDocumentMetadata(
        source_type="text",
        filename=None,
        file_format="plain/text",
        character_count=len(payload.brief_text),
    )
    result = _analyzer.analyze(
        payload.brief_text,
        project_name=payload.project_name,
        client_name=payload.client_name,
        source=source,
    )
    session_store.save(
        AnalysisSession(
            analysis_id=result.analysis_id,
            original_brief_text=payload.brief_text,
            project_name=payload.project_name,
            client_name=payload.client_name,
            source=source,
            latest_analysis=result,
        )
    )
    return result


@router.post("/analyze-file", response_model=BriefAnalysisResponse)
async def analyze_uploaded_file(
    file: UploadFile = File(...),
    project_name: str | None = Form(default=None),
    client_name: str | None = Form(default=None),
) -> BriefAnalysisResponse:
    """Extract text from an uploaded brief document (.txt, .md, .csv, .json) and analyze it."""
    max_read = settings.max_upload_bytes + 1
    chunks: list[bytes] = []
    total_read = 0
    while total_read < max_read:
        chunk = await file.read(min(65536, max_read - total_read))
        if not chunk:
            break
        chunks.append(chunk)
        total_read += len(chunk)
    raw_bytes = b"".join(chunks)

    parsed = _doc_processor.process_bytes(file.filename, raw_bytes)

    if len(parsed.extracted_text) > settings.max_brief_chars:
        raise DocumentParseError(
            f"Extracted document text ({len(parsed.extracted_text)} chars) exceeds the {settings.max_brief_chars} character limit.",
            code="TEXT_TOO_LONG",
            status_code=413,
        )

    cleaned_project = project_name.strip() if project_name and project_name.strip() else None
    cleaned_client = client_name.strip() if client_name and client_name.strip() else None

    source = SourceDocumentMetadata(
        source_type="file",
        filename=parsed.filename,
        file_format=parsed.file_format,
        character_count=len(parsed.extracted_text),
    )
    result = _analyzer.analyze(
        parsed.extracted_text,
        project_name=cleaned_project,
        client_name=cleaned_client,
        source=source,
    )
    session_store.save(
        AnalysisSession(
            analysis_id=result.analysis_id,
            original_brief_text=parsed.extracted_text,
            project_name=cleaned_project,
            client_name=cleaned_client,
            source=source,
            latest_analysis=result,
        )
    )
    return result


@router.post("/clarify", response_model=BriefAnalysisResponse)
async def clarify_requirements(payload: ClarifyBriefRequest) -> BriefAnalysisResponse | JSONResponse:
    """Apply stakeholder answers to open clarification questions and re-analyze the brief."""
    session = session_store.get(payload.analysis_id)

    if session is None:
        if _has_meaningful_brief_text(payload.brief_text):
            fallback_source = SourceDocumentMetadata(
                source_type="text",
                filename=None,
                file_format="plain/text",
                character_count=len(payload.brief_text.strip()),
            )
            base_result = _analyzer.analyze(
                payload.brief_text.strip(),
                project_name=payload.project_name,
                client_name=payload.client_name,
                source=fallback_source,
                analysis_id_override=payload.analysis_id,
            )
            session = AnalysisSession(
                analysis_id=payload.analysis_id,
                original_brief_text=payload.brief_text.strip(),
                project_name=payload.project_name,
                client_name=payload.client_name,
                source=fallback_source,
                latest_analysis=base_result,
            )
        else:
            err = ErrorResponse(
                error="Analysis session not found",
                detail=f"Analysis ID '{payload.analysis_id}' was not found. Please re-run analysis first.",
                code="SESSION_NOT_FOUND",
            )
            return JSONResponse(status_code=404, content=err.model_dump())

    question_map = {q.id: q for q in session.latest_analysis.clarification_questions}
    matched_records: list[StoredClarificationRecord] = []
    unknown_ids: list[str] = []

    for item in payload.answers:
        q = question_map.get(item.question_id)
        if q is None:
            unknown_ids.append(item.question_id)
            continue
        matched_records.append(
            StoredClarificationRecord(
                question_id=q.id,
                related_item_id=q.related_item_id,
                category=q.category,
                question=q.question,
                source=q.source,
                answer=item.answer,
            )
        )

    if unknown_ids:
        err = ErrorResponse(
            error="Invalid clarification question ID",
            detail=f"Question ID(s) not found in current open questions: {', '.join(unknown_ids)}.",
            code="INVALID_QUESTION_ID",
        )
        return JSONResponse(status_code=422, content=err.model_dump())

    merged_by_question: dict[str, StoredClarificationRecord] = {
        rec.question.strip().lower(): rec for rec in session.accumulated_answers
    }
    for rec in matched_records:
        merged_by_question[rec.question.strip().lower()] = rec

    merged_answers = list(merged_by_question.values())
    next_round = session.clarification_round + 1
    previous_score = session.latest_analysis.summary.readiness_score

    updated = _analyzer.analyze(
        session.original_brief_text,
        project_name=session.project_name,
        client_name=session.client_name,
        source=session.source,
        clarifications=merged_answers,
        clarification_round=next_round,
        previous_score=previous_score,
        analysis_id_override=session.analysis_id,
    )

    session.clarification_round = next_round
    session.accumulated_answers = merged_answers
    session.latest_analysis = updated
    session_store.save(session)
    return updated


@router.post("/risks", response_model=RiskAnalysisResponse)
async def detect_project_risks(payload: RiskAnalysisRequest) -> RiskAnalysisResponse | JSONResponse:
    """Return explainable risks and conflicts for an existing analysis session or raw brief text."""
    if payload.analysis_id:
        session = session_store.get(payload.analysis_id)
        if session is not None:
            latest = session.latest_analysis
            return RiskAnalysisResponse(
                analysis_id=latest.analysis_id,
                project_name=latest.project_name,
                risk_count=len(latest.risks),
                risks=latest.risks,
            )

    if _has_meaningful_brief_text(payload.brief_text):
        result = _analyzer.analyze(
            payload.brief_text.strip(),
            project_name=payload.project_name,
        )
        return RiskAnalysisResponse(
            analysis_id=result.analysis_id,
            project_name=result.project_name,
            risk_count=len(result.risks),
            risks=result.risks,
        )

    err = ErrorResponse(
        error="Risk analysis input required",
        detail=f"Provide a valid analysis_id or at least {settings.min_brief_chars} characters of brief_text.",
        code="RISK_INPUT_REQUIRED",
    )
    return JSONResponse(status_code=422, content=err.model_dump())


@router.post("/blueprint", response_model=ProjectBlueprintResponse)
async def create_project_blueprint(payload: BlueprintRequest) -> ProjectBlueprintResponse | JSONResponse:
    """Generate a structured engineering blueprint from an analyzed session or raw brief text."""
    if payload.analysis_id:
        session = session_store.get(payload.analysis_id)
        if session is not None:
            return generate_project_blueprint(
                analysis=session.latest_analysis,
                original_brief_text=session.original_brief_text,
            )

    if _has_meaningful_brief_text(payload.brief_text):
        cleaned = payload.brief_text.strip()
        source = SourceDocumentMetadata(
            source_type="text",
            filename=None,
            file_format="plain/text",
            character_count=len(cleaned),
        )
        analysis = _analyzer.analyze(
            cleaned,
            project_name=payload.project_name,
            client_name=payload.client_name,
            source=source,
        )
        return generate_project_blueprint(
            analysis=analysis,
            original_brief_text=cleaned,
        )

    err = ErrorResponse(
        error="Blueprint input required",
        detail=f"Provide an active analysis_id or at least {settings.min_brief_chars} characters of brief_text.",
        code="BLUEPRINT_INPUT_REQUIRED",
    )
    return JSONResponse(status_code=422, content=err.model_dump())
