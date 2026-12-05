"""Integration tests for the BriefReady FastAPI endpoints."""

from fastapi.testclient import TestClient

from app.main import app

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
