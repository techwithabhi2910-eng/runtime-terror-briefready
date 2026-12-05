# BriefReady Sample Test Cases

## Automated Test Suite (`backend/tests/`)
All 41 automated tests run via `pytest` against the real `RuleBasedRequirementAnalyzer`, `DocumentProcessor`, `detect_risks`, `generate_project_blueprint`, `AnalysisSessionStore`, and FastAPI `TestClient`:

1. `test_detailed_brief_scores_higher_than_vague_brief`: Verifies a concrete React/PostgreSQL/OAuth/Stripe/AWS brief achieves a significantly higher readiness score and more confirmed items than a vague "like Uber / ASAP / AI-powered" pitch.
2. `test_sparse_brief_surfaces_critical_missing_dimensions`: Verifies a short 1-sentence brief surfaces critical missing gaps (`Authentication & Security Requirements`, `Timeline & Delivery Milestones`, `Budget & Resource Constraints`).
3. `test_project_name_extracted_from_heading_or_explicit_input`: Verifies Markdown heading inference and explicit override precedence.
4. `test_gemini_stub_explicitly_not_implemented_in_free_mvp`: Confirms `GeminiRequirementAnalyzer` cleanly raises `NotImplementedError` rather than faking LLM behavior.
5. `test_excludes_metadata_headers_and_conversational_closings`: Verifies `Project:`/`Client:` lines and closing remarks (`Please let us know...`) are not misclassified as Confirmed requirements.
6. `test_hedged_platforms_and_tight_budget_do_not_count_as_covered_and_no_duplicate_questions`: Verifies hedged platforms (`Maybe ... iOS and Android`) and vague budget phrases (`tight budget`) do not satisfy discovery dimensions, and zero duplicate questions are emitted.
7. `test_parse_markdown_and_txt` / `test_parse_json_document` / `test_parse_csv_document`: Verifies text extraction across `.md`, `.json`, and `.csv` formats.
8. `test_rejects_unsupported_empty_and_oversized_files` / `test_rejects_malformed_json` / `test_rejects_binary_disguised_as_txt_and_deep_json_and_sanitizes_filename`: Verifies strict HTTP-mapped error handling (`EMPTY_FILE`, `UNSUPPORTED_FILE_TYPE`, `BINARY_CONTENT_NOT_ALLOWED`, `FILE_TOO_LARGE`, `INVALID_JSON_DOCUMENT`, `JSON_TOO_DEEP`) and filename sanitization.
9. `test_health_endpoint`, `test_samples_endpoint`, `test_analyze_text_endpoint_returns_structured_sections`, `test_analyze_text_validation_error`, `test_analyze_text_rejects_missing_whitespace_and_oversized_payload`, `test_analyze_file_endpoint_success_and_error`, `test_analyze_file_supports_markdown_csv_and_json_formats`, `test_analyze_file_rejects_empty_binary_insufficient_and_oversized_uploads`, `test_risks_and_blueprint_reject_punctuation_only_brief_text`, `test_create_analyzer_factory_and_interface_compatibility`, `test_security_headers_and_cors_policy`: End-to-end API contract, validation, factory wiring, CORS, and security header verification (`backend/tests/test_api.py`).
10. `backend/tests/test_clarification.py`: Multi-round interactive clarification, tentative-reply guard, score deltas, stateless `brief_text` fallback, and constraint classification.
11. `backend/tests/test_risks.py`: Evidence-backed conflict detection, potential-gap security/delivery risks, risk reduction after clarification, and `/api/risks`.
12. `backend/tests/test_blueprint.py`: Domain-aware architecture, separated constraints vs. MVP features, entity/endpoint generation, 6-stage roadmap, and clarification consistency.

## Manual Demo Test Scenarios

| Case | Input | Expected Outcome |
| :--- | :--- | :--- |
| **TC-01: Detailed B2B SaaS Brief** | Load *"B2B Client Onboarding Portal"* sample | High Readiness Score (`Ready for Scoping`), ~6 Confirmed requirements, 1–2 subtle Unclear items (e.g., `"analytics reports"`, `"fast and modern"`), 1–2 Missing items (e.g., Acceptance Criteria) |
| **TC-02: Ambiguous Startup Pitch** | Load *"On-Demand Marketplace Startup Pitch"* sample | Low Readiness Score (`Insufficient Detail`), multiple high/critical Unclear flags (`"like Uber"`, `"ASAP"`, `"tight budget"`, underspecified `"payments"`, `"notifications"`, scope-vs-constraint tension), 15+ prioritized Clarification Questions |
| **TC-03: Document Upload (`.md` / `.csv`)** | Upload `samples/client-portal-brief.md` or `samples/requirements-table.csv` | Backend extracts structured text, populates `source.filename`, classifies all 3 categories, and enables `.md` / `.json` report export |
| **TC-04: Validation & Error Handling** | Submit `< 15` chars or upload an unsupported file extension (e.g., `.png` or `.exe`) | Clear `422` / `415` error banner displayed in the UI without crashing |
