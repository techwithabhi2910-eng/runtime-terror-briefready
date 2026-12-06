# BriefReady — Structured Client Requirement Analysis Platform

**Team:** Runtime Terror  
**Team Leader:** Abhinav Mohan  
**Team Member:** Abhishek Singh  
**Repository:** `runtime-terror-briefready` (Hackathon Round 2 Submission)

BriefReady helps software engineers and project teams convert unstructured client emails, chat dumps, and requirement documents into structured, actionable engineering specifications. Every analyzed brief is classified into three clear categories—**Confirmed**, **Unclear**, and **Missing**—alongside prioritized client clarification questions, a transparent readiness score, and exportable Markdown/JSON reports.

---

## Implemented Features vs. Planned Features

We maintain strict honesty about what runs today versus what is designed for future expansion:

### Implemented (Working Today — Zero Paid APIs)
- **FastAPI REST Backend (`backend/`)**:
  - Health check endpoint (`GET /api/health`) and live sample presets (`GET /api/samples`).
  - Pydantic v2 request validation and consistent structured error responses (`413`, `415`, `422`, `500`).
  - **Deterministic Rule-Based Requirement Analyzer (`RuleBasedRequirementAnalyzer`)**: Splits unstructured text and bullet lists into candidate clauses, separates functional requirements (`requirement_kind="functional"`) from delivery constraints (`Timeline & Milestones`, `Budget & Resource Constraints`), extracts concrete facts (`₹`/`$`/`€`/`£` budgets, deadlines like `30 days`, platforms, payment providers, user volumes), audits 10 discovery dimensions, computes a 0–100 Readiness Score, and synthesizes prioritized Clarification Questions.
  - **Interactive Requirement Clarification Engine (`POST /api/clarify`)**: Multi-round session-backed refinement (`AnalysisSessionStore`) where stakeholder answers promote resolved items into Confirmed Requirements, clear open gaps, reject tentative replies from inflating scores, and recalculate Readiness Score deltas.
  - **Explainable Risk & Conflict Detection (`RiskItem`, `POST /api/risks`)**: Flags timeline/budget vs. scope conflicts, competing tech stacks, unauthenticated sensitive workflows, unbounded uploads/payments, and scope creep—every risk cites exact brief evidence or labels itself `Potential Gap`.
  - **Automated Project Blueprint Generator (`POST /api/blueprint`)**: Synthesizes recommended architecture layers (`Client Confirmed` vs. `Assumption`), separated MVP functional features vs. delivery constraints, domain-aware suggested data entities (e.g. e-commerce `Product`, `Cart`, `CartItem`, `Order`, `OrderItem` without hallucinating unsupported warehouse/barcode endpoints), confirmed vs. suggested REST endpoints, a 6-stage roadmap (`Discovery`, `Architecture`, `Implementation`, `Integration`, `Testing`, `Deployment`) with dependencies and unresolved decisions, explicit assumptions, and Markdown blueprint export.
  - **Modular Document Processor (`DocumentProcessor`)**: Registry-based parser supporting `.txt`, `.md`, `.markdown`, `.csv`, and `.json` uploads (`POST /api/analyze-file`) with chunked size limits, binary-content detection, JSON depth protection, and filename sanitization.
  - **Pluggable Engine Interface (`BaseRequirementAnalyzer`)**: Clean abstraction plus a non-active `GeminiRequirementAnalyzer` stub showing exactly where a future LLM provider plugs in.
