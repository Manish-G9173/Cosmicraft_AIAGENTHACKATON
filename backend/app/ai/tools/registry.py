"""Controlled Tool Registry implementing all 17 ClaimSaathi agent tools.

Every tool validates arguments with Pydantic, verifies per-agent permissions,
enforces farmer ownership, and records an immutable row in agent_runs.
"""

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.ai.providers.base import AIProviderError
from app.ai.providers.factory import AIProviderFactory
from app.core.config import Settings
from app.core.db import from_json, new_id, now_iso, row_to_dict, to_json
from app.integrations.document_parser import (
    classify_document_deterministic,
    extract_document_content,
    fence_untrusted_document_text,
)
from app.intelligence.engine import (
    calculate_policy_deadline,
    compute_readiness_score,
    detect_contradictions,
    detect_evidence_gaps,
    evaluate_eligibility,
)
from app.services.lifecycle import InvalidTransitionError, transition_claim_status


class ToolExecutionError(RuntimeError):
    """Raised when a tool call is denied, invalid, or fails safely."""


@dataclass
class ToolContext:
    conn: sqlite3.Connection
    farmer_id: str
    claim_id: str
    workflow_state_id: str | None
    agent_task_id: str | None
    agent_name: str
    settings: Settings
    ai_factory: AIProviderFactory
    use_llm: bool = True


@dataclass
class ToolSpec:
    name: str
    description: str
    args_model: type[BaseModel]
    allowed_agents: set[str]
    is_mutating: bool
    handler: Callable[[ToolContext, Any], dict[str, Any]]


# --- Pydantic Tool Argument Schemas ---

class EmptyArgs(BaseModel):
    pass


class ClaimScopedArgs(BaseModel):
    claim_id: str | None = None


class DocumentIdArgs(BaseModel):
    document_id: str


