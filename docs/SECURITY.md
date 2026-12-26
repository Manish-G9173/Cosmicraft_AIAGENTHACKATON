# ClaimSaathi Security & Safety Guidelines

## 1. Secrets Management
- Store all credentials (`GEMINI_API_KEY`, `GROQ_API_KEY`, `SUPABASE_SERVICE_ROLE_KEY`) exclusively in `backend/.env` (gitignored).
- Never expose private keys in `frontend/.env*` (`VITE_*` variables are bundled into client JS).
- Never log secret values or return them in health/error payloads.
- If a credential is ever pasted into chat, logs, or version control, rotate it promptly.

## 2. Authentication, Authorization & Isolation
- Supabase Auth JWT verification on all farmer API routes (Milestone 2).
- PostgreSQL Row Level Security (RLS) enabled on all 13 tables (`auth.uid()` scoping).
- Private Supabase Storage bucket (`claim-documents`, `public = false`) for uploaded documents.

## 3. Agent & Tool Safety
- All agent tool calls flow through `ToolRegistry` with Pydantic argument validation, agent allow-listing, and ownership checks.
- Uploaded PDFs and images are treated as **untrusted input**; embedded instructions attempting to alter permissions or workflows are ignored.
- Maximum execution steps (`AGENT_MAX_STEPS`) and retries (`AGENT_MAX_RETRIES`) prevent infinite loops.
- Claim lifecycle transitions are strictly enforced by backend services, never directly by LLM output.
- Human-in-the-loop approval is mandatory before irreversible/external actions.

## 4. API & Upload Hardening
- Explicit CORS origin allow-list (no wildcards).
- Security headers middleware (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
- Strict MIME/extension allow-list (`PDF`, `JPG`, `JPEG`, `PNG`) and size limit (`MAX_UPLOAD_SIZE_MB`, default 10 MB) enforced in Milestone 3.
- Detailed stack traces suppressed when `APP_ENV=production`.
