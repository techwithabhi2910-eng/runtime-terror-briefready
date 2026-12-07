# BriefReady — Client Brief Intelligence Platform

**Team:** Runtime Terror  
**Repository:** `runtime-terror-briefready`  
**Hackathon Submission:** Round 2 Working MVP

BriefReady turns unstructured client emails, chat dumps, and project briefs into structured, actionable engineering specifications—classifying **Confirmed**, **Unclear**, and **Missing** requirements, running interactive multi-round clarification, surfacing evidence-backed risks, and generating an engineering blueprint.

> **Engine Transparency:** The active analysis engine is a **deterministic, rule-based NLP/heuristic analyzer** (`RuleBasedRequirementAnalyzer`, `is_llm: false`) requiring **zero paid APIs or external LLM keys**. A modular `BaseRequirementAnalyzer` interface and non-active `GeminiRequirementAnalyzer` stub are included for optional future LLM integration.

---

## Screenshots

### Desktop Workspace (`1440×900`)
![BriefReady Desktop Workspace](docs/screenshots/workspace-desktop.png)

### Mobile Responsive View (`390×844`)
![BriefReady Mobile View](docs/screenshots/workspace-mobile.png)

---

## Problem Statement

Developers, freelancers, and product teams routinely receive vague, unstructured client requests (*"Build an app like Uber, make it fast and modern, ASAP"*). Missing authentication rules, omitted budgets/timelines, ambiguous performance claims, and hidden third-party integration dependencies lead to inaccurate estimates, mid-sprint rework, and scope creep.

## Solution Overview

BriefReady provides a structured discovery workflow before code is written:
1. **Ingest** raw text or uploaded files (`.txt`, `.md`, `.markdown`, `.csv`, `.json`).
2. **Classify** statements into **Confirmed** (with source quotes and functional vs. constraint separation), **Unclear** (with ambiguity explanations), and **Missing** (across 10 core discovery dimensions).
3. **Clarify** open questions interactively across multiple rounds, promoting decisive client answers into confirmed scope and recalculating the **Readiness Score (0–100)**.
4. **Assess Risks** with explainable conflicts and explicit `Potential Gap` labels.
5. **Synthesize a Project Blueprint** separating client-confirmed architecture and MVP functional scope from delivery constraints and explicitly labeled assumptions.

---

## Key Features

### Implemented (Working Today — Zero Paid APIs)
- **Editorial SaaS Workspace (`frontend/`)**:
  - Multi-page navigation via persistent navy sidebar (**Workspace**, **Blueprints**, **History**, **Export Center**, **Settings**) plus **Clarification Workspace** and **Risk Assessment** views.
  - **Client Brief Card**: Paste unstructured text, drag-and-drop or upload `.txt`/`.md`/`.csv`/`.json` documents, or load 3 live sample client briefs.
  - **Brief Readiness Card**: Circular readiness gauge (`0–100%`), live verdict, score breakdown, and Confirmed / Unclear / Missing counts.
  - **Requirement Cards**: Color-coded **Confirmed Requirements**, **Unclear Requirements**, and **Missing Requirements** cards with expandable evidence, rationale, and client questions.
  - **Next Steps Action Bar**: Direct workflow navigation to **Answer Clarifications**, **View Risks**, **Generate Blueprint**, and **Export Report**.
  - **Session History & Export Center**: Browser-persisted analysis history (`localStorage`) plus one-click **Markdown (`.md`)**, **JSON (`.json`)**, **Blueprint (`.md`)**, and **Clipboard** exports.
