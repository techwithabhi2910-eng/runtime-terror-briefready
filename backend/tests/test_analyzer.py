"""Unit tests for the deterministic RuleBasedRequirementAnalyzer and Gemini stub."""

import pytest

from app.services.gemini_analyzer import GeminiRequirementAnalyzer
from app.services.rule_based_analyzer import RuleBasedRequirementAnalyzer


def test_detailed_brief_scores_higher_than_vague_brief() -> None:
    analyzer = RuleBasedRequirementAnalyzer()

    detailed = analyzer.analyze(
        """
        Project: Client Ledger Web App
        We need a responsive web application using React and PostgreSQL for accounting staff and admin users.
        - Users must authenticate via Google OAuth and email/password with RBAC permissions.
        - Staff must upload CSV invoices up to 5 MB and export monthly PDF reports.
        - Integrate Stripe for USD subscriptions and deploy on AWS within 6 weeks for $15,000.
        - Success metric: 99.9% uptime and UAT sign-off for 500 concurrent users.
        """
    )

    vague = analyzer.analyze(
        """
        We want an app like Uber that is super fast, modern, and AI-powered, etc.
        Maybe add payments and notifications if possible. Need it ASAP on a tight budget!
        """
    )

    assert detailed.summary.readiness_score > vague.summary.readiness_score
    assert detailed.summary.confirmed_count >= 3
    assert detailed.engine.is_llm is False
    assert detailed.engine.llm_ready_interface is True
    assert vague.summary.unclear_count >= 4
    assert any("payment" in u.title.lower() for u in vague.unclear_requirements)
    assert vague.summary.missing_count >= 4
    assert vague.summary.question_count >= 4


def test_sparse_brief_surfaces_critical_missing_dimensions() -> None:
    analyzer = RuleBasedRequirementAnalyzer()
    result = analyzer.analyze(
        "Build an internal tool for our warehouse team to scan SKU barcodes and export stock counts."
    )

    missing_titles = {item.title for item in result.missing_requirements}
    assert "Authentication & Security Requirements" in missing_titles
    assert "Timeline & Delivery Milestones" in missing_titles
    assert "Budget & Resource Constraints" in missing_titles
    assert result.summary.readiness_status in {"Insufficient Detail", "Needs Clarification"}
    assert len(result.clarification_questions) == result.summary.question_count


def test_project_name_extracted_from_heading_or_explicit_input() -> None:
    analyzer = RuleBasedRequirementAnalyzer()
    inferred = analyzer.analyze(
        "# FleetTrack Dispatch Portal\nBuild a web dashboard in React for fleet managers to track GPS trucks."
    )
    assert inferred.project_name == "FleetTrack Dispatch Portal"

    overridden = analyzer.analyze(
        "# Ignored Heading\nBuild a web dashboard in React for fleet managers to track GPS trucks.",
        project_name="Custom Override Title",
        client_name="Acme Fleet",
    )
    assert overridden.project_name == "Custom Override Title"
    assert overridden.client_name == "Acme Fleet"


def test_gemini_stub_explicitly_not_implemented_in_free_mvp() -> None:
    stub = GeminiRequirementAnalyzer(api_key=None)
    assert stub.is_configured() is False
    assert stub.is_llm is True
    with pytest.raises(NotImplementedError):
        stub.analyze("Build a React app with FastAPI backend.")


def test_excludes_metadata_headers_and_conversational_closings() -> None:
    analyzer = RuleBasedRequirementAnalyzer()
    result = analyzer.analyze(
        """
        Project: Warehouse Inventory Tool
        Client: Apex Logistics
        We need an internal inventory app for warehouse staff to scan SKU barcodes.
        Please let us know what else you need to estimate this.
        """
    )
    titles = [c.title.lower() for c in result.confirmed_requirements]
    assert not any(t.startswith("project:") or t.startswith("client:") for t in titles)
    assert not any("please let us know" in t for t in titles)


def test_hedged_platforms_and_tight_budget_do_not_count_as_covered_and_no_duplicate_questions() -> None:
    analyzer = RuleBasedRequirementAnalyzer()
    result = analyzer.analyze(
        """
        We want an app like Uber for home repairs, etc.
        It must be super fast, real-time, and modern with online payments and notifications.
        Maybe we can launch on iOS and Android too if possible. Need this ASAP on a tight budget!
        """
    )
    missing_titles = {m.title for m in result.missing_requirements}
    assert "Target Platforms & Devices" in missing_titles
    assert "Budget & Resource Constraints" in missing_titles
    questions = [q.question.strip().lower() for q in result.clarification_questions]
    assert len(questions) == len(set(questions))
    assert not any("like uber" in c.description.lower() for c in result.confirmed_requirements)