- **React + Vite SaaS Frontend (`frontend/`)**:
  - Responsive dashboard using React 19, Vite, CSS, and `lucide-react`.
  - Live backend connection status pill with manual re-check and active engine disclosure banner.
  - Dual input workflow: paste raw text or drag-and-drop `.txt`/`.md`/`.csv`/`.json` files.
  - One-click loading of 3 realistic sample client briefs from the backend.
  - Overview card with Readiness Score gauge (`+pts` delta on clarification), 5 KPI cards (`Confirmed`, `Unclear`, `Missing`, `Risks`, `Questions`), detected domains, and covered dimensions.
  - Filter tabs (`All Sections`, `Confirmed`, `Unclear`, `Missing`, `Risks & Conflicts`, `Clarify`, `Blueprint`) and live keyword search.
  - Interactive Clarification Questions panel with answer inputs, live re-analysis, resolved clarifications history log, and individual/bulk copy-to-clipboard.
  - Explainable Risks & Conflicts cards and Automated Project Blueprint view with Markdown export.
  - Client-side export to structured **Markdown (`.md`)** and raw **JSON (`.json`)**.
- **Automated Test Suite (`backend/tests/`)**:
  - 41 `pytest` tests covering the rule-based analyzer, currency/deadline/volume/platform extraction, Phase A interactive clarification, Phase B explainable risks/conflicts, Phase C domain-aware blueprint generation, clarification count consistency, analyzer factory & interface contract, Gemini stub behavior, document parser validation/security, CORS/security headers, and FastAPI endpoints.

### Planned (Future Roadmap — Not Active in Free MVP)
- **Google Gemini LLM Integration**: Implementing `GeminiRequirementAnalyzer.analyze()` using `GEMINI_API_KEY` for semantic summarization and domain-specific edge-case discovery while preserving the exact `BriefAnalysisResponse` contract.
- **Rich Binary Document Parsing**: Registering `.pdf` (`pypdf`) and `.docx` (`python-docx`) extractors in `DocumentProcessor`.
- **Workspace Persistence & Auth**: Saving historical brief analyses per client/project in PostgreSQL/SQLite.

---

## Project Structure

```text
runtime-terror-briefready/
├── README.md
├── .gitignore
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── schemas.py
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   └── analysis.py
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── analyzer_base.py
│   │       ├── blueprint_generator.py
│   │       ├── document_parser.py
│   │       ├── gemini_analyzer.py
│   │       ├── risk_detector.py
│   │       ├── rule_based_analyzer.py
│   │       └── session_store.py
│   └── tests/
│       ├── __init__.py
│       ├── test_analyzer.py
│       ├── test_api.py
│       ├── test_blueprint.py
│       ├── test_clarification.py
│       ├── test_document_parser.py
│       └── test_risks.py
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx
│       ├── App.css
│       ├── index.css
│       ├── api/client.js
│       ├── utils/exportReport.js
│       └── components/
│           ├── HeaderBar.jsx
│           ├── BriefInputPanel.jsx
│           ├── AnalysisDashboard.jsx
│           ├── RisksPanel.jsx
│           └── BlueprintPanel.jsx
├── samples/
│   ├── client-portal-brief.md
│   └── requirements-table.csv
└── docs/
    ├── ARCHITECTURE.md
    ├── API.md
    ├── TEST_CASES.md
    ├── DEMO_GUIDE.md
    └── PROGRESS.md
```

---

## Installation & Local Setup (Windows 11 / PowerShell)

### Prerequisites
- Python 3.11+ (verified on Python 3.12.1)
- Node.js LTS + npm

### 1. Backend Setup
From the repository root (`runtime-terror-briefready/`):
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Start the FastAPI server:
```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Interactive Swagger API docs will be available at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup
Open a second terminal from the repository root:
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
Open `http://localhost:5173` in your browser. Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## Running Tests & Verification

### Backend Tests (`pytest`)
From `backend/`:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend Lint & Production Build
```powershell
cd D:\Runtimeterror\frontend
npm.cmd run lint
npm.cmd run build
```

---

## Documentation Index
- [Architecture Documentation](docs/ARCHITECTURE.md)
- [REST API Documentation](docs/API.md)
- [Sample Test Cases](docs/TEST_CASES.md)
- [Round 2 Demo Guide](docs/DEMO_GUIDE.md)
- [Development Progress Log](docs/PROGRESS.md)
