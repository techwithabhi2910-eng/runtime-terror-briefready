"""Abstract analyzer interface allowing seamless swapping between rule-based and future LLM engines."""

from __future__ import annotations

from abc import ABC, abstractmethod
from app.schemas import BriefAnalysisResponse, SourceDocumentMetadata


class BaseRequirementAnalyzer(ABC):
    """Contract that every requirement analyzer engine (rule-based or LLM) must satisfy."""

    engine_id: str
    engine_label: str
    is_llm: bool

    @abstractmethod
    def analyze(
        self,
        brief_text: str,
        *,
        project_name: str | None = None,
        client_name: str | None = None,
        source: SourceDocumentMetadata | None = None,
    ) -> BriefAnalysisResponse:
        """Analyze raw project brief text into structured requirements and questions."""
