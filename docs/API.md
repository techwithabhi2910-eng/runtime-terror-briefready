# BriefReady REST API Documentation

Base URL (local development): `http://127.0.0.1:8000`  
Interactive OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`

---

## 1. `GET /api/health`
Verifies backend availability and discloses the active analysis engine and supported upload formats.

**Response `200 OK`:**
```json
{
  "status": "ok",
  "service": "BriefReady API",
  "version": "0.2.0",
  "team": "Runtime Terror",
  "active_engine": "Rule-Based Heuristic Engine v1",
  "is_llm": false,
  "supported_upload_formats": [".csv", ".json", ".markdown", ".md", ".txt"],
  "timestamp": "2026-12-05T08:30:00+00:00"
}
```

---

## 2. `GET /api/samples`
Returns built-in sample client briefs for rapid testing and demos.

**Response `200 OK`:** Array of `SampleBrief` objects (`id`, `title`, `client_name`, `tag`, `description`, `brief_text`).

---

## 3. `POST /api/analyze`
Analyzes an unstructured client project brief sent as JSON.

**Request Body:**
```json
{
  "project_name": "Northstar Client Portal",
  "client_name": "Northstar Logistics",
  "brief_text": "We need a responsive web portal built with React and FastAPI..."
}
```
- `brief_text` (required): 15 to 30,000 non-whitespace characters.
- `project_name`, `client_name` (optional): up to 120 characters.

**Response `200 OK`:** `BriefAnalysisResponse` containing:
- `analysis_id`, `project_name`, `client_name`, `analyzed_at`, `clarification_round`, `score_delta_from_previous`
- `summary`: `readiness_score`, `readiness_status`, `score_explanation`, `confirmed_count`, `unclear_count`, `missing_count`, `question_count`, `risk_count`, `word_count`, `clause_count`, `detected_domains`, `covered_dimensions`, `extracted_facts` (`budgets`, `deadlines`, `platforms`, `payment_providers`, `user_volumes`, `tech_stack`)
- `confirmed_requirements`: list of `{ id, title, description, category, requirement_kind, evidence, confidence, rationale }`
- `unclear_requirements`: list of `{ id, title, description, category, evidence, ambiguity_reason, impact, clarification_question }`
- `missing_requirements`: list of `{ id, title, category, priority, why_it_matters, clarification_question }`
- `clarification_questions`: list of `{ id, question, category, priority, source, related_item_id }`
- `resolved_clarifications`: list of `{ question_id, related_item_id, category, question, answer, resolution_status, resolution_note }`
- `risks`: list of `{ id, title, risk_type, severity, explanation, evidence_type, evidence, related_item_ids, mitigation }`
- `engine`: `{ engine_id, engine_label, is_llm, llm_ready_interface, note, analysis_time_ms }`
- `source`: `{ source_type, filename, file_format, character_count }`

**Error `422 Unprocessable Entity`:**
```json
{
  "error": "Invalid request payload",
  "detail": "brief_text: Value error, Please provide at least 15 characters of meaningful project brief text.",
  "code": "VALIDATION_ERROR"
}
```

---

## 4. `POST /api/analyze-file`
Extracts text from an uploaded file and runs the requirement analyzer.

**Request (`multipart/form-data`):**
- `file` (required): `.txt`, `.md`, `.markdown`, `.csv`, or `.json` (max 2 MB)
- `project_name` (optional form string)
- `client_name` (optional form string)

**Error Responses:**
- `400 EMPTY_FILE` / `INVALID_JSON_DOCUMENT` / `UNREADABLE_ENCODING`
- `413 FILE_TOO_LARGE` / `TEXT_TOO_LONG`
- `415 UNSUPPORTED_FILE_TYPE` / `BINARY_CONTENT_NOT_ALLOWED`
- `422 INSUFFICIENT_DOCUMENT_TEXT`

---

## 5. `POST /api/clarify` (Phase A)
Applies stakeholder answers to open clarification questions and re-analyzes the brief, updating Confirmed/Unclear/Missing items, Readiness Score (with `score_delta_from_previous`), Risks, and remaining open questions.

**Request Body:**
```json
{
  "analysis_id": "BR-3ECC9466",
  "answers": [
    { "question_id": "Q-01", "answer": "Use Stripe Checkout in USD." },
    { "question_id": "Q-02", "answer": "Google OAuth and JWT with Admin and User RBAC roles." }
  ]
}
```
- `brief_text`, `project_name`, `client_name` (optional): stateless fallback if `analysis_id` is not in the in-memory session store.
- Returns updated `BriefAnalysisResponse` with `clarification_round`, `score_delta_from_previous`, and `resolved_clarifications`.

**Error Responses:**
- `404 SESSION_NOT_FOUND`: `analysis_id` was not found and no valid `brief_text` fallback was supplied.
- `422 INVALID_QUESTION_ID`: One or more submitted `question_id` values do not match current open questions.

---

## 6. `POST /api/risks` (Phase B)
Returns explainable risks and conflicts (`RiskAnalysisResponse`) for an existing `analysis_id` session or submitted `brief_text`. Every `RiskItem` includes `risk_type`, `severity`, `evidence_type` (`brief_evidence` | `potential_gap` | `conflict_pair`), quoted `evidence`, `explanation`, and `mitigation`.

**Request Body:**
```json
{
  "analysis_id": "BR-3ECC9466",
  "project_name": "Northstar Client Portal",
  "brief_text": "Optional fallback brief text when analysis_id is omitted or expired."
}
```

**Response `200 OK`:** `{ analysis_id, project_name, risk_count, risks }`

**Error `422 RISK_INPUT_REQUIRED`:** Neither an active `analysis_id` nor meaningful `brief_text` (minimum 15 chars and 3 words) was provided.

---

## 7. `POST /api/blueprint` (Phase C)
Generates a structured `ProjectBlueprintResponse` from an existing `analysis_id` session or meaningful `brief_text`, containing:
- `architecture`: stack layers (`confirmed_by_client` vs `assumption`)
- `in_scope_features`: confirmed functional requirements (`requirement_kind="functional"`)
- `delivery_constraints` & `extracted_facts`: timeline, budget (`₹50,000`, `$12,000`), platform, payment provider, and scale constraints separated from functional features
- `pending_clarification_items`
- `data_entities`: domain-aware suggested entities (`suggested_from_brief` or `assumption`, never marked client-confirmed)
- `suggested_endpoints`: REST API surface distinguishing `confirmed_from_requirements`, `suggested_extension`, and `assumption`
- `delivery_roadmap`: 6 stages (`Discovery`, `Architecture`, `Implementation`, `Integration`, `Testing`, `Deployment`) with `linked_requirement_ids`, `dependencies`, and `unresolved_decisions`
- `explicit_assumptions` & `blueprint_markdown`

**Request Body:**
```json
{
  "analysis_id": "BR-3ECC9466",
  "project_name": "Northstar Client Portal",
  "client_name": "Northstar Logistics",
  "brief_text": "Optional fallback brief text when analysis_id is omitted or expired."
}
```

**Error `422 BLUEPRINT_INPUT_REQUIRED`:** Neither an active `analysis_id` nor meaningful `brief_text` (minimum 15 chars and 3 words) was provided.