class CreateTaskArgs(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = ""
    priority: str = Field(default="HIGH", pattern="^(LOW|MEDIUM|HIGH|CRITICAL)$")
    due_date: str | None = None


class UpdateStatusArgs(BaseModel):
    target_status: str
    reason: str = ""


class CreateReminderArgs(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    message: str = ""
    remind_at: str
    source_clause: str | None = None


class SaveExecutionArgs(BaseModel):
    agent_name: str
    input_summary: str
    selected_tool: str | None = None
    tool_arguments: dict[str, Any] = Field(default_factory=dict)
    tool_result: dict[str, Any] | None = None
    execution_status: str = "SUCCEEDED"
    error_information: str | None = None


# --- Internal Helpers ---

def _load_authorized_claim(ctx: ToolContext, claim_id: str | None = None) -> dict[str, Any]:
    cid = claim_id or ctx.claim_id
    row = row_to_dict(
        ctx.conn.execute(
            "SELECT * FROM claims WHERE id = ? AND farmer_id = ?",
            (cid, ctx.farmer_id),
        ).fetchone()
    )
    if not row:
        raise ToolExecutionError("Claim not found or unauthorized.")
    return row


def _load_farm(ctx: ToolContext, farm_id: str | None) -> dict[str, Any] | None:
    if not farm_id:
        return None
    return row_to_dict(
        ctx.conn.execute(
            "SELECT * FROM farms WHERE id = ? AND farmer_id = ?",
            (farm_id, ctx.farmer_id),
        ).fetchone()
    )


def _load_policy(ctx: ToolContext, policy_id: str | None) -> dict[str, Any] | None:
    if not policy_id:
        return None
    row = row_to_dict(
        ctx.conn.execute(
            "SELECT * FROM policies WHERE id = ? AND farmer_id = ?",
            (policy_id, ctx.farmer_id),
        ).fetchone()
    )
    if row:
        row["extracted_conditions"] = from_json(row.get("extracted_conditions"), {})
    return row


def _load_docs(ctx: ToolContext, claim_id: str) -> list[dict[str, Any]]:
    rows = ctx.conn.execute(
        "SELECT * FROM documents WHERE claim_id = ? AND farmer_id = ? ORDER BY created_at DESC",
        (claim_id, ctx.farmer_id),
    ).fetchall()
    return [dict(r) for r in rows]


def _load_evidence(ctx: ToolContext, claim_id: str) -> list[dict[str, Any]]:
    rows = ctx.conn.execute(
        "SELECT * FROM evidence_items WHERE claim_id = ? ORDER BY extracted_at DESC",
        (claim_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def _load_farmer_profile(ctx: ToolContext) -> dict[str, Any]:
    return row_to_dict(
        ctx.conn.execute("SELECT * FROM profiles WHERE id = ?", (ctx.farmer_id,)).fetchone()
    ) or {}


# --- 17 Real Tool Implementations ---

def tool_get_farmer_profile(ctx: ToolContext, _args: EmptyArgs) -> dict[str, Any]:
    profile = row_to_dict(
        ctx.conn.execute("SELECT * FROM profiles WHERE id = ?", (ctx.farmer_id,)).fetchone()
    )
    if not profile:
        raise ToolExecutionError("Farmer profile not found.")
    return {"profile": profile}


def tool_get_claim_details(ctx: ToolContext, args: ClaimScopedArgs) -> dict[str, Any]:
    claim = _load_authorized_claim(ctx, args.claim_id)
    farm = _load_farm(ctx, claim.get("farm_id"))
    policy = _load_policy(ctx, claim.get("policy_id"))
    return {"claim": claim, "farm": farm, "policy": policy}


def tool_list_claim_documents(ctx: ToolContext, args: ClaimScopedArgs) -> dict[str, Any]:
    claim = _load_authorized_claim(ctx, args.claim_id)
    docs = _load_docs(ctx, claim["id"])
    return {
        "count": len(docs),
        "documents": [
            {
                "id": d["id"],
                "original_filename": d["original_filename"],
                "document_type": d["document_type"],
                "extraction_status": d["extraction_status"],
                "extraction_confidence": d["extraction_confidence"],
                "mime_type": d["mime_type"],
            }
            for d in docs
        ],
    }


def tool_extract_pdf_text(ctx: ToolContext, args: DocumentIdArgs) -> dict[str, Any]:
    doc = row_to_dict(
        ctx.conn.execute(
            "SELECT * FROM documents WHERE id = ? AND farmer_id = ?",
            (args.document_id, ctx.farmer_id),
        ).fetchone()
    )
    if not doc:
        raise ToolExecutionError("Document not found or unauthorized.")
    if doc.get("extracted_text"):
        return {
            "document_id": doc["id"],
            "filename": doc["original_filename"],
            "method": doc.get("extraction_method"),
            "text_preview": doc["extracted_text"][:2500],
            "pages": from_json(doc.get("pages_json"), []),
        }
    full_path = ctx.settings.upload_path / doc["storage_path"]
    result = extract_document_content(full_path, doc["mime_type"])
    ctx.conn.execute(
        """
        UPDATE documents
        SET extraction_status = ?, extraction_method = ?, extraction_confidence = ?,
            extracted_text = ?, pages_json = ?, updated_at = ?
        WHERE id = ? AND farmer_id = ?
        """,
        (
            result["status"], result["method"], result["confidence"],
            result["text"], to_json(result["pages"]), now_iso(),
            doc["id"], ctx.farmer_id,
        ),
    )
    return {
        "document_id": doc["id"],
        "filename": doc["original_filename"],
        "status": result["status"],
        "method": result["method"],
        "text_preview": result["text"][:2500],
        "note": result["note"],
    }


def tool_classify_document(ctx: ToolContext, args: DocumentIdArgs) -> dict[str, Any]:
    doc = row_to_dict(
        ctx.conn.execute(
            "SELECT * FROM documents WHERE id = ? AND farmer_id = ?",
            (args.document_id, ctx.farmer_id),
        ).fetchone()
    )
    if not doc:
        raise ToolExecutionError("Document not found or unauthorized.")
    doc_type, conf = classify_document_deterministic(
        doc["original_filename"], doc.get("extracted_text") or ""
    )
    ctx.conn.execute(
        "UPDATE documents SET document_type = ?, updated_at = ? WHERE id = ?",
        (doc_type, now_iso(), doc["id"]),
    )
    return {"document_id": doc["id"], "document_type": doc_type, "confidence": conf}


def tool_analyze_policy(ctx: ToolContext, args: ClaimScopedArgs) -> dict[str, Any]:
    claim = _load_authorized_claim(ctx, args.claim_id)
    policy = _load_policy(ctx, claim.get("policy_id"))
    if not policy:
        return {
            "status": "NO_POLICY_LINKED",
            "summary": "No policy linked to this claim yet. Ask farmer to upload or attach an insurance policy.",
        }
    cond = policy.get("extracted_conditions") or {}
    docs = [d for d in _load_docs(ctx, claim["id"]) if d["document_type"] == "POLICY_DOCUMENT"]

    ai_explanation = None
    ai_source = "deterministic_policy_parser"
    if ctx.use_llm and docs and ctx.ai_factory.gemini.is_configured():
        fenced = fence_untrusted_document_text(docs[0]["original_filename"], docs[0].get("extracted_text") or "")
        prompt = (
            "You are ClaimSaathi Policy Agent. Summarize the coverage risks, exclusions, deadlines, "
            "and required documents in 4 concise plain-language bullet points (English + short Hindi gist). "
            "Do NOT invent any clauses not present in the document. Never guarantee approval.\n\n"
            f"{fenced}"
        )
        try:
            resp = ctx.ai_factory.generate(prompt, requires_complex_reasoning=True)
            ai_explanation = resp.text
            ai_source = f"{resp.provider}:{resp.model}"
        except AIProviderError as exc:
            ai_explanation = f"AI explanation temporarily unavailable ({exc}). Using structured clauses below."

    return {
        "status": "ANALYZED",
        "policy_number": policy.get("policy_number"),
        "scheme_name": policy.get("scheme_name"),
        "coverage_window": f"{policy.get('coverage_start_date')} to {policy.get('coverage_end_date')}",
        "conditions": cond,
        "explanation": ai_explanation or (
            f"Policy {policy.get('policy_number')} covers {', '.join(cond.get('coverage_risks', [])[:2])}. "
            f"Notification window: {cond.get('intimation_window_hours', 'Unspecified')} hours."
        ),
        "source": ai_source,
    }


def tool_extract_evidence(ctx: ToolContext, args: ClaimScopedArgs) -> dict[str, Any]:
    claim = _load_authorized_claim(ctx, args.claim_id)
    docs = _load_docs(ctx, claim["id"])
    existing = _load_evidence(ctx, claim["id"])
    existing_keys = {(e.get("document_id"), e.get("fact_key")) for e in existing}
    added = 0

    for doc in docs:
        text = (doc.get("extracted_text") or "").lower()
        if not text:
            continue
        if doc["document_type"] == "LOSS_INTIMATION" and (doc["id"], "intimation_present") not in existing_keys:
            ctx.conn.execute(
                """
                INSERT INTO evidence_items (id, claim_id, document_id, fact_key, fact_value, source_page, extraction_method, confidence, verification_status, notes, extracted_at)
                VALUES (?, ?, ?, 'intimation_present', 'Intimation docket uploaded', 1, 'document_scan', 0.9, 'CORROBORATED', ?, ?)
                """,
                (new_id(), claim["id"], doc["id"], f"Source: {doc['original_filename']}", now_iso()),
            )
            added += 1
        elif doc["document_type"] == "LAND_RECORD" and (doc["id"], "land_record_khasra") not in existing_keys:
            ctx.conn.execute(
                """
                INSERT INTO evidence_items (id, claim_id, document_id, fact_key, fact_value, source_page, extraction_method, confidence, verification_status, notes, extracted_at)
                VALUES (?, ?, ?, 'land_record_khasra', 'Land record uploaded', 1, 'document_scan', 0.86, 'VERIFIED', ?, ?)
                """,
                (new_id(), claim["id"], doc["id"], f"Source: {doc['original_filename']}", now_iso()),
            )
            # Clear stale MISSING row if present
            ctx.conn.execute(
                "DELETE FROM evidence_items WHERE claim_id = ? AND fact_key = 'land_record_khasra' AND verification_status = 'MISSING'",
                (claim["id"],),
            )
            added += 1
        elif doc["document_type"] == "DAMAGE_PHOTO" and (doc["id"], "damage_photo_evidence") not in existing_keys:
            ctx.conn.execute(
                """
                INSERT INTO evidence_items (id, claim_id, document_id, fact_key, fact_value, source_page, extraction_method, confidence, verification_status, notes, extracted_at)
                VALUES (?, ?, ?, 'damage_photo_evidence', 'Field damage image attached', 1, 'image_metadata', 0.75, 'UNVERIFIED', ?, ?)
                """,
                (new_id(), claim["id"], doc["id"], f"Source: {doc['original_filename']}", now_iso()),
            )
            added += 1
    return {"documents_scanned": len(docs), "new_facts_extracted": added}


def tool_compare_claim_facts(ctx: ToolContext, args: ClaimScopedArgs) -> dict[str, Any]:
    claim = _load_authorized_claim(ctx, args.claim_id)
    farm = _load_farm(ctx, claim.get("farm_id"))
    policy = _load_policy(ctx, claim.get("policy_id"))
    evidence = _load_evidence(ctx, claim["id"])
    docs = _load_docs(ctx, claim["id"])
    return detect_contradictions(
        claim, farm, policy, evidence,
        farmer=_load_farmer_profile(ctx), documents=docs,
    )


def tool_detect_missing_evidence(ctx: ToolContext, args: ClaimScopedArgs) -> dict[str, Any]:
    claim = _load_authorized_claim(ctx, args.claim_id)
    docs = _load_docs(ctx, claim["id"])
    evidence = _load_evidence(ctx, claim["id"])
    policy = _load_policy(ctx, claim.get("policy_id"))
    gaps = detect_evidence_gaps(docs, evidence, claim, policy)
    ctx.conn.execute(
        """
        INSERT INTO verification_results (id, claim_id, check_type, status, summary, details, source_references, created_at)
        VALUES (?, ?, 'EVIDENCE_GAP', ?, ?, ?, '[]', ?)
        """,
        (new_id(), claim["id"], "MISSING_FOUND" if gaps["missing_count"] else "COMPLETE", gaps["summary"], to_json(gaps), now_iso()),
    )
    return gaps


def tool_detect_contradictions(ctx: ToolContext, args: ClaimScopedArgs) -> dict[str, Any]:
    claim = _load_authorized_claim(ctx, args.claim_id)
    farm = _load_farm(ctx, claim.get("farm_id"))
    policy = _load_policy(ctx, claim.get("policy_id"))
    evidence = _load_evidence(ctx, claim["id"])
    docs = _load_docs(ctx, claim["id"])
    result = detect_contradictions(
        claim, farm, policy, evidence,
        farmer=_load_farmer_profile(ctx), documents=docs,
    )
    ctx.conn.execute(
        """
        INSERT INTO verification_results (id, claim_id, check_type, status, summary, details, source_references, created_at)
        VALUES (?, ?, 'CONTRADICTION', ?, ?, ?, '[]', ?)
        """,
        (new_id(), claim["id"], "CONTRADICTED" if result["contradiction_count"] else "CONSISTENT", result["summary"], to_json(result), now_iso()),
    )
    return result


def tool_verify_claim_requirements(ctx: ToolContext, args: ClaimScopedArgs) -> dict[str, Any]:
    claim = _load_authorized_claim(ctx, args.claim_id)
    farm = _load_farm(ctx, claim.get("farm_id"))
    policy = _load_policy(ctx, claim.get("policy_id"))
    docs = _load_docs(ctx, claim["id"])
    evidence = _load_evidence(ctx, claim["id"])
    gaps = detect_evidence_gaps(docs, evidence, claim, policy)
    contras = detect_contradictions(
        claim, farm, policy, evidence,
        farmer=_load_farmer_profile(ctx), documents=docs,
    )
    deadline = calculate_policy_deadline(claim, policy)
    elig = evaluate_eligibility(claim, policy, gaps, contras, deadline)
    readiness = compute_readiness_score(gaps, contras, evidence)

    ctx.conn.execute(
        "UPDATE claims SET eligibility_status = ?, readiness_score = ?, updated_at = ? WHERE id = ?",
        (elig["outcome"], readiness["readiness_score"], now_iso(), claim["id"]),
    )
    ctx.conn.execute(
        """
        INSERT INTO verification_results (id, claim_id, check_type, status, summary, details, source_references, created_at)
        VALUES (?, ?, 'ELIGIBILITY', ?, ?, ?, '[]', ?)
        """,
        (new_id(), claim["id"], elig["outcome"], elig["summary"], to_json({"eligibility": elig, "readiness": readiness}), now_iso()),
    )
    return {"eligibility": elig, "readiness": readiness, "gaps_summary": gaps["summary"]}


def tool_calculate_deadline(ctx: ToolContext, args: ClaimScopedArgs) -> dict[str, Any]:
    claim = _load_authorized_claim(ctx, args.claim_id)
    policy = _load_policy(ctx, claim.get("policy_id"))
    result = calculate_policy_deadline(claim, policy)
    ctx.conn.execute(
        """
        INSERT INTO verification_results (id, claim_id, check_type, status, summary, details, source_references, created_at)
        VALUES (?, ?, 'DEADLINE', ?, ?, ?, '[]', ?)
        """,
        (new_id(), claim["id"], result["status"], result["summary"], to_json(result), now_iso()),
    )
    return result


def tool_create_claim_task(ctx: ToolContext, args: CreateTaskArgs) -> dict[str, Any]:
    existing = ctx.conn.execute(
        "SELECT id FROM claim_tasks WHERE claim_id = ? AND title = ? AND status IN ('OPEN','IN_PROGRESS')",
        (ctx.claim_id, args.title),
    ).fetchone()
    if existing:
        return {"task_id": existing["id"], "status": "ALREADY_EXISTS", "title": args.title}
    tid = new_id()
    now = now_iso()
    ctx.conn.execute(
        """
        INSERT INTO claim_tasks (id, claim_id, title, description, priority, status, due_date, created_by_agent, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, 'OPEN', ?, ?, ?, ?)
        """,
        (tid, ctx.claim_id, args.title, args.description, args.priority, args.due_date, ctx.agent_name, now, now),
    )
    return {"task_id": tid, "status": "CREATED", "title": args.title, "priority": args.priority}


def tool_generate_claim_draft(ctx: ToolContext, args: ClaimScopedArgs) -> dict[str, Any]:
    claim = _load_authorized_claim(ctx, args.claim_id)
    profile = row_to_dict(
        ctx.conn.execute("SELECT * FROM profiles WHERE id = ?", (ctx.farmer_id,)).fetchone()
    ) or {}
    farm = _load_farm(ctx, claim.get("farm_id")) or {}
    policy = _load_policy(ctx, claim.get("policy_id")) or {}
    docs = _load_docs(ctx, claim["id"])
    evidence = _load_evidence(ctx, claim["id"])
    gaps = detect_evidence_gaps(docs, evidence, claim, policy if policy else None)
    contras = detect_contradictions(
        claim,
        farm if farm else None,
        policy if policy else None,
        evidence,
        farmer=profile,
        documents=docs,
    )
    readiness = compute_readiness_score(gaps, contras, evidence)

    draft_text = (
        f"AGRICULTURAL INSURANCE CLAIM APPLICATION DRAFT\n"
        f"{'(SYNTHETIC DEMO DATA)' if claim.get('is_demo_data') else '(PREPARED FOR FARMER REVIEW)'}\n"
        f"------------------------------------------------------------\n"
        f"Claim Ref: {claim.get('claim_reference')}\n"
        f"Farmer Name: {profile.get('full_name', 'N/A')} | Phone: {profile.get('phone_number', 'N/A')}\n"
        f"Location: {farm.get('village', profile.get('village', ''))}, {farm.get('district', profile.get('district', ''))}, {farm.get('state', profile.get('state', ''))}\n"
        f"Farm / Khasra: {farm.get('farm_name', 'Not linked')} ({farm.get('survey_or_khasra_number', 'N/A')}) — {farm.get('area_hectares', 'N/A')} ha\n"
        f"Policy: {policy.get('scheme_name', 'Not linked')} | No: {policy.get('policy_number', 'N/A')}\n"
        f"Crop Damaged: {claim.get('crop_name')} | Affected Area: {claim.get('affected_area_hectares', 'N/A')} ha\n"
        f"Cause of Damage: {claim.get('damage_cause')} | Date of Loss: {claim.get('damage_date', 'N/A')}\n"
        f"Description: {claim.get('description') or ''}\n\n"
        f"Attached Documents ({len(docs)}):\n"
        + "\n".join(f"  - {d['original_filename']} [{d['document_type']}]" for d in docs)
        + f"\n\nPending Missing Requirements ({gaps['missing_count']}):\n"
        + ("\n".join(f"  - [MISSING] {m['label']}" for m in gaps["missing_items"]) or "  - None")
        + f"\n\nReadiness Score (Completeness only, NOT approval probability): {readiness['readiness_score']}%\n"
        f"Eligibility Basis: {claim.get('eligibility_status') or 'PENDING_VERIFICATION'}\n\n"
        f"IMPORTANT: Farmer MUST review and explicitly approve this draft before any external submission."
    )
    ctx.conn.execute(
        "UPDATE claims SET claim_draft = ?, readiness_score = ?, updated_at = ? WHERE id = ?",
        (draft_text, readiness["readiness_score"], now_iso(), claim["id"]),
    )
    return {
        "draft_generated": True,
        "readiness_score": readiness["readiness_score"],
        "missing_count": gaps["missing_count"],
        "draft_preview": draft_text[:500],
    }


def tool_update_claim_status(ctx: ToolContext, args: UpdateStatusArgs) -> dict[str, Any]:
    try:
        updated = transition_claim_status(
            ctx.conn,
            ctx.claim_id,
            ctx.farmer_id,
            args.target_status,
            actor_type="AGENT",
            reason=args.reason,
        )
        return {"status": updated["status"], "transitioned": True}
    except InvalidTransitionError as exc:
        return {"transitioned": False, "blocked_reason": str(exc)}


def tool_save_agent_execution(ctx: ToolContext, args: SaveExecutionArgs) -> dict[str, Any]:
    run_id = new_id()
    ctx.conn.execute(
        """
        INSERT INTO agent_runs (
          id, claim_id, workflow_state_id, agent_task_id, agent_name,
          input_summary, selected_tool, tool_arguments, tool_result,
          execution_status, error_information, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            run_id, ctx.claim_id, ctx.workflow_state_id, ctx.agent_task_id, args.agent_name,
            args.input_summary, args.selected_tool, to_json(args.tool_arguments),
            to_json(args.tool_result) if args.tool_result is not None else None,
            args.execution_status, args.error_information, now_iso(),
        ),
    )
    return {"run_id": run_id}


def tool_create_reminder(ctx: ToolContext, args: CreateReminderArgs) -> dict[str, Any]:
    existing = ctx.conn.execute(
        "SELECT id FROM reminders WHERE claim_id = ? AND title = ? AND is_acknowledged = 0",
        (ctx.claim_id, args.title),
    ).fetchone()
    if existing:
        return {"reminder_id": existing["id"], "status": "ALREADY_EXISTS"}
    rid = new_id()
    ctx.conn.execute(
        """
        INSERT INTO reminders (id, claim_id, title, message, remind_at, source_clause, is_acknowledged, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 0, ?)
        """,
        (rid, ctx.claim_id, args.title, args.message, args.remind_at, args.source_clause, now_iso()),
    )
    return {"reminder_id": rid, "status": "CREATED", "remind_at": args.remind_at}


# --- Tool Registry ---

TOOL_SPECS: dict[str, ToolSpec] = {
    "get_farmer_profile": ToolSpec(
        "get_farmer_profile", "Read authenticated farmer profile.", EmptyArgs,
        {"orchestrator", "eligibility", "claim", "monitoring", "rejection"}, False, tool_get_farmer_profile,
    ),
    "get_claim_details": ToolSpec(
        "get_claim_details", "Read authorized claim, farm, and policy details.", ClaimScopedArgs,
        {"orchestrator", "policy", "evidence", "eligibility", "claim", "monitoring", "rejection"}, False, tool_get_claim_details,
    ),
    "list_claim_documents": ToolSpec(
        "list_claim_documents", "List uploaded documents for a claim.", ClaimScopedArgs,
        {"orchestrator", "policy", "evidence", "claim", "rejection"}, False, tool_list_claim_documents,
    ),
    "extract_pdf_text": ToolSpec(
        "extract_pdf_text", "Extract page-numbered text from a PDF/image.", DocumentIdArgs,
        {"policy", "evidence", "rejection"}, True, tool_extract_pdf_text,
    ),
    "classify_document": ToolSpec(
        "classify_document", "Classify uploaded document type.", DocumentIdArgs,
        {"policy", "evidence"}, True, tool_classify_document,
    ),
    "analyze_policy": ToolSpec(
        "analyze_policy", "Extract coverage clauses, exclusions, and deadlines.", ClaimScopedArgs,
        {"policy"}, False, tool_analyze_policy,
    ),
    "extract_evidence": ToolSpec(
        "extract_evidence", "Extract atomic facts with provenance from documents.", ClaimScopedArgs,
        {"evidence"}, True, tool_extract_evidence,
    ),
    "compare_claim_facts": ToolSpec(
        "compare_claim_facts", "Compare farmer, claim, farm, and policy facts.", ClaimScopedArgs,
        {"evidence", "eligibility", "rejection"}, False, tool_compare_claim_facts,
    ),
    "detect_missing_evidence": ToolSpec(
        "detect_missing_evidence", "Detect missing required claim evidence.", ClaimScopedArgs,
        {"evidence", "orchestrator"}, True, tool_detect_missing_evidence,
    ),
    "detect_contradictions": ToolSpec(
        "detect_contradictions", "Deterministically detect claim inconsistencies.", ClaimScopedArgs,
        {"evidence", "rejection"}, True, tool_detect_contradictions,
    ),
    "verify_claim_requirements": ToolSpec(
        "verify_claim_requirements", "Evaluate eligibility and readiness deterministically.", ClaimScopedArgs,
        {"eligibility"}, True, tool_verify_claim_requirements,
    ),
    "calculate_deadline": ToolSpec(
        "calculate_deadline", "Calculate policy-derived notification deadline.", ClaimScopedArgs,
        {"monitoring", "policy"}, True, tool_calculate_deadline,
    ),
    "create_claim_task": ToolSpec(
        "create_claim_task", "Create a farmer action task.", CreateTaskArgs,
        {"orchestrator", "evidence", "monitoring"}, True, tool_create_claim_task,
    ),
    "generate_claim_draft": ToolSpec(
        "generate_claim_draft", "Generate structured claim application draft.", ClaimScopedArgs,
        {"claim"}, True, tool_generate_claim_draft,
    ),
    "update_claim_status": ToolSpec(
        "update_claim_status", "Request backend-enforced claim status transition.", UpdateStatusArgs,
        {"orchestrator", "claim"}, True, tool_update_claim_status,
    ),
    "save_agent_execution": ToolSpec(
        "save_agent_execution", "Save immutable execution audit log.", SaveExecutionArgs,
        {"orchestrator", "policy", "evidence", "eligibility", "claim", "monitoring", "rejection"}, True, tool_save_agent_execution,
    ),
    "create_reminder": ToolSpec(
        "create_reminder", "Create a deadline reminder for the farmer.", CreateReminderArgs,
        {"monitoring"}, True, tool_create_reminder,
    ),
}


def execute_tool(
    ctx: ToolContext, tool_name: str, raw_args: dict[str, Any] | None, *, input_summary: str
) -> dict[str, Any]:
    """Validate permissions + arguments, execute tool safely, and persist agent_runs log."""
    spec = TOOL_SPECS.get(tool_name)
    if spec is None:
        _record_run(ctx, input_summary, tool_name, raw_args or {}, None, "BLOCKED", f"Unknown tool '{tool_name}'.")
        raise ToolExecutionError(f"Unknown or prohibited tool: {tool_name}")

    if ctx.agent_name not in spec.allowed_agents:
        reason = f"Agent '{ctx.agent_name}' is not authorized to call '{tool_name}'."
        _record_run(ctx, input_summary, tool_name, raw_args or {}, None, "BLOCKED", reason)
        raise ToolExecutionError(reason)

    try:
        validated = spec.args_model.model_validate(raw_args or {})
    except ValidationError as exc:
        reason = f"Invalid arguments for '{tool_name}': {exc}"
        _record_run(ctx, input_summary, tool_name, raw_args or {}, None, "FAILED", reason)
        raise ToolExecutionError(reason) from exc

    try:
        result = spec.handler(ctx, validated)
        _record_run(ctx, input_summary, tool_name, validated.model_dump(), result, "SUCCEEDED", None)
        return result
    except Exception as exc:
        _record_run(ctx, input_summary, tool_name, validated.model_dump(), None, "FAILED", str(exc))
        raise ToolExecutionError(f"Tool '{tool_name}' failed: {exc}") from exc


def _record_run(
    ctx: ToolContext,
    input_summary: str,
    tool_name: str,
    tool_args: dict[str, Any],
    tool_result: dict[str, Any] | None,
    status: str,
    error_info: str | None,
) -> None:
    ctx.conn.execute(
        """
        INSERT INTO agent_runs (
          id, claim_id, workflow_state_id, agent_task_id, agent_name,
          input_summary, selected_tool, tool_arguments, tool_result,
          execution_status, error_information, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            new_id(), ctx.claim_id, ctx.workflow_state_id, ctx.agent_task_id, ctx.agent_name,
            input_summary, tool_name, to_json(tool_args),
            to_json(tool_result) if tool_result is not None else None,
            status, error_info, now_iso(),
        ),
    )