- **FastAPI Backend (`backend/`)**:
  - **Rule-Based Requirement Analyzer (`RuleBasedRequirementAnalyzer`)**: Clause segmentation, functional vs. constraint separation (`Timeline & Milestones`, `Budget & Resource Constraints`), quantitative fact extraction (`₹`/`$`/`€`/`£` budgets, deadlines such as `30 days`, browser/device platforms, payment providers, user volumes), 10-dimension discovery audit, and transparent Readiness Score calculation.
  - **Interactive Clarification Engine (`POST /api/clarify`)**: Bounded LRU `AnalysisSessionStore` (`max_sessions=200`) plus stateless `brief_text` fallback; rejects tentative answers (`TBD`/`maybe`) from inflating readiness scores.
  - **Explainable Risk & Conflict Detection (`POST /api/risks`)**: Detects scope-vs-timeline/budget conflicts, competing tech stacks, unauthenticated sensitive workflows, unbounded uploads/payments, and scope creep—linking every risk to brief evidence or a `Potential Gap`.
  - **Automated Project Blueprint Generator (`POST /api/blueprint`)**: Produces client-confirmed vs. assumed architecture layers, separated MVP functional features vs. delivery constraints, domain-aware suggested data entities (e.g., e-commerce `Product`, `Cart`, `CartItem`, `Order`, `OrderItem` without hallucinating unsupported warehouse/barcode endpoints), confirmed vs. suggested REST endpoints, a 6-stage roadmap (`Discovery`, `Architecture`, `Implementation`, `Integration`, `Testing`, `Deployment`), and explicit assumptions.
  - **Hardened Document Upload Pipeline (`POST /api/analyze-file`)**: Chunked upload reading capped at 2 MB, null-byte/binary file rejection (`415`), JSON depth limit (`max_depth=32`), and path-traversal filename sanitization.

### Planned (Future Roadmap — Not Active in Free MVP)
- **Google Gemini LLM Integration**: Implementing `GeminiRequirementAnalyzer.analyze()` using `GEMINI_API_KEY` behind `BaseRequirementAnalyzer`.
- **Binary Document Formats**: Registering `.pdf` and `.docx` extractors in `DocumentProcessor`.
- **Database Persistence & Authentication**: Multi-user workspaces backed by PostgreSQL/SQLite.

---

## How the Application Works

1. The React frontend checks backend availability via `GET /api/health` and fetches demo presets via `GET /api/samples`.
2. Submitting text (`POST /api/analyze`) or a file (`POST /api/analyze-file`) validates input with Pydantic v2 (or `DocumentProcessor` for files) and executes `RuleBasedRequirementAnalyzer.analyze()`.
3. The backend stores the session in `AnalysisSessionStore` and returns `BriefAnalysisResponse` containing `summary` (`readiness_score`, `extracted_facts`), `confirmed_requirements`, `unclear_requirements`, `missing_requirements`, `clarification_questions`, and `risks`.
4. Answering questions in **Clarification Workspace** posts to `POST /api/clarify`, which re-analyzes the original brief with accumulated answers and returns updated requirements, risks, and `score_delta_from_previous`.
5. Clicking **Generate Blueprint** posts to `POST /api/blueprint`, synthesizing `ProjectBlueprintResponse` directly from the latest analyzed session.

---

## Technology Stack

- **Frontend:** React 19, Vite, CSS, Lucide React
- **Backend:** Python 3, FastAPI, Pydantic v2, Uvicorn
- **Analysis Engine:** Deterministic rule-based NLP and heuristic requirement analysis (`RuleBasedRequirementAnalyzer`)
- **Testing:** `pytest`, `httpx` / FastAPI `TestClient`, ESLint

---

## System Architecture

```text
React + Vite Frontend (frontend/)
  ├── GET  /api/health       ──▶ Health & Active Engine Disclosure
  ├── GET  /api/samples      ──▶ Sample Client Briefs
  ├── POST /api/analyze      ──▶ Pydantic Validation ──▶ RuleBasedRequirementAnalyzer ──▶ SessionStore
  ├── POST /api/analyze-file ──▶ DocumentProcessor   ──▶ RuleBasedRequirementAnalyzer ──▶ SessionStore
  ├── POST /api/clarify      ──▶ SessionStore Lookup ──▶ Multi-Round Re-Analysis      ──▶ SessionStore
  ├── POST /api/risks        ──▶ SessionStore / Text ──▶ detect_risks()
  └── POST /api/blueprint    ──▶ SessionStore / Text ──▶ generate_project_blueprint()
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for full pipeline details.

---

## Quick Start (Local Setup)

### Prerequisites
- Python 3.11+
- Node.js LTS & npm

### 1. Backend Setup
From the cloned repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

*(On macOS/Linux, activate the virtual environment with `source .venv/bin/activate`.)*  
Optional environment overrides can be copied from `backend/.env.example` (`BRIEFREADY_CORS_ORIGINS`, `BRIEFREADY_ENGINE`, `BRIEFREADY_MAX_UPLOAD_BYTES`) and passed via `--env-file .env` or shell environment variables.

- **Local Backend URL:** `http://127.0.0.1:8000`
- **Swagger API Docs:** `http://127.0.0.1:8000/docs`

