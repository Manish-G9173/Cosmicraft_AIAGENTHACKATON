# ClaimSaathi

### A farmer-first claim preparation copilot for crop insurance

ClaimSaathi turns a farmer's claim request and available records into a clearer next step: an AI-planned workflow, deterministic checks, and a source-backed summary. It is built for Cosmicraft Labs' [AI Agent Hackathon 2026](https://unstop.com/hackathons/ai-agent-hackathon-2026-cosmicraft-labs-1852831), addressing a practical gap in the crop-insurance journey: important evidence, policy deadlines, and claim details can be spread across forms and documents, making inconsistencies hard to spot before a farmer acts.

> **Live demo:** [ClaimSaathi on Vercel](https://cosmicraft-aiagenthackaton.vercel.app/)

## What ClaimSaathi does

- Organizes crop-loss claims, policies, uploaded documents, evidence gaps, and deadlines in one workspace.
- Lets a farmer ask for a claim-related action in English or Hindi and starts a bounded, tool-based agent workflow.
- Checks claim facts against linked farm and policy records and extracted document text.
- Shows sourced **Match**, **Mismatch**, or **Missing** results in a “Check before you submit” card.
- Creates claim preparation tasks, reminders, draft letters, and downloadable readiness reports for farmer review.
- Can draft an in-app follow-up for an inactive claim. The draft is visible to the farmer and is **never sent**.

ClaimSaathi is a preparation and review tool. It does not submit a claim to an insurer or promise an outcome.

## Demo walkthrough

1. Open the live app, choose **Try Live Demo** or **Launch Demo Farmer Workspace**, and enter the synthetic farmer workspace.
2. Open claim **CS-DEMO-2026-001**. Review its deadline and readiness, then inspect **Check before you submit**. The synthetic land record deliberately reports a different area and hail as the cause of loss, while the claim says heavy rainfall and waterlogging.
3. Run **AI Agents** with a request such as “What should I check before I report this loss?” Review the ordered plan, reasons, tool results, and final summary. The plan shows **Planned by Gemini** when Gemini succeeds or **Backup plan** when it does not.
4. Open **CS-DEMO-2026-002** to see the separate synthetic rejected-claim example and review the recorded rejection information.
5. To demonstrate an automatic follow-up draft, enable the two-minute demo mode as described below, wait until a claim has had no update for two minutes, then trigger the authenticated tick endpoint. The resulting task appears on the claim page as **Drafted automatically, not sent**.

### Follow-up demo mode

The backend exposes `POST /api/v1/agent/tick`. It requires an `X-Cron-Secret` header matching the backend's `CRON_SECRET`. On each tick it looks for inactive claims, creates at most one follow-up draft per claim, and skips duplicates. In regular mode, the inactivity threshold is seven days by default (`CRON_FOLLOWUP_STALE_DAYS`).

For a demo, set `CRON_DEMO_MODE=true` and a private `CRON_SECRET` in `backend/.env`, restart the backend, and wait two minutes after the claim's last update before invoking the endpoint with that secret in the header. Demo mode changes the inactivity threshold to 120 seconds; it does not run a scheduler by itself. Use a cron caller or send the request manually. The generated follow-up stays in the app and is not sent to anyone.

## How the agent flow works

```mermaid
flowchart LR
    A[Farmer request + claim state] --> B[Gemini returns ordered JSON plan]
    B --> C[Python validates intent, tools, reasons, and limits]
    C --> D[Allow-listed tools run]
    D --> E[Python evidence, mismatch, and deadline rules]
    D --> F[Verified tool results]
    F --> G[Gemini writes short farmer-facing summary]
    C -. timeout or invalid response .-> H[Fixed backup plan]
    G -. summary failure .-> I[Rule-based summary]
    H --> D
```

Gemini receives the farmer's request and a compact claim state and makes one planning call. It returns the chosen tools, their order, and a short reason for each. Python validates the JSON, rejects tools outside the existing allow-list, and enforces required evidence and deadline checks. The allowed tools then run against the claim data; Python performs the rule-based checks. After execution, a separate Gemini call writes a summary in the request's language using only successful, verified tool results. Each Gemini request has a 20-second timeout. If planning fails, the workflow uses the fixed backup plan; if summarization fails, the interface shows the rule-based summary with **AI summary unavailable**. A model response never changes the Python validation rules.

### “Check before you submit” mismatch check

The existing `detect_contradictions` engine compares the available values and shows where each came from. It checks:

| Check | Compared sources |
| --- | --- |
| Farmer name | Farmer profile and uploaded documents |
| Crop | Claim, linked policy, and uploaded documents |
| Affected and insured area | Claim, farm, linked policy, and uploaded documents |
| Khasra number | Farm record and uploaded documents |
| Policy number | Linked policy and uploaded documents |
| Cause of loss | Claim and uploaded documents |

Cause phrases are grouped for common categories such as pests, hail, drought, and rain or waterlogging before comparison. A value the engine cannot find is shown as **Missing**. The card does not fill in unknown facts; each displayed value retains its source. These checks help surface records to review and are not an official verification or adjudication.

## Architecture

```mermaid
flowchart TB
    U[Farmer in browser] <--> FE[React + TypeScript SPA]
    FE <--> API[FastAPI REST API]
    API <--> DB[(SQLite database)]
    API <--> FS[Local uploaded files]
    API --> ORCH[Python workflow orchestrator]
    ORCH <--> G[Google Gemini]
    ORCH --> TOOLS[Validated tool registry]
    TOOLS --> RULES[Deterministic evidence, deadline, and consistency rules]
```

The frontend is a Vite single-page app. The FastAPI backend handles accounts, claims, documents, and workflow endpoints. A Python orchestrator validates and executes tools against the local SQLite-backed workspace; file uploads are stored on the backend. Supabase schema and migration files are included as groundwork, but the current app runtime uses SQLite and local file storage.

## Tech stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Axios.
- **Backend:** Python 3.11+, FastAPI, Pydantic, Uvicorn.
- **Agent model:** Google Gemini via `google-genai`, with bounded JSON planning and summarization plus a Python backup path.
- **Rules and persistence:** Python claim-intelligence functions, Pydantic-validated tool registry, SQLite, local document storage.
- **Document handling:** PyMuPDF, Pillow, and optional Tesseract OCR integration.
- **Tests:** pytest.

## Run locally

### Backend (PowerShell)

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

To enable Gemini planning and summaries, set `GEMINI_API_KEY` and `GEMINI_MODEL` in `backend/.env`. They are optional for local exploration: if Gemini is unavailable or unconfigured, the workflow uses its backup plan and rule-based summary. Keep real credentials in local environment files; never commit them or put private values in frontend `VITE_*` variables.

Start the API from the `backend` directory:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API initializes the SQLite database, local upload folder, and synthetic demo workspace on startup. Interactive API docs are at `http://127.0.0.1:8000/docs`; health is at `http://127.0.0.1:8000/api/v1/health`.

### Frontend (second PowerShell terminal)

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open `http://localhost:5173`. The frontend template points to the local API at `http://127.0.0.1:8000/api/v1`.

## Synthetic and simulated data

- The built-in demo farmer, farm, policy, claims, and documents are synthetic and labelled in the app or document text. They are not real farmer records or official policy/insurer documents.
- The sample land record intentionally contains an area mismatch and a different cause of loss to demonstrate sourced comparisons.
- Demo-mode follow-ups use an accelerated two-minute inactivity threshold. The endpoint drafts an in-app task; no message is sent and no background scheduler is configured by this repository.
- External AI output depends on Gemini configuration and availability. The fixed plan and Python rules provide a fallback, but they do not turn synthetic inputs into verified real-world facts.

## Limitations

- ClaimSaathi is **not an official PMFBY service** and is not affiliated with a government department, insurer, or claims authority.
- It does **not** submit claims, appeals, or follow-up messages to insurers or government systems. The farmer must review the information and use the appropriate official channel.
- A **Match** result only means the available recorded values agree under the implemented comparison rules. It does not establish that a source document is genuine or that a claim is eligible.
- Extracted document text may be incomplete, especially for poor-quality scans or photos. Missing values mean “not found in the available records,” not proof that the fact does not exist.
- Current persistence is SQLite and local file storage. A free host with ephemeral storage may reset database rows and uploaded files after a restart or redeploy.
- Gemini can time out or be unavailable. In that case the app uses the backup plan or rule-based summary; model output is not a substitute for insurer or official review.

## Built with Codex

OpenAI Codex was used as a coding assistant during development. The implemented behavior described above is based on the project code; Codex does not make claim decisions or submit anything on a farmer's behalf.
