"""Multi-agent orchestration, AI assistant (Gemini/Groq), intelligence, weather & rejection APIs."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.ai.agents.engine import run_orchestrator_workflow, run_rejection_analysis
from app.ai.providers.base import AIProviderError
from app.ai.providers.factory import AIProviderFactory
from app.core.auth import CurrentUser, SettingsDep
from app.core.db import db_session, from_json, new_id, now_iso, row_to_dict
from app.integrations.weather import get_weather_provider
from app.intelligence.engine import (
    calculate_policy_deadline,
    compute_readiness_score,
    detect_contradictions,
    detect_evidence_gaps,
    evaluate_eligibility,
)

router = APIRouter(tags=["Agents & Intelligence"])


class AgentRunRequest(BaseModel):
    claim_id: str
    objective: str = Field(min_length=3, max_length=2000)


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    claim_id: str | None = None
    language: str = Field(default="en", pattern="^(en|hi)$")


@router.post("/agents/run")
def execute_agent_workflow(payload: AgentRunRequest, user: CurrentUser, settings: SettingsDep) -> dict[str, Any]:
    with db_session(settings.db_path) as conn:
        try:
            return run_orchestrator_workflow(
                conn,
                farmer_id=user["id"],
                claim_id=payload.claim_id,
                objective=payload.objective.strip(),
                settings=settings,
            )
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/claims/{claim_id}/agent-runs")
def list_agent_runs(claim_id: str, user: CurrentUser, settings: SettingsDep) -> list[dict]:
    with db_session(settings.db_path) as conn:
        if not conn.execute("SELECT id FROM claims WHERE id = ? AND farmer_id = ?", (claim_id, user["id"])).fetchone():
            raise HTTPException(status_code=404, detail="Claim not found.")
        rows = conn.execute(
            "SELECT * FROM agent_runs WHERE claim_id = ? ORDER BY created_at DESC LIMIT 100",
            (claim_id,),
        ).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        item["tool_arguments"] = from_json(item.get("tool_arguments"), {})
        item["tool_result"] = from_json(item.get("tool_result"), None)
        out.append(item)
    return out


@router.get("/claims/{claim_id}/workflow")
def list_claim_workflows(claim_id: str, user: CurrentUser, settings: SettingsDep) -> list[dict]:
    with db_session(settings.db_path) as conn:
        if not conn.execute("SELECT id FROM claims WHERE id = ? AND farmer_id = ?", (claim_id, user["id"])).fetchone():
            raise HTTPException(status_code=404, detail="Claim not found.")
        rows = conn.execute(
            "SELECT * FROM workflow_states WHERE claim_id = ? ORDER BY created_at DESC LIMIT 20",
            (claim_id,),
        ).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        item["shared_context"] = from_json(item.get("shared_context"), {})
        item["plan"] = from_json(item.get("plan"), [])
        out.append(item)
    return out


@router.get("/agent-runs/recent")
def list_recent_runs_all(user: CurrentUser, settings: SettingsDep) -> list[dict]:
    with db_session(settings.db_path) as conn:
        rows = conn.execute(
            """
            SELECT ar.*, c.claim_reference, c.crop_name FROM agent_runs ar
            JOIN claims c ON c.id = ar.claim_id
            WHERE c.farmer_id = ?
            ORDER BY ar.created_at DESC LIMIT 60
            """,
            (user["id"],),
        ).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        item["tool_arguments"] = from_json(item.get("tool_arguments"), {})
        item["tool_result"] = from_json(item.get("tool_result"), None)
        out.append(item)
    return out


@router.get("/claims/{claim_id}/weather")
def check_claim_weather(claim_id: str, user: CurrentUser, settings: SettingsDep) -> dict[str, Any]:
    with db_session(settings.db_path) as conn:
        claim = row_to_dict(conn.execute("SELECT * FROM claims WHERE id = ? AND farmer_id = ?", (claim_id, user["id"])).fetchone())
        if not claim:
            raise HTTPException(status_code=404, detail="Claim not found.")
        farm = row_to_dict(conn.execute("SELECT * FROM farms WHERE id = ?", (claim["farm_id"],)).fetchone()) if claim["farm_id"] else None
        profile = user.get("profile") or {}
    district = (farm or {}).get("district") or profile.get("district")
    state = (farm or {}).get("state") or profile.get("state")
    provider = get_weather_provider(settings.weather_provider)
    return provider.check_local_weather(district, state, claim.get("damage_date"))


@router.post("/claims/{claim_id}/verify")
def run_full_verification(claim_id: str, user: CurrentUser, settings: SettingsDep) -> dict[str, Any]:
    with db_session(settings.db_path) as conn:
        claim = row_to_dict(conn.execute("SELECT * FROM claims WHERE id = ? AND farmer_id = ?", (claim_id, user["id"])).fetchone())
        if not claim:
            raise HTTPException(status_code=404, detail="Claim not found.")
        farm = row_to_dict(conn.execute("SELECT * FROM farms WHERE id = ?", (claim["farm_id"],)).fetchone()) if claim["farm_id"] else None
        policy = row_to_dict(conn.execute("SELECT * FROM policies WHERE id = ?", (claim["policy_id"],)).fetchone()) if claim["policy_id"] else None
        if policy:
            policy["extracted_conditions"] = from_json(policy.get("extracted_conditions"), {})
        docs = [dict(r) for r in conn.execute("SELECT * FROM documents WHERE claim_id = ?", (claim_id,)).fetchall()]
        evidence = [dict(r) for r in conn.execute("SELECT * FROM evidence_items WHERE claim_id = ?", (claim_id,)).fetchall()]

        gaps = detect_evidence_gaps(docs, evidence, claim, policy)
        contras = detect_contradictions(
            claim,
            farm,
            policy,
            evidence,
            farmer=user.get("profile"),
            documents=docs,
        )
        deadline = calculate_policy_deadline(claim, policy)
        eligibility = evaluate_eligibility(claim, policy, gaps, contras, deadline)
        readiness = compute_readiness_score(gaps, contras, evidence)

        conn.execute(
            "UPDATE claims SET eligibility_status = ?, readiness_score = ?, updated_at = ? WHERE id = ?",
            (eligibility["outcome"], readiness["readiness_score"], now_iso(), claim_id),
        )
    return {
        "gaps": gaps,
        "contradictions": contras,
        "deadline": deadline,
        "eligibility": eligibility,
        "readiness": readiness,
    }


@router.post("/claims/{claim_id}/rejection-analysis")
def analyze_claim_rejection(claim_id: str, user: CurrentUser, settings: SettingsDep) -> dict[str, Any]:
    with db_session(settings.db_path) as conn:
        try:
            return run_rejection_analysis(conn, farmer_id=user["id"], claim_id=claim_id, settings=settings)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/claims/{claim_id}/rejection-analysis")
def list_rejection_analyses(claim_id: str, user: CurrentUser, settings: SettingsDep) -> list[dict]:
    with db_session(settings.db_path) as conn:
        if not conn.execute("SELECT id FROM claims WHERE id = ? AND farmer_id = ?", (claim_id, user["id"])).fetchone():
            raise HTTPException(status_code=404, detail="Claim not found.")
        rows = conn.execute("SELECT * FROM rejection_analyses WHERE claim_id = ? ORDER BY created_at DESC", (claim_id,)).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        item["extracted_reasons"] = from_json(item.get("extracted_reasons"), [])
        item["referenced_clauses"] = from_json(item.get("referenced_clauses"), [])
        item["factual_inconsistencies"] = from_json(item.get("factual_inconsistencies"), [])
        item["missing_evidence"] = from_json(item.get("missing_evidence"), [])
        out.append(item)
    return out


@router.get("/assistant/history")
def assistant_history(user: CurrentUser, settings: SettingsDep) -> list[dict]:
    with db_session(settings.db_path) as conn:
        rows = conn.execute(
            "SELECT id, claim_id, role, content, meta, created_at FROM assistant_messages WHERE farmer_id = ? ORDER BY created_at ASC LIMIT 80",
            (user["id"],),
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("/assistant/chat")
def assistant_chat(payload: AssistantChatRequest, user: CurrentUser, settings: SettingsDep) -> dict[str, Any]:
    """Conversational ClaimSaathi assistant (Gemini/Groq) with persistent history & follow-up questions."""
    profile = user.get("profile") or {}
    context_lines = [f"Farmer: {profile.get('full_name', 'Farmer')}"]
    missing_profile = [
        lbl
        for key, lbl in [("phone_number", "phone number"), ("district", "district"), ("state", "state")]
        if not profile.get(key)
    ]
    if missing_profile:
        context_lines.append(f"Missing farmer profile fields: {', '.join(missing_profile)}")

    should_trigger_workflow = any(
        kw in payload.message.lower()
        for kw in [
            "prepare claim", "run agent", "analyze claim", "check claim",
            "damage", "rainfall", "hail", "drought", "flood",
            "barish", "baarish", "nuksan", "kharab", "barbad", "tabah",
            "fasal", "ole", "sukha", "gehu", "gehun", "dhan",
            "दावा", "नुकसान", "खराब", "बर्बाद", "बारिश", "तैयार",
        ]
    )
    workflow_result = None
    active_claim_id = payload.claim_id

    with db_session(settings.db_path) as conn:
        conn.execute(
            "INSERT INTO assistant_messages (id, farmer_id, claim_id, role, content, meta, created_at) VALUES (?, ?, ?, 'user', ?, NULL, ?)",
            (new_id(), user["id"], active_claim_id, payload.message, now_iso()),
        )
        conn.commit()
        if active_claim_id:
            claim = row_to_dict(conn.execute("SELECT * FROM claims WHERE id = ? AND farmer_id = ?", (active_claim_id, user["id"])).fetchone())
            if claim:
                context_lines.append(
                    f"Active Claim: {claim['claim_reference']} | Crop: {claim['crop_name']} | Cause: {claim['damage_cause']} | Status: {claim['status']} | Readiness: {claim.get('readiness_score')}%"
                )
                if should_trigger_workflow:
                    workflow_result = run_orchestrator_workflow(
                        conn,
                        farmer_id=user["id"],
                        claim_id=claim["id"],
                        objective=payload.message,
                        settings=settings,
                    )

    if workflow_result:
        reply_text = workflow_result["summary"]
        provider_label = "multi_agent_orchestrator"
        with db_session(settings.db_path) as conn:
            conn.execute(
                "INSERT INTO assistant_messages (id, farmer_id, claim_id, role, content, meta, created_at) VALUES (?, ?, ?, 'assistant', ?, ?, ?)",
                (new_id(), user["id"], active_claim_id, reply_text, f"Orchestrator ({workflow_result['steps_executed']} tool steps)", now_iso()),
            )
        return {
            "reply": reply_text,
            "provider": provider_label,
            "workflow_triggered": True,
            "workflow": workflow_result,
        }

    lang_rule = "Reply in simple, warm Hindi (Devanagari script)." if payload.language == "hi" else "Reply in clear, simple English."
    system_instruction = (
        "You are ClaimSaathi, a helpful agricultural insurance assistant for Indian farmers. "
        f"{lang_rule} Always answer 3 things clearly when relevant: (1) What should the farmer do? "
        "(2) What info/documents are missing? (3) What is the next action? "
        "Ask one brief follow-up question if key details (date, crop, district, policy) are missing. "
        "Never invent policy clauses, never claim automatic submission, and never guarantee claim approval."
    )

    ai_factory = AIProviderFactory(settings)
    prompt = "\n".join(context_lines) + f"\n\nFarmer question: {payload.message}"
    try:
        resp = ai_factory.generate(prompt, system_instruction=system_instruction, requires_complex_reasoning=False)
        provider_label = f"{resp.provider}:{resp.model}"
        with db_session(settings.db_path) as conn:
            conn.execute(
                "INSERT INTO assistant_messages (id, farmer_id, claim_id, role, content, meta, created_at) VALUES (?, ?, ?, 'assistant', ?, ?, ?)",
                (new_id(), user["id"], active_claim_id, resp.text, provider_label, now_iso()),
            )
        return {
            "reply": resp.text,
            "provider": provider_label,
            "workflow_triggered": False,
            "workflow": None,
        }
    except AIProviderError as exc:
        fallback = (
            f"Gemini API se abhi response nahi aa paya ({exc}). "
            "Aap claim detail page kholkar verification, gap detection, aur claim draft chala sakte hain."
            if payload.language == "hi"
            else f"AI assistant temporarily unavailable ({exc}). You can still run deterministic gap checks, contradiction detection, and document uploads directly."
        )
        return {
            "reply": fallback,
            "provider": "fallback_notice",
            "workflow_triggered": False,
            "workflow": None,
            "error": str(exc),
        }
