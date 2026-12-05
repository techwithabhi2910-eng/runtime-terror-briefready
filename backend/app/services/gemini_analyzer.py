"""Future Gemini LLM adapter stub.

This module intentionally does NOT make paid or external API calls in the free MVP.
It implements BaseRequirementAnalyzer to verify modular plug-in compatibility for future integration.
"""

from __future__ import annotations

from app.schemas import BriefAnalysisResponse, SourceDocumentMetadata
from app.services.analyzer_base import BaseRequirementAnalyzer


class GeminiRequirementAnalyzer(BaseRequirementAnalyzer):
    """Planned adapter for Google Gemini API requirement analysis (not active in free MVP)."""

    engine_id = "gemini_planned"
    engine_label = "Gemini LLM Analyzer (Planned)"
    is_llm = True

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key

    def is_configured(self) -> bool:
        return bool(self.api_key and self.api_key.strip())

    def analyze(
        self,
        brief_text: str,
        *,
        project_name: str | None = None,
        client_name: str | None = None,
        source: SourceDocumentMetadata | None = None,
    ) -> BriefAnalysisResponse:
        raise NotImplementedError(
            "Gemini integration is a planned future upgrade and is intentionally disabled in the free rule-based MVP."
        )
