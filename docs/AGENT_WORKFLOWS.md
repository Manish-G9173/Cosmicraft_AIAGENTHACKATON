# ClaimSaathi Agent Workflows & Tool Registry Design

## 1. Execution Loop

Every autonomous workflow runs inside a controlled engine loop (implemented in Milestone 5):

1. **OBSERVE** — Load `workflow_states`, claim metadata, uploaded documents, evidence items, open tasks, and prior `agent_runs`.
2. **UNDERSTAND** — Parse the farmer's goal (Hindi or English) into a structured `GoalIntent`.
3. **PLAN** — Generate or revise ordered `agent_tasks` with explicit dependencies (no single hardcoded path for every scenario).
4. **SELECT AGENT** — Route the next unblocked task to its specialized agent (`policy`, `evidence`, `eligibility`, `claim`, `monitoring`, or `rejection`).
5. **SELECT TOOL** — Choose from tools explicitly allow-listed for that agent.
6. **EXECUTE** — Validate Pydantic arguments + authenticated farmer ownership in `ToolRegistry`, then run the Python function.
7. **VALIDATE** — Verify tool output schema and record an immutable `agent_runs` audit entry.
8. **UPDATE STATE** — Persist `shared_context`, task outcome, and step counter to `workflow_states`.
9. **REASSESS** — Re-plan on gaps/contradictions, handle errors with retry cap, pause on `WAITING_FOR_USER` or `WAITING_FOR_APPROVAL`.
10. **COMPLETE** — Return structured summary, evidence gaps, and next steps.

## 2. Controlled Tool Registry (17 Planned Tools)

Each tool registers: `name`, `description`, `args_schema` (Pydantic), `allowed_agents`, `requires_claim_ownership`, `is_mutating`, `requires_human_approval`.

| Tool | Purpose | Allowed Agents | Mutating |
| --- | --- | --- | --- |
| `get_farmer_profile` | Read authenticated farmer profile | Orchestrator, Eligibility, Claim | No |
| `get_claim_details` | Read authorized claim record | All agents | No |
| `list_claim_documents` | List claim document metadata | Orchestrator, Policy, Evidence, Rejection | No |
| `extract_pdf_text` | Read extracted text/pages for a document | Policy, Evidence, Rejection | No |
| `classify_document` | Classify uploaded file type | Evidence, Policy | Yes |
| `analyze_policy` | Extract clauses, exclusions, deadlines | Policy | Yes |
| `extract_evidence` | Extract atomic facts with provenance | Evidence | Yes |
| `compare_claim_facts` | Compare farmer/claim/policy facts | Evidence, Eligibility, Rejection | No |
| `detect_missing_evidence` | Deterministic gap check | Evidence, Orchestrator | Yes |
| `detect_contradictions` | Deterministic inconsistency check | Evidence, Rejection | Yes |
| `verify_claim_requirements` | Evaluate eligibility rules | Eligibility | Yes |
| `calculate_deadline` | Policy-driven date calculation | Monitoring, Policy | No |
| `create_claim_task` | Create farmer action task | Orchestrator, Evidence, Monitoring | Yes |
| `generate_claim_draft` | Draft application summary & checklist | Claim | Yes |
| `update_claim_status` | Request backend-validated transition | Orchestrator, Claim (backend-enforced!) | Yes |
| `save_agent_execution` | Persist immutable execution record | Engine (internal) | Yes |
| `create_reminder` | Schedule deadline reminder | Monitoring | Yes |

### Hard Restrictions
- No arbitrary SQL execution tool.
- No shell/code execution tool.
- `SUBMITTED` status cannot be triggered by any agent; it requires verified external confirmation and farmer approval.
