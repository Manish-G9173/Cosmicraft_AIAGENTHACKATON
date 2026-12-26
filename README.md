# ClaimSaathi

Autonomous Multi-Agent AI System for Agricultural Insurance Claim Intelligence (India).

> **Important Notice:** ClaimSaathi assists Indian farmers with claim preparation, document verification, and management. It does **not** replace insurance authorities, submit claims automatically without farmer approval, or guarantee claim approval.
>
> **Local Development Only:** This project is configured strictly for local development and testing. No deployment actions are performed or configured.

## Architecture Overview

ClaimSaathi is a modular monorepo:

- `frontend/` — React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Axios, Lucide React
- `backend/` — FastAPI, Pydantic v2, Python 3.11+ (structured for AI agents, tool registry, deterministic verification engines, and Supabase integration)
- `supabase/migrations/` — PostgreSQL schema drafts and Row Level Security (RLS) policies
- `docs/` — Architecture, API, Agent Workflows, and Security documentation

## Current Status

See [DEVELOPMENT_STATUS.md](./DEVELOPMENT_STATUS.md) for active milestone progress, architectural decisions, known issues, and verified test results.

## Local Quick Start (Windows PowerShell)

### 1. Backend Setup

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend Setup

In a second PowerShell terminal:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
npm run dev
```

### 3. Verify Health Connectivity

- Backend API health: `http://127.0.0.1:8000/api/v1/health`
- Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`
- Frontend status view: `http://localhost:5173`

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API Reference](docs/API.md)
- [Agent Workflows](docs/AGENT_WORKFLOWS.md)
- [Security](docs/SECURITY.md)
