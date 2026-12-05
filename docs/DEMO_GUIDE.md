# BriefReady Round 2 Demo Guide

**Duration:** 3–4 minutes  
**Presenters:** Abhinav Mohan & Abhishek Singh (Team Runtime Terror)

## Pre-Demo Checklist
1. Start FastAPI backend:
   ```powershell
   cd D:\Runtimeterror\backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
2. Start React frontend:
   ```powershell
   cd D:\Runtimeterror\frontend
   npm.cmd run dev
   ```
3. Open `http://localhost:5173` and verify the green **API Connected** badge in the top bar.

## Step-by-Step Walkthrough Script

1. **Problem Statement & Honest Architecture (30s)**
   - Point out the header bar: BriefReady connects live to FastAPI (`/api/health`) and explicitly discloses `Rule-Based Heuristic Engine v1` (zero paid APIs, deterministic, with a modular `BaseRequirementAnalyzer` interface ready for Gemini later).
2. **Scenario A — Vague Startup Pitch (60s)**
   - Click **On-Demand Marketplace Startup Pitch** in the right sidebar and hit **Analyze Brief**.
   - Highlight the **Readiness Score** (`Insufficient Detail`), the **Unclear Requirements** flags (catching `"like Uber"`, `"ASAP"`, `"tight budget"`, `"payments"` without a gateway, and scope-vs-constraint mismatch), and the **Missing Requirements** (auth, data model, acceptance criteria).
   - Click **Copy All Questions** in the Suggested Clarification Questions panel to show immediate developer utility.
3. **Scenario B — Detailed Brief Comparison (45s)**
   - Click **B2B Client Onboarding Portal** and click **Analyze Brief**.
   - Show the Readiness Score jumping into the green **Ready for Scoping** band, with explicit evidence quotes and rationales under **Confirmed Requirements**.
4. **Scenario C — Document Upload & Report Export (45s)**
   - Switch to **Upload Document**, drop `samples/client-portal-brief.md` (or `samples/requirements-table.csv`), and click **Analyze Brief**.
   - Use the **Unclear** / **Search** filter controls, then click **Export .md** to download a ready-to-share specification report.
