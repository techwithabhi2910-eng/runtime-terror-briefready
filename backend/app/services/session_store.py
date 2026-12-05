"""Bounded in-memory session store for multi-round brief clarification and blueprints."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
from threading import Lock

from app.schemas import BriefAnalysisResponse, SourceDocumentMetadata


@dataclass
class StoredClarificationRecord:
    """Persisted clarification answer tied to an underlying requirement or gap."""

    question_id: str
    related_item_id: str
    category: str
    question: str
    source: str
    answer: str


@dataclass
class AnalysisSession:
    """State captured for an analyzed brief across clarification rounds and blueprint generation."""

    analysis_id: str
    original_brief_text: str
    project_name: str | None
    client_name: str | None
    source: SourceDocumentMetadata
    latest_analysis: BriefAnalysisResponse
    clarification_round: int = 0
    accumulated_answers: list[StoredClarificationRecord] = field(default_factory=list)


class AnalysisSessionStore:
    """Thread-safe bounded LRU store for active analysis sessions."""

    def __init__(self, max_sessions: int = 200) -> None:
        self._max_sessions = max_sessions
        self._sessions: OrderedDict[str, AnalysisSession] = OrderedDict()
        self._lock = Lock()

    def save(self, session: AnalysisSession) -> None:
        with self._lock:
            if session.analysis_id in self._sessions:
                self._sessions.move_to_end(session.analysis_id)
            self._sessions[session.analysis_id] = session
            while len(self._sessions) > self._max_sessions:
                self._sessions.popitem(last=False)

    def get(self, analysis_id: str) -> AnalysisSession | None:
        with self._lock:
            session = self._sessions.get(analysis_id)
            if session is not None:
                self._sessions.move_to_end(analysis_id)
            return session

    def clear(self) -> None:
        with self._lock:
            self._sessions.clear()


session_store = AnalysisSessionStore()
