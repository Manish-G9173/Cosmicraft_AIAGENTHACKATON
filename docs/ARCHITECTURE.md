# ClaimSaathi System Architecture

## 1. Purpose and Core Design Principle

ClaimSaathi is an autonomous multi-agent AI system that helps Indian farmers prepare, verify, track, and appeal agricultural insurance claims. It is built around three principles:

1. **Agents orchestrate; backend services enforce.** LLMs understand goals, plan tasks, select tools, and synthesize explanations. Deterministic Python modules and backend services enforce claim lifecycle transitions, authorization, date/numeric checks, and file validation.
2. **Evidence with provenance.** Every extracted fact stores its source document, page reference, extraction method, confidence, and verification status (`VERIFIED`, `CORROBORATED`, `UNVERIFIED`, `CONTRADICTED`, `MISSING`).
3. **Human-in-the-loop safety.** No AI agent can submit a claim externally, fabricate submission confirmations, or guarantee claim approval.

> **Deployment restriction:** Local development only. No cloud hosting or production deployment is executed without explicit authorization (`NOW DEPLOY CLAIMSAATHI`).

## 2. Layered System Architecture

```text
React + TypeScript + Vite Frontend (localhost:5173)
        |  Axios + TanStack Query (JWT auth in Milestone 2+)
        v
FastAPI Backend (127.0.0.1:8000/api/v1)
  ├── api/v1/          HTTP routing, input validation, auth dependencies
  ├── services/        Business logic & claim lifecycle state machine
  ├── intelligence/    Deterministic gap, contradiction, deadline & weather engines
  ├── ai/
  │   ├── agents/      Orchestrator + 6 specialized agents
  │   ├── providers/   AIProvider interface, GeminiProvider, GroqProvider, Factory
  │   └── tools/       Controlled ToolRegistry (allow-listed Pydantic-validated tools)
  ├── integrations/    PyMuPDF/OCR extraction adapters, weather provider interface
  ├── repositories/    Scoped data access layer (user JWT or restricted service-role)
  └── core/            Config, logging, security guards, Supabase client factory
        |
        v
Supabase PostgreSQL + Private Storage (RLS enforced per farmer)
```

## 3. Database Relationships (13 Core Tables)

Drafted in [0001_initial_schema.sql](../supabase/migrations/0001_initial_schema.sql):

- `profiles` (1) → (N) `farms`
- `profiles` (1) → (N) `policies`
- `profiles` (1) → (N) `claims` (linked optionally to `farms.id` and `policies.id`)
- `claims` (1) → (N) `documents` (private storage metadata, separate from extracted facts)
- `claims` (1) → (N) `evidence_items` (linked optionally to `documents.id`)
- `claims` (1) → (N) `verification_results` (deterministic checks)
- `claims` (1) → (N) `workflow_states` (persistent Orchestrator checkpoint)
- `workflow_states` (1) → (N) `agent_tasks` (supports task dependencies via `depends_on_task_id`)
- `claims` (1) → (N) `agent_runs` (immutable tool execution audit log; linked to `workflow_states` and `agent_tasks`)
- `claims` (1) → (N) `claim_tasks` (farmer-facing action items)
- `claims` (1) → (N) `reminders` (policy-specific deadlines)
- `claims` (1) → (N) `rejection_analyses` (rejection letter breakdown & drafts)

All tables enable PostgreSQL Row Level Security (RLS). `agent_runs` allows farmer read-only access; writes are performed by the controlled backend execution engine.

## 4. Multi-Agent Architecture

1. **Orchestrator Agent** — Parses farmer objective, inspects `workflow_states`, plans dynamic `agent_tasks`, delegates work, inspects tool observations, replans when gaps appear, and stops cleanly for user input or approval.
2. **Policy Agent** — Reads uploaded policy documents, extracts coverage conditions, exclusions, clauses, page references, and deadlines in Hindi/English without inventing clauses.
3. **Evidence Agent** — Maps uploaded evidence to requirements, tracks provenance, detects missing evidence and contradictions, assigns verification statuses.
4. **Eligibility Agent** — Evaluates eligibility conditions using deterministic checks + policy context; outputs strictly constrained statuses (`ELIGIBLE_BASED_ON_AVAILABLE_INFORMATION`, `POTENTIALLY_ELIGIBLE`, `INSUFFICIENT_INFORMATION`, `CONDITION_NOT_SATISFIED`).
5. **Claim Agent** — Synthesizes claim summaries, checklists, readiness score (evidence completeness & verification, not approval odds), and structured application drafts.
6. **Monitoring Agent** — Tracks pending tasks, policy-derived deadlines, reminders, and overdue alerts (no universal hardcoded PMFBY deadlines).
7. **Rejection Agent** — Parses rejection letters, links clauses to available evidence, spots factual inconsistencies, and prepares grievance/appeal drafts without legal guarantees.

## 5. Orchestrator Execution Loop

`OBSERVE → UNDERSTAND → PLAN → SELECT AGENT → SELECT TOOL → EXECUTE → VALIDATE → UPDATE STATE → REASSESS → COMPLETE`

Safety controls:
- Hard cap on steps per workflow (`AGENT_MAX_STEPS`, default 12).
- Hard cap on retries per task (`AGENT_MAX_RETRIES`, default 2).
- Explicit pause states (`WAITING_FOR_USER`, `WAITING_FOR_APPROVAL`) so workflows resume from persisted `workflow_states` without losing progress.

## 6. AI Provider Architecture

- `AIProvider` abstract interface defines structured output, function calling, and text generation capabilities.
- `GeminiProvider` (official `google-genai` SDK) handles complex reasoning, policy analysis, planning, structured output, and function calling.
- `GroqProvider` (optional) handles fast lightweight summaries and conversational turns only. No silent downgrade for complex tool-calling/document tasks.
- `AIProviderFactory` reads `AI_PRIMARY_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GROQ_API_KEY`, `GROQ_MODEL` strictly from environment variables.

## 7. Key Technical Risks & Mitigations

| Risk | Mitigation |
| --- | --- |
| Python 3.14 wheel gaps for PyMuPDF / OCR / Pydantic-core | Use installed Python 3.11.9 venv for backend (`py -3.11 -m venv .venv`). |
| Prompt injection inside uploaded PDFs/images | Isolate document text as untrusted data; never pass raw document instructions into system prompts or tool authority. |
| Infinite agent loops or runaway token spend | Enforce `AGENT_MAX_STEPS`, `AGENT_MAX_RETRIES`, and deterministic transition validation. |
| Model quota exhaustion | Clear typed errors surfaced to API/UI; no blind retries. |
| Unverified or fabricated policy deadlines | Extract deadlines from uploaded policy documents with page citations; mark unknown deadlines explicitly. |
| Cross-farmer data leakage | Supabase RLS on every table plus backend authorization checks inside `ToolRegistry`. |
| Tesseract OCR binary missing on Windows | Detect binary availability at runtime in Milestone 3 and return clear setup guidance without crashing API startup. |
