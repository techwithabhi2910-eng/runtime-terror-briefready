"""Tests for Phase B: Explainable Risk and Conflict Detection."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_detects_conflicts_security_risks_and_potential_gaps_with_evidence() -> None:
    resp = client.post(
        "/api/analyze",
        json={
            "project_name": "Contradictory Telehealth App",
            "brief_text": (
                "Build a React and Angular HIPAA telehealth platform with patient records and online payments "
                "on iOS and Android in 2 weeks on a tight budget, etc."
            ),
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    risks = data["risks"]
    assert data["summary"]["risk_count"] == len(risks)
    assert len(risks) >= 4

    risk_types = {r["risk_type"] for r in risks}
    assert "conflict" in risk_types
    assert "security_risk" in risk_types
    assert "scope_risk" in risk_types

    # Every risk must have non-empty explainable evidence or explicit Potential Gap label
    for risk in risks:
        assert risk["explanation"]
        assert risk["mitigation"]
        assert len(risk["evidence"]) >= 1
        assert risk["evidence_type"] in {"brief_evidence", "potential_gap", "conflict_pair"}
        if risk["evidence_type"] == "potential_gap":
            assert any("Potential Gap:" in ev for ev in risk["evidence"])


def test_clarifying_gaps_reduces_detected_risks() -> None:
    initial = client.post(
        "/api/analyze",
        json={
            "project_name": "Payment Portal",
            "brief_text": "Build a React web portal for customers to make online payments and view invoices.",
        },
    ).json()
    initial_risk_titles = {r["title"] for r in initial["risks"]}
    assert any("payment" in t.lower() or "authentication" in t.lower() for t in initial_risk_titles)

    # Answer payment & auth questions
    answers = []
    for q in initial["clarification_questions"]:
        if "payment" in q["question"].lower():
            answers.append({"question_id": q["id"], "answer": "Use Stripe Checkout in USD with webhook confirmation."})
        elif "authenticate" in q["question"].lower():
            answers.append({"question_id": q["id"], "answer": "Use Google OAuth and JWT with strict RBAC roles."})

    assert len(answers) >= 2
    updated = client.post(
        "/api/clarify",
        json={"analysis_id": initial["analysis_id"], "answers": answers},
    ).json()

    updated_titles = {r["title"] for r in updated["risks"]}
    assert len(updated["risks"]) < len(initial["risks"])
    assert "Unbounded payment gateway & billing workflow risk" not in updated_titles
    assert "Sensitive workflows requested without authentication or security specification" not in updated_titles


def test_standalone_risks_endpoint_works_by_session_and_text() -> None:
    analyzed = client.post(
        "/api/analyze",
        json={"brief_text": "Build an admin panel with file uploads and online payments ASAP."},
    ).json()

    by_id = client.post("/api/risks", json={"analysis_id": analyzed["analysis_id"]})
    assert by_id.status_code == 200
    assert by_id.json()["risk_count"] == len(analyzed["risks"])

    by_text = client.post(
        "/api/risks",
        json={"brief_text": "Build a React and Vue portal for patient billing without login details."},
    )
    assert by_text.status_code == 200
    assert by_text.json()["risk_count"] >= 2
