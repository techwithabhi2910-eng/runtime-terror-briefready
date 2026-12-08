"""Integration tests for the BriefReady FastAPI endpoints."""

import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers.analysis import create_analyzer
from app.services.analyzer_base import BaseRequirementAnalyzer
from app.services.gemini_analyzer import GeminiRequirementAnalyzer
from app.services.rule_based_analyzer import RuleBasedRequirementAnalyzer

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["team"] == "Runtime Terror"
    assert data["is_llm"] is False
    assert ".md" in data["supported_upload_formats"]


def test_samples_endpoint() -> None:
    response = client.get("/api/samples")
    assert response.status_code == 200
    samples = response.json()
    assert len(samples) >= 3
    assert all("brief_text" in s and "title" in s for s in samples)


def test_analyze_text_endpoint_returns_structured_sections() -> None:
    response = client.post(
        "/api/analyze",
        json={
            "project_name": "Clinic Booking MVP",
            "client_name": "MedCare",
            "brief_text": (
                "We need a responsive web app in React and FastAPI for patients and doctors. "
                "Patients must book appointments and receive notifications. "
                "Make the UI modern and fast, and deploy on AWS in 6 weeks."
            ),
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["project_name"] == "Clinic Booking MVP"
    assert body["client_name"] == "MedCare"
    assert body["summary"]["confirmed_count"] >= 1
    assert body["summary"]["unclear_count"] >= 1
    assert body["summary"]["missing_count"] >= 1
    assert body["summary"]["question_count"] >= 1
    assert body["source"]["source_type"] == "text"
    assert body["engine"]["is_llm"] is False


def test_analyze_text_validation_error() -> None:
    response = client.post("/api/analyze", json={"brief_text": "too short"})
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"

    punct_response = client.post("/api/analyze", json={"brief_text": "................!!"})
    assert punct_response.status_code == 422
    assert punct_response.json()["code"] == "VALIDATION_ERROR"


def test_security_headers_and_cors_policy() -> None:
    resp = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert resp.status_code == 200
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:5173"

    vercel_resp = client.get(
        "/api/health",
        headers={"Origin": "https://runtime-terror-briefready.vercel.app"},
    )
    assert vercel_resp.status_code == 200
    assert (
        vercel_resp.headers.get("access-control-allow-origin")
        == "https://runtime-terror-briefready.vercel.app"
    )

    evil_resp = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in evil_resp.headers


def test_analyze_file_endpoint_success_and_error() -> None:
    ok_response = client.post(
        "/api/analyze-file",
        files={"file": ("client_brief.txt", b"Build a React portal with PostgreSQL database and JWT login for 200 users.", "text/plain")},
        data={"project_name": "Uploaded Portal Brief"},
    )
    assert ok_response.status_code == 200
    ok_data = ok_response.json()
    assert ok_data["project_name"] == "Uploaded Portal Brief"
    assert ok_data["source"]["source_type"] == "file"
    assert ok_data["source"]["filename"] == "client_brief.txt"
    assert ok_data["summary"]["confirmed_count"] >= 1

    bad_response = client.post(
        "/api/analyze-file",
        files={"file": ("malware.exe", b"not supported file content here", "application/octet-stream")},
    )
    assert bad_response.status_code == 415
    assert bad_response.json()["code"] == "UNSUPPORTED_FILE_TYPE"


def test_analyze_text_rejects_missing_whitespace_and_oversized_payload() -> None:
    missing_resp = client.post("/api/analyze", json={})
    assert missing_resp.status_code == 422
    assert missing_resp.json()["code"] == "VALIDATION_ERROR"

    blank_resp = client.post("/api/analyze", json={"brief_text": "     \n\t   "})
    assert blank_resp.status_code == 422
    assert blank_resp.json()["code"] == "VALIDATION_ERROR"

    huge_text = "Build a React and FastAPI customer portal. " * 900
    assert len(huge_text) > 30000
    huge_resp = client.post("/api/analyze", json={"brief_text": huge_text})
    assert huge_resp.status_code == 422
    assert huge_resp.json()["code"] == "VALIDATION_ERROR"


def test_analyze_file_supports_markdown_csv_and_json_formats() -> None:
    md_resp = client.post(
        "/api/analyze-file",
        files={
            "file": (
                "brief.md",
                b"# Portal\nUsers must authenticate via Google OAuth and export PDF reports.",
                "text/markdown",
            )
        },
    )
    assert md_resp.status_code == 200
    assert md_resp.json()["source"]["file_format"] == ".md"
    assert md_resp.json()["summary"]["confirmed_count"] >= 1

    csv_resp = client.post(
        "/api/analyze-file",
        files={
            "file": (
                "scope.csv",
                b"Feature,Details\nLogin,Support email/password and RBAC roles\nExport,Download weekly CSV reports\n",
                "text/csv",
            )
        },
    )
    assert csv_resp.status_code == 200
    assert csv_resp.json()["source"]["file_format"] == ".csv"

    json_bytes = json.dumps(
        {
            "project": "Dispatch Hub",
            "requirements": [
                "Build a React web dashboard with PostgreSQL storage",
                "Send automated email alerts via SendGrid",
            ],
        }
    ).encode("utf-8")
    json_resp = client.post(
        "/api/analyze-file",
        files={"file": ("brief.json", json_bytes, "application/json")},
    )
    assert json_resp.status_code == 200
    assert json_resp.json()["source"]["file_format"] == ".json"


def test_analyze_file_rejects_empty_binary_insufficient_and_oversized_uploads() -> None:
    empty_resp = client.post(
        "/api/analyze-file",
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert empty_resp.status_code == 400
    assert empty_resp.json()["code"] == "EMPTY_FILE"

    binary_resp = client.post(
        "/api/analyze-file",
        files={"file": ("disguised.txt", b"MZ\x00\x00binary_payload_123456", "text/plain")},
    )
    assert binary_resp.status_code == 415
    assert binary_resp.json()["code"] == "BINARY_CONTENT_NOT_ALLOWED"

    short_resp = client.post(
        "/api/analyze-file",
        files={"file": ("tiny.txt", b"too short", "text/plain")},
    )
    assert short_resp.status_code == 422
    assert short_resp.json()["code"] == "INSUFFICIENT_DOCUMENT_TEXT"

    too_long_text = ("Build a FastAPI service with PostgreSQL. " * 900).encode("utf-8")
    assert len(too_long_text) < 2 * 1024 * 1024
    text_limit_resp = client.post(
        "/api/analyze-file",
        files={"file": ("long.txt", too_long_text, "text/plain")},
    )
    assert text_limit_resp.status_code == 413
    assert text_limit_resp.json()["code"] == "TEXT_TOO_LONG"

    oversized_bytes = b"a" * (2 * 1024 * 1024 + 32)
    size_resp = client.post(
        "/api/analyze-file",
        files={"file": ("huge.txt", oversized_bytes, "text/plain")},
    )
    assert size_resp.status_code == 413
    assert size_resp.json()["code"] == "FILE_TOO_LARGE"


def test_risks_and_blueprint_reject_punctuation_only_brief_text() -> None:
    risk_resp = client.post("/api/risks", json={"brief_text": "....................!!"})
    assert risk_resp.status_code == 422
    assert risk_resp.json()["code"] == "RISK_INPUT_REQUIRED"

    bp_resp = client.post("/api/blueprint", json={"brief_text": "....................!!"})
    assert bp_resp.status_code == 422
    assert bp_resp.json()["code"] == "BLUEPRINT_INPUT_REQUIRED"


def test_create_analyzer_factory_and_interface_compatibility() -> None:
    rule_engine = create_analyzer("rule_based")
    assert isinstance(rule_engine, BaseRequirementAnalyzer)
    assert isinstance(rule_engine, RuleBasedRequirementAnalyzer)

    gemini_stub = create_analyzer("gemini", gemini_api_key="test-key-not-used")
    assert isinstance(gemini_stub, BaseRequirementAnalyzer)
    assert isinstance(gemini_stub, GeminiRequirementAnalyzer)
    assert gemini_stub.is_configured() is True
    with pytest.raises(NotImplementedError):
        gemini_stub.analyze(
            "Build a React web portal with PostgreSQL.",
            clarifications=None,
            clarification_round=1,
            previous_score=50,
            analysis_id_override="BR-TEST01",
        )

    with pytest.raises(ValueError, match="Unsupported BRIEFREADY_ENGINE"):
        create_analyzer("unknown_engine")
