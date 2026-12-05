"""FastAPI application entry point for BriefReady."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.routers.analysis import get_active_analyzer, get_document_processor, router as analysis_router
from app.schemas import ErrorResponse, HealthResponse


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "BriefReady converts unstructured client project requests into Confirmed, Unclear, "
            "and Missing requirements with prioritized clarification questions."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    from app.services.document_parser import DocumentParseError

    @app.exception_handler(DocumentParseError)
    async def document_parse_exception_handler(
        request: Request, exc: DocumentParseError
    ) -> JSONResponse:
        payload = ErrorResponse(
            error="Document processing failed",
            detail=exc.message,
            code=exc.code,
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        messages: list[str] = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
            msg = err.get("msg", "Invalid input")
            messages.append(f"{loc}: {msg}" if loc else msg)
        payload = ErrorResponse(
            error="Invalid request payload",
            detail="; ".join(messages) or "Validation failed.",
            code="VALIDATION_ERROR",
        )
        return JSONResponse(status_code=422, content=payload.model_dump())

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        payload = ErrorResponse(
            error="Internal server error",
            detail="An unexpected error occurred while analyzing the brief.",
            code="INTERNAL_SERVER_ERROR",
        )
        return JSONResponse(status_code=500, content=payload.model_dump())

    @app.get("/api/health", response_model=HealthResponse, tags=["System"])
    async def health_check() -> HealthResponse:
        analyzer = get_active_analyzer()
        processor = get_document_processor()
        return HealthResponse(
            status="ok",
            service=settings.app_name,
            version=settings.app_version,
            team=settings.team_name,
            active_engine=analyzer.engine_label,
            is_llm=analyzer.is_llm,
            supported_upload_formats=processor.supported_formats,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

    app.include_router(analysis_router)
    return app


app = create_app()
