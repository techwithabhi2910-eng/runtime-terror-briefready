"""Tests for Phase A: Interactive Requirement Clarification Engine."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_clarify_resolves_unclear_and_missing_and_increases_score() -> None:
    analyze_resp = client.post(
        "/api/analyze",
        json={
            "project_name": "QuickFix Marketplace",
            "brief_text": (
                "We want a web app for booking local plumbers with online payments and notifications. "
                "Users should sign up and book jobs."
            ),
        },
    )
    assert analyze_resp.status_code == 200
    initial = analyze_resp.json()
    initial_score = initial["summary"]["readiness_score"]
    initial_confirmed = initial["summary"]["confirmed_count"]
    questions = initial["clarification_questions"]
    assert len(questions) >= 3

    # Answer up to 3 open questions decisively
    answers_payload = []
    for q in questions[:3]:
        if "payment" in q["question"].lower():
            ans = "Use Stripe for USD one-time payments and standard 7-day refunds."
        elif "notification" in q["question"].lower():
            ans = "Send email notifications via SendGrid when bookings are confirmed or cancelled."
        elif "timeline" in q["question"].lower() or "date" in q["question"].lower():
            ans = "Target MVP launch in 8 weeks with Phase 1 beta in week 6."
        elif "budget" in q["question"].lower():
            ans = "Approved MVP development budget is $15,000 USD."
        else:
            ans = "Email/password and Google OAuth login with Admin and Customer RBAC roles."
        answers_payload.append({"question_id": q["id"], "answer": ans})

    clarify_resp = client.post(
        "/api/clarify",
        json={"analysis_id": initial["analysis_id"], "answers": answers_payload},
    )
    assert clarify_resp.status_code == 200
    updated = clarify_resp.json()

    assert updated["analysis_id"] == initial["analysis_id"]
    assert updated["clarification_round"] == 1
    assert updated["summary"]["readiness_score"] > initial_score
    assert updated["score_delta_from_previous"] == updated["summary"]["readiness_score"] - initial_score
    assert updated["summary"]["confirmed_count"] == initial_confirmed + len(answers_payload)
    assert len(updated["resolved_clarifications"]) == len(answers_payload)
    assert all(r["resolution_status"] == "resolved" for r in updated["resolved_clarifications"])
    assert any("Client clarification" in c["evidence"] for c in updated["confirmed_requirements"])
    assert updated["summary"]["question_count"] < initial["summary"]["question_count"]


def test_tentative_clarification_answer_stays_unclear_without_score_boost() -> None:
    analyze_resp = client.post(
        "/api/analyze",
        json={
            "brief_text": "Build an app with online payments and analytics for retail stores.",
        },
    )
    initial = analyze_resp.json()
    first_q = initial["clarification_questions"][0]

    clarify_resp = client.post(
        "/api/clarify",
        json={
            "analysis_id": initial["analysis_id"],
            "answers": [{"question_id": first_q["id"], "answer": "Maybe TBD, not sure yet"}],
        },
    )
    assert clarify_resp.status_code == 200
    updated = clarify_resp.json()
    assert updated["summary"]["readiness_score"] == initial["summary"]["readiness_score"]
    assert updated["resolved_clarifications"][0]["resolution_status"] == "still_unclear"
    assert updated["summary"]["question_count"] == initial["summary"]["question_count"]


def test_clarify_multi_round_and_error_cases() -> None:
    resp = client.post(
        "/api/clarify",
        json={
            "analysis_id": "BR-MISSING99",
            "answers": [{"question_id": "Q-01", "answer": "Use Stripe USD"}],
        },
    )
    assert resp.status_code == 404
    assert resp.json()["code"] == "SESSION_NOT_FOUND"

    # Fallback with brief_text works even if session_id wasn't in store
    fallback = client.post(
        "/api/analyze",
        json={"brief_text": "Build a React web app for warehouse staff to track inventory."},
    ).json()
    bad_q = client.post(
        "/api/clarify",
        json={
            "analysis_id": fallback["analysis_id"],
            "answers": [{"question_id": "Q-999", "answer": "Valid answer"}],
        },
    )
    assert bad_q.status_code == 422
    assert bad_q.json()["code"] == "INVALID_QUESTION_ID"


def test_clarify_stateless_fallback_and_constraint_kind_on_unclear_resolution() -> None:
    brief = (
        "Build a responsive web e-commerce storefront in React and FastAPI for customers to browse products and order online.\n"
        "We expect approximately 500 daily shoppers at launch."
    )
    analyzed = client.post("/api/analyze", json={"project_name": "StatelessShop", "brief_text": brief}).json()
    concurrent_q = next(
        q for q in analyzed["clarification_questions"] if "concurrent" in q["question"].lower()
    )

    # Simulate an expired/unregistered session ID while passing brief_text fallback
    fallback_clarify = client.post(
        "/api/clarify",
        json={
            "analysis_id": "BR-STATELESS1",
            "brief_text": brief,
            "project_name": "StatelessShop",
            "answers": [
                {
                    "question_id": concurrent_q["id"],
                    "answer": "Support 120 peak concurrent shoppers and 50 requests per second.",
                }
            ],
        },
    )
    assert fallback_clarify.status_code == 200
    updated = fallback_clarify.json()
    assert updated["analysis_id"] == "BR-STATELESS1"
    assert updated["clarification_round"] == 1
    assert any(
        c["requirement_kind"] == "constraint" and "120 peak concurrent" in c["description"]
        for c in updated["confirmed_requirements"]
    )
