# BriefReady Architecture Documentation

## System Overview

BriefReady uses a clean decoupled client-server architecture:

1. **Frontend (`frontend/`)**: React 19 + Vite SPA styled with modular CSS and `lucide-react` icons. In development, Vite proxies `/api/*` to the FastAPI backend (`127.0.0.1:8000`).
2. **Backend (`backend/`)**: FastAPI REST API validated with Pydantic v2 schemas, exposing health, sample brief, text analysis, and document upload endpoints.
3. **Modular Analysis Layer (`backend/app/services/`)**:
   - `BaseRequirementAnalyzer` defines the strict `analyze(...) -> BriefAnalysisResponse` contract.
   - `RuleBasedRequirementAnalyzer` is the active, zero-cost deterministic engine.
   - `GeminiRequirementAnalyzer` is a non-active adapter stub ready for future LLM integration without changing API routes or frontend code.
   - `DocumentProcessor` uses a file-extension parser registry (`.txt`, `.md`, `.markdown`, `.csv`, `.json`) so future binary extractors (`.pdf`, `.docx`) can be registered cleanly.

## Request Lifecycle

```text
Client UI (React)
  ├── GET  /api/health       ──▶ FastAPI Health Check ──▶ Engine & Format Metadata
  ├── GET  /api/samples      ──▶ Sample Brief Presets
  ├── POST /api/analyze      ──▶ Pydantic Validation ──▶ RuleBasedRequirementAnalyzer
  └── POST /api/analyze-file ──▶ DocumentProcessor   ──▶ RuleBasedRequirementAnalyzer
                                                            │
                                                            ▼
                                                 BriefAnalysisResponse
                                       (Confirmed / Unclear / Missing / Questions / Score)
```

## Rule-Based Requirement Analysis Pipeline

Inside `RuleBasedRequirementAnalyzer.analyze()`:

1. **Normalization & Clause Segmentation**:
   - Protects dotted technical tokens (`Node.js`, `Next.js`, `e.g.`, decimal numbers like `99.5` or `1.5`) before sentence splitting.
   - Extracts bullet items, headings, and sentences while filtering out pure conversational greetings/sign-offs and duplicates.
2. **Domain Classification**:
   - Scores each clause against 10 software engineering domains (`Authentication & Access`, `UI / UX & Frontend`, `Data & Storage`, `Integrations & APIs`, `Notifications & Messaging`, `Reporting & Export`, `Security & Compliance`, `Performance & Scale`, `Platform & Deployment`, `Timeline & Budget`).
3. **Confirmed vs. Unclear Classification**:
   - **Confirmed**: Clauses with explicit modal/action intent (`must`, `need`, `build`, `integrate`, `export`, etc.) and/or concrete technologies, metrics, timelines, or budgets. Includes exact source quote (`evidence`), `confidence` (`high`/`medium`), and `rationale`.
   - **Unclear**: Clauses matching hedging language (`maybe`, `might`, `if possible`, `TBD`), subjective qualifiers (`fast`, `modern`, `scalable`, `user-friendly`, `like Uber`, `etc.`, `ASAP`), underspecified feature triggers (e.g., requesting `payments` without a provider/currency or `notifications` without channels), or timeline/budget vs. scope mismatches.
4. **10-Point Discovery Gap Analysis (`Missing`)**:
   - Audits the full brief against 10 core discovery dimensions:
     1. Target Users & Role Permissions
     2. Authentication & Security Requirements
     3. Data Model, Storage & Retention
     4. Target Platforms & Devices
     5. Timeline & Delivery Milestones
     6. Budget & Resource Constraints
     7. External Integrations & Existing Systems
     8. Hosting, Deployment & Tech Stack Preferences
     9. Expected Scale & Performance Targets
     10. Acceptance Criteria & Success Metrics
5. **Question Synthesis & Readiness Scoring**:
   - Deduplicates and prioritizes clarification questions (`critical` -> `high` -> `medium`).
   - Computes a deterministic `0–100` Readiness Score from dimension coverage (up to 65 pts), confirmed requirement specificity (+0 to 35 pts), minus penalties for ambiguity flags (up to -28 pts) and critical missing gaps (up to -15 pts).
