# ClaimSaathi Development Status

**Active Phase:** Full Local Application v1.0 (A–Z Farmer Portal + Multi-Agent Gemini Engine)
**Deployment Status:** Local development ONLY (no deployment executed)

## Completed & Running Locally
- **Backend (`http://127.0.0.1:8000`):**
  - FastAPI + SQLite (`backend/claimsaathi.db`, 13 core tables + `auth_users` + `audit_events`). Supabase/PostgreSQL schema preserved in `supabase/migrations/0001_initial_schema.sql`.
  - Auth: Salted PBKDF2 password hashing + HMAC-SHA256 bearer tokens (`/auth/register`, `/auth/login`, `/auth/demo-login`, `/auth/me`).
  - CRUD: Profile/onboarding, Farms, Policies, Claims, Documents, Tasks, Reminders, Dashboard Summary.
  - Strict claim lifecycle state machine (`app/services/lifecycle.py`): AI agents cannot auto-approve or transition to `SUBMITTED`; `SUBMITTED` requires verified confirmation ref.
  - Document Intelligence (`app/integrations/document_parser.py`): magic-byte validation (`PDF`/`JPG`/`PNG`), private disk storage, PyMuPDF text/page extraction, Pillow + optional Tesseract OCR fallback, prompt-injection fencing.
  - Deterministic Intelligence (`app/intelligence/engine.py`): Evidence Gap Detector, Contradiction Detector, Policy Deadline Engine, Eligibility Evaluator, Readiness Scorer (completeness only, not approval probability).
  - Weather Corroboration (`app/integrations/weather.py`): Open-Meteo archive API interface with offline fallback and explicit field-level disclaimer.
  - AI Provider Layer (`app/ai/providers/`): `GeminiProvider` using official `google-genai` Interactions API (`gemini-4-hydrogen` configured ONLY in gitignored `backend/.env`), optional `GroqProvider`, `AIProviderFactory`.
  - Controlled Tool Registry (`app/ai/tools/registry.py`): All 17 exact tools with Pydantic validation, per-agent allow-lists, farmer ownership checks, immutable `agent_runs` logging.
  - Multi-Agent Engine (`app/ai/agents/engine.py`): Orchestrator + Policy + Evidence + Eligibility + Claim + Monitoring + Rejection agents with bounded loop, dynamic planning, Hindi/English intent handling, and appeal drafting.
  - Idempotent Synthetic Demo Seeder (`app/services/demo_seed.py`): Seeds demo farmer (`demo@claimsaathi.local`), farm, PMFBY-style synthetic policy, 2 claims (active wheat rainfall + rejected hailstorm), and 3 real synthetic PDFs.
- **Frontend (`http://127.0.0.1:5173`):**
  - Landing Page, Auth Page (Login/Register/1-Click Demo Login), Responsive Bilingual Portal (`EN` / `हिंदी`), Dashboard, Farms & Policies, Claims List, Create Claim (with Voice input), 6-Tab Claim Workspace (Overview & Draft + Human Approval Gate + Run Autonomous Agents, Documents, Evidence & Gaps + Weather, Policy & Eligibility, Real Agent Activity Timeline, Rejection & Appeal Draft), Gemini AI Assistant (Voice Mic + TTS), Tasks & Reminders, Profile & Settings, API Status Diagnostics.

## Verified Test & Live Check Results
- `pytest`: **15/15 passed in 0.81s** (`test_config.py`, `test_health.py`, `test_full_workflows.py`).
- Live Gemini API check (`gemini-4-hydrogen`): **PASS** (`LIVE_GEMINI=OK gemini-4-hydrogen 'ClaimSaathi Gemini check OK.'`).
- Frontend `eslint`: **PASS** (0 errors, 0 warnings).
- Frontend `vite build`: **PASS** (`dist/` built in 2.87s).
- Live stack smoke test: `HEALTH_GEMINI=True CLAIMS=2 MISSING=9 DEMO=True FE=200`.
- Secret leak scan: **PASS** (key stored exclusively in gitignored `backend/.env`).