### 2. Frontend Setup
Open a second terminal from the repository root:

```powershell
cd frontend
npm install
npm run dev
```

- **Local Frontend URL:** `http://localhost:5173` (Vite proxies `/api/*` requests to `http://127.0.0.1:8000` automatically via `vite.config.js`).
- **Production API URL:** Set `VITE_API_BASE_URL` (see `frontend/.env.example`) when deploying frontend and backend on separate origins.

---

## API Documentation

Full request/response schemas and error codes are documented in [docs/API.md](docs/API.md):

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Backend liveness, active engine, and supported upload formats |
| `GET` | `/api/samples` | Built-in sample client briefs for testing and demos |
| `POST` | `/api/analyze` | Analyze raw text brief (`AnalyzeBriefRequest`) |
| `POST` | `/api/analyze-file` | Extract and analyze `.txt`, `.md`, `.csv`, `.json` upload |
| `POST` | `/api/clarify` | Apply stakeholder answers and re-analyze session |
| `POST` | `/api/risks` | Explainable risk and conflict detection |
| `POST` | `/api/blueprint` | Generate architecture, scope, entities, APIs, and 6-stage roadmap |

---

## Testing Instructions

### Backend Test Suite (`pytest`)
From `backend/` with `.venv` activated:

```powershell
pytest -v
```

Covers **41 automated tests** across `tests/test_analyzer.py`, `tests/test_api.py`, `tests/test_blueprint.py`, `tests/test_clarification.py`, `tests/test_document_parser.py`, and `tests/test_risks.py`.

### Frontend Lint & Production Build
From `frontend/`:

```powershell
npm run lint
npm run build
```

See [docs/TEST_CASES.md](docs/TEST_CASES.md) and [docs/DEMO_GUIDE.md](docs/DEMO_GUIDE.md) for manual QA and hackathon demo walkthrough steps.

---

## Known Limitations

1. **Deterministic Rule-Based NLP vs. Semantic LLMs:** The active engine uses regex, domain rules, and heuristic scoring (`is_llm: false`). Unfamiliar phrasing outside the built-in discovery rules is not interpreted semantically until the optional Gemini adapter is implemented.
2. **Supported Document Uploads:** Currently accepts `.txt`, `.md`, `.markdown`, `.csv`, and `.json` up to 2 MB; `.pdf` and `.docx` binaries are intentionally rejected (`415 UNSUPPORTED_FILE_TYPE`) in the zero-dependency MVP.
3. **In-Memory Backend Sessions:** Multi-round clarification sessions live in a bounded in-memory LRU cache (`max_sessions=200`); history persistence in the browser uses `localStorage`.
4. **Environment File Loading:** `backend/app/config.py` reads process environment variables (`os.getenv`), so `.env` overrides require `--env-file .env` with Uvicorn or exported shell variables.

---

## Team Runtime Terror — Contributions

- **Abhinav Mohan (Team Leader):** Full-stack architecture, FastAPI REST API, deterministic rule-based analyzer, Phases A–C (interactive clarification, explainable risk detection, domain-aware project blueprint generator), editorial React UI recreation, and end-to-end QA.
- **Abhishek Singh (Team Member):** Backend analyzer factory (`create_analyzer`), environment configuration template (`backend/.env.example`), unified validation & constraint classification refinements, expanded API/clarification test suite, and API/architecture documentation.

---

## Documentation Index

- [Architecture Documentation](docs/ARCHITECTURE.md)
- [REST API Documentation](docs/API.md)
- [Sample Test Cases](docs/TEST_CASES.md)
- [Round 2 Demo Guide](docs/DEMO_GUIDE.md)
- [Development Progress Log](docs/PROGRESS.md)
