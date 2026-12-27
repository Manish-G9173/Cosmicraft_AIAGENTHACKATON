# ClaimSaathi

### A claim-preparation workspace for India's crop-insurance journey

Crop-loss reporting can mean searching across policy papers, land records, loss evidence, and deadlines while trying to understand what to do next. ClaimSaathi brings those records into one place, checks for discrepancies, and helps a farmer prepare information for review before contacting an insurer or official channel.

Built for the **Cosmicraft AI Agent Hackathon** with **Codex**.

**Live app:** [cosmicraft-aiagenthackaton.vercel.app](https://cosmicraft-aiagenthackaton.vercel.app/)

## Try the demo

1. Open the live app and choose **Launch Demo Farmer Workspace** on the landing page.
2. Open the first synthetic claim and review **Check before you submit**. Its sample land record deliberately disagrees with the claim on area and cause of loss.
3. Open the **Verify & Portal Sheet** tab to inspect the sourced comparisons and 24-field copy sheet.
4. Run **AI Agents** with a request such as "Check the evidence and help me prepare this claim." Review the ordered plan, each step's reason, and the final summary.
5. Open the second synthetic claim and choose **Rejection & Appeal** to review a rejection analysis and draft.

The landing page demo button calls the backend demo-login endpoint. `ALLOW_DEMO_LOGIN` controls whether that endpoint accepts the login and whether the backend seeds demo data at startup. The code defaults this setting to `true`. Set `ALLOW_DEMO_LOGIN=false` to disable demo login and startup seeding; the landing page still displays the button to signed-out visitors, but the backend will reject it and the page will show that the demo is unavailable. Use ordinary registration or sign-in when demo login is disabled.

## What it does

- **Gemini-planned workflow:** One Gemini call receives the farmer's request and compact claim state, then returns an ordered JSON tool plan with a short reason per step. Python validates the intent, reasons, tool allow-list, and step limits. Required missing-evidence and deadline checks are enforced in Python.
- **Gemini-written summary:** After tools finish, a separate Gemini call writes a short summary in the request's language using only verified tool results. Both calls have a 20-second timeout. If planning fails, the workflow uses the fixed backup plan; if summarization fails, it shows the rule-based summary with **AI summary unavailable**.
- **Cross-document checks:** The claim page compares farmer name, crop, area, Khasra, policy number, IFSC, loss-to-intimation delay, and cause of loss across claim, farm, policy, and uploaded-document records where available. Results include source values and show Match, Mismatch, Warning, or Missing. Cause terms are grouped into common peril types such as pest/disease, hail, drought, and rain/flood. Unknown values are not filled in.
- **24-field portal preparation sheet:** The claim workspace presents values found in records alongside portal-only instructions for items that need farmer action, such as OTP, estimated loss percentage, Aadhaar/e-KYC, and a fresh geo-tagged photo. It does not create Aadhaar, loss percentages, or unmasked bank numbers.
- **Policy PDF extraction:** Deterministic rules extract explicitly printed policy details such as scheme, policy number, intimation window, coverage dates, sum insured, covered risks, and exclusions. When a claim has no linked policy, uploading a policy document can create and link a policy from the extracted information. The parser does not invent clauses.
- **Rainfall context:** A Recharts card can display a seven-day historical window from Open-Meteo around the incident date for supported districts. The chart can be unavailable when the district is unmapped, the date is invalid, or the service is offline. District-level weather cannot prove damage to an individual field.
- **Photo inspection:** The **AI Inspect** action sends a claim-attached JPEG or PNG to Gemini for a concise visual observation, quality note, and evidence tip. The observation is stored as unverified evidence and explicitly is not definitive proof.
- **Rejection review:** The Rejection & Appeal workspace compares rejection reasons with recorded claim facts and prepares a grievance or appeal draft for the farmer to review. It does not file or send the draft.
- **Hindi and voice:** The landing page offers English and Hindi, and the app uses a preferred language for supported surfaces. The assistant includes browser speech recognition and text-to-speech controls where the browser supports them.
- **Follow-up drafts:** `POST /api/v1/agent/tick` checks stale claims and creates at most one in-app follow-up task per claim. The task is labelled **Drafted automatically, not sent**. Normal mode uses the configured stale-day threshold (seven days by default); `CRON_DEMO_MODE=true` uses a two-minute threshold. The endpoint requires `X-Cron-Secret` matching `CRON_SECRET` and must be called by a cron service or manually; this repository does not run a background scheduler.

## Agent flow

```mermaid
flowchart LR
    A[Farmer request and claim state] --> B[Gemini proposes ordered JSON tools and reasons]
    B --> C[Python validates the plan and allow-list]
    C --> D[Tools inspect the saved claim and documents]
    D --> E[Python runs required deadline and evidence checks]
    E --> F[Gemini summarizes verified results]
    B -. failure .-> G[Fixed backup plan]
    F -. failure .-> H[Rule-based summary]
    G --> D
```

Gemini proposes a plan and later writes the farmer-facing summary; Python controls which tools can run, performs deterministic checks, and validates the model outputs. The model does not change rule results or submit claims.

## Architecture and stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, and Recharts.
- **API:** FastAPI and Pydantic, with the Google `google-genai` client for Gemini features.
- **Claim intelligence:** Python rules for evidence gaps, deadlines, eligibility, contradictions, reconciliation, and policy metadata extraction.
- **Data and files:** SQLite and backend-local upload storage in the current runtime. Supabase schema files are groundwork; they are not the current app's persistence layer.
- **Integrations:** Open-Meteo archive for historical weather; browser APIs for speech recognition and speech playback.

## Run locally

Use Python 3.11 or later and Node.js/npm. Start the API and frontend in separate terminals.

### Backend

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Gemini planning, summaries, and photo inspection require `GEMINI_API_KEY` and `GEMINI_MODEL` in the local backend environment. Without Gemini, the orchestrator uses its backup plan and rule-based summary; photo inspection is unavailable. Keep credentials in local environment files and out of commits and frontend `VITE_*` variables.

Start the API from the `backend` directory:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend initializes its SQLite schema and upload directory on startup. When `ALLOW_DEMO_LOGIN` is enabled, it also seeds the synthetic demo workspace. API documentation is available at `http://127.0.0.1:8000/docs`.

### Frontend

In a second terminal:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open `http://localhost:5173`. The example frontend configuration points to the local API at `http://127.0.0.1:8000/api/v1`.

For local follow-up demonstration, configure `CRON_SECRET` and set `CRON_DEMO_MODE=true` in the backend environment. After a claim has been unchanged for two minutes, call `POST /api/v1/agent/tick` with the matching `X-Cron-Secret` header. Do not put the secret in this README, source control, or a public frontend variable.

## Synthetic data and limitations

- The built-in farmer, farm, policy, claims, and sample PDFs are synthetic examples. The first claim includes a deliberate area and cause mismatch; the second is a synthetic rejection example. None is a real farmer record or official insurer/government document.
- Policy extraction and reconciliation depend on text the document parser can read. Poor scans or unsupported formats can leave values missing; a Match means only that available values agree under implemented rules.
- Gemini observations and summaries can be unavailable or wrong. Photo inspection is not definitive proof, and weather records are district-level context only.
- ClaimSaathi is **not an official PMFBY service**, is not affiliated with a government department or insurer, and does not directly submit claims, appeals, or follow-up messages. It cannot guarantee eligibility, payment, or approval. Farmers must verify details and complete any official filing themselves at [pmfby.gov.in](https://pmfby.gov.in/) or through the appropriate official channel.
- The current deployment uses SQLite and local file storage. Free hosting with ephemeral storage may reset database data and uploaded files after a restart or redeploy.
