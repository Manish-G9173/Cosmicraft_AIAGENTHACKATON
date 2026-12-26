# ClaimSaathi API Reference

Base URL (local development): `http://127.0.0.1:8000`
Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

## Milestone 1 Endpoints

### `GET /`
Returns basic service identity, current milestone, and links to health/docs endpoints.

### `GET /api/v1/health`
Liveness check. Always returns HTTP `200` when the FastAPI server is running. Never exposes API keys or secrets.

Response fields:
- `status`: `"ok"`
- `service`: string
- `version`: string
- `environment`: `"development" | "testing" | "production"`
- `timestamp`: ISO-8601 UTC timestamp
- `milestone`: current milestone label
- `deployment_mode`: `"local_only"`
- `primary_ai_provider`: `"gemini" | "groq"`
- `supabase_configured`: boolean
- `gemini_configured`: boolean
- `groq_configured`: boolean

### `GET /api/v1/health/ready`
Non-secret subsystem readiness breakdown across API server, Supabase database, local document storage, Gemini provider, Groq provider, and weather corroboration interface. Also reports configured guardrail limits (`agent_max_steps`, `agent_max_retries`, `max_upload_size_mb`).

## Planned Endpoints (Milestones 2–6)

- Milestone 2: `/api/v1/auth/*`, `/api/v1/profiles/*`, `/api/v1/farms/*`, `/api/v1/claims/*`
- Milestone 3: `/api/v1/documents/*`, `/api/v1/policies/*`
- Milestone 4: `/api/v1/claims/{id}/verify`, `/api/v1/claims/{id}/readiness`, `/api/v1/claims/{id}/gaps`
- Milestone 5: `/api/v1/agents/runs`, `/api/v1/claims/{id}/workflow/*`
- Milestone 6: `/api/v1/claims/{id}/draft`, `/api/v1/claims/{id}/approve`, `/api/v1/reminders/*`, `/api/v1/rejections/*`
