"""Application configuration for the BriefReady FastAPI backend."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from environment variables with safe defaults."""

    app_name: str = "BriefReady API"
    app_version: str = "0.2.0"
    team_name: str = "Runtime Terror"
    cors_origins: list[str] = field(
        default_factory=lambda: _split_csv(
            os.getenv(
                "BRIEFREADY_CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173,https://runtime-terror-briefready.vercel.app",
            )
        )
    )
    max_brief_chars: int = int(os.getenv("BRIEFREADY_MAX_BRIEF_CHARS", "30000"))
    min_brief_chars: int = int(os.getenv("BRIEFREADY_MIN_BRIEF_CHARS", "15"))
    max_upload_bytes: int = int(os.getenv("BRIEFREADY_MAX_UPLOAD_BYTES", str(2 * 1024 * 1024)))
    active_engine: str = os.getenv("BRIEFREADY_ENGINE", "rule_based")
    gemini_api_key: str | None = os.getenv("GEMINI_API_KEY") or None


settings = Settings()
