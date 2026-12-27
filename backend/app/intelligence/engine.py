"""Deterministic claim intelligence modules.

Handles gap detection, contradiction detection, policy-driven deadline calculation,
eligibility evaluation, and evidence readiness scoring WITHOUT relying on LLMs for
date, numeric, or completeness rules.
"""

import re
from datetime import date, timedelta
from typing import Any

REQUIRED_DOCUMENT_TYPES = [
    ("POLICY_DOCUMENT", "Insurance Policy Copy", "Required to confirm coverage clauses, exclusions, and claim deadlines.", "HIGH"),
    ("LAND_RECORD", "Land Record (Khasra / Khatauni / 7/12)", "Verifies farmer land ownership/tenancy and insured area.", "CRITICAL"),
    ("SOWING_CERTIFICATE", "Sowing / Crop Certificate", "Confirms crop sown on the insured parcel during the covered season.", "HIGH"),
    ("DAMAGE_PHOTO", "Field Damage Photographs", "Timestamped visual evidence showing crop damage in the affected field.", "HIGH"),
    ("BANK_PASSBOOK", "Bank Passbook / IFSC Proof", "Needed for verified claim payout account details.", "MEDIUM"),
    ("LOSS_INTIMATION", "Loss Intimation Proof / Docket", "Proves when the farmer notified the insurer or helpline.", "HIGH"),
]


def detect_evidence_gaps(
    documents: list[dict[str, Any]],
    evidence_items: list[dict[str, Any]],
    claim: dict[str, Any],
    policy: dict[str, Any] | None,
) -> dict[str, Any]:
    """Compare available documents/evidence against required claim checklist."""
    present_types = {str(d.get("document_type", "")).upper() for d in documents}
    if policy and policy.get("id"):
        present_types.add("POLICY_DOCUMENT")

    missing_items: list[dict[str, Any]] = []
    present_items: list[dict[str, Any]] = []

    for doc_type, label, reason, priority in REQUIRED_DOCUMENT_TYPES:
        if doc_type in present_types:
            present_items.append({"requirement": doc_type, "label": label, "status": "PRESENT"})
        else:
            missing_items.append(
                {
                    "requirement": doc_type,
                    "label": label,
                    "reason": reason,
                    "priority": priority,
                    "status": "MISSING",
                }
            )

    # Also check core claim fields
    field_checks = [
        ("damage_date", "Exact Date of Crop Damage", "Needed to verify policy coverage window and intimation deadline."),
        ("affected_area_hectares", "Affected Land Area (hectares)", "Needed to reconcile against registered farm & insured area."),
    ]
    for field_key, label, reason in field_checks:
        if claim.get(field_key) in (None, ""):
            missing_items.append(
                {
                    "requirement": f"FIELD_{field_key.upper()}",
                    "label": label,
                    "reason": reason,
                    "priority": "HIGH",
                    "status": "MISSING",
                }
            )

    total = len(REQUIRED_DOCUMENT_TYPES) + len(field_checks)
    completed = total - len(missing_items)
    return {
        "total_requirements": total,
        "completed_requirements": completed,
        "missing_count": len(missing_items),
        "present_items": present_items,
        "missing_items": missing_items,
        "summary": (
            f"{completed}/{total} claim requirements present; {len(missing_items)} missing."
        ),
    }


def _known_value(value: Any) -> bool:
    if value is None:
        return False
    clean = str(value).strip()
    return clean.casefold() not in {"", "n/a", "na", "none", "not uploaded yet", "unknown"}


def _normalized_check_value(value: Any) -> str:
    clean = re.sub(r"\(\s*demo farmer\s*\)", "", str(value), flags=re.IGNORECASE)
    return "".join(char.casefold() for char in clean if char.isalnum())


def _document_crosscheck_values(
    documents: list[dict[str, Any]], evidence_items: list[dict[str, Any]]
) -> dict[str, list[dict[str, Any]]]:
    values: dict[str, list[dict[str, Any]]] = {
        "farmer_name": [],
        "crop": [],
        "policy_number": [],
        "khasra": [],
        "cause_of_loss": [],
        "area_affected": [],
        "area_capacity": [],
    }
    patterns = {
        "farmer_name": r"(?:^|[|\n])\s*(?:Insured\s+Farmer|Farmer(?:\s+Name)?)\s*[:#]\s*([^|\n\r]+)",
        "crop": r"(?:^|[|\n])\s*Crop(?:\s+Name)?\s*[:#]\s*([^|\n\r,]+)",
        "policy_number": r"(?:^|[|\n])\s*Policy(?:\s+(?:Number|No\.?))?\s*[:#]\s*([^|\n\r,]+)",
        "khasra": r"(?:^|[|\n])\s*(?:Khasra(?:\s+(?:No\.?|Number))?|Survey\s+No\.?)\s*[:#]\s*([^|\n\r,]+)",
        "cause_of_loss": r"(?:^|[|\n])\s*(?:Cause\s+of\s+Loss|Damage\s+Cause|Loss\s+Cause|Cause)\s*[:#]\s*([^|\n\r]+)",
    }
    evidence_by_id = {str(doc.get("id")): doc for doc in documents if doc.get("id")}

    def add(field: str, value: Any, source: str, role: str | None = None) -> None:
        if not _known_value(value):
            return
        entry = {"source": source, "value": str(value).strip()}
        if role:
            entry["role"] = role
        if entry not in values[field]:
            values[field].append(entry)

    for document in documents:
        text = document.get("extracted_text") or ""
        filename = document.get("original_filename") or "Uploaded document"
        source = f"Uploaded document: {filename}"
        for field, pattern in patterns.items():
            for match in re.finditer(pattern, text, flags=re.IGNORECASE | re.MULTILINE):
                add(field, match.group(1).strip(" .;"), source)
        for match in re.finditer(
            r"(?:^|[|\n])\s*(Insured\s+Area|Area\s+Affected|Affected\s+Area|Recorded\s+Area|Parcel\s+Area|Land\s+Area)\s*[:#]\s*([^|\n\r]+)",
            text,
            flags=re.IGNORECASE | re.MULTILINE,
        ):
            raw_area = match.group(2).strip(" .;")
            number = re.search(r"\d+(?:,\d{3})*(?:\.\d+)?", raw_area)
            unit = re.search(r"\b(?:ha|hectares?|hect\.)\b", raw_area, flags=re.IGNORECASE)
            if number and unit:
                area = float(number.group().replace(",", ""))
                role = "affected" if "affected" in match.group(1).casefold() else "capacity"
                field = "area_affected" if role == "affected" else "area_capacity"
                add(field, area, source, role)

    evidence_fields = {
        "farmer_name": "farmer_name",
        "crop_name": "crop",
        "policy_number": "policy_number",
        "land_record_khasra": "khasra",
        "khasra_number": "khasra",
        "damage_cause": "cause_of_loss",
        "cause_of_loss": "cause_of_loss",
        "loss_cause": "cause_of_loss",
        "affected_area_hectares": "area_affected",
        "insured_area_hectares": "area_capacity",
        "land_area_hectares": "area_capacity",
    }
    for item in evidence_items:
        if str(item.get("verification_status", "")).upper() == "MISSING":
            continue
        field = evidence_fields.get(str(item.get("fact_key", "")).casefold())
        if not field:
            continue
        value = item.get("fact_value")
        source_doc = evidence_by_id.get(str(item.get("document_id")))
        source_name = source_doc.get("original_filename") if source_doc else None
        source = (
            f"Uploaded document: {source_name}"
            if source_name
            else f"Extracted evidence: {item.get('id') or item.get('fact_key')}"
        )
        if field in {"area_affected", "area_capacity"}:
            number = re.search(r"\d+(?:,\d{3})*(?:\.\d+)?", str(value or ""))
            if not number:
                continue
            value = float(number.group().replace(",", ""))
            add(field, value, source, "affected" if field == "area_affected" else "capacity")
        else:
            add(field, value, source)
    return values


def _comparison_check(
    field: str, label: str, sources: list[dict[str, Any]]
) -> dict[str, Any]:
    normalizer = _normalized_cause_value if field == "cause_of_loss" else _normalized_check_value
    distinct_values = {normalizer(entry["value"]) for entry in sources}
    if len(sources) < 2:
        status = "Missing"
    elif len(distinct_values) == 1:
        status = "Match"
    else:
        status = "Mismatch"
    return {
        "field": field,
        "label": label,
        "status": status,
        "sources": [{"source": entry["source"], "value": entry["value"]} for entry in sources],
    }


def _normalized_cause_value(value: Any) -> str:
    text = str(value).casefold()
    groups = set()
    group_patterns = {
        "pest": r"\b(?:pests?|insects?|infestation|locusts?|worms?|caterpillars?|aphids?)\b|कीट|टिड्डी",
        "hail": r"\b(?:hail\w*|ice pellets?)\b|ओला|ओलावृष्टि",
        "drought": r"\b(?:drought|dry spell|dry conditions?|dry weather|water scarcity|water shortage|moisture stress)\b|सूखा|सूखे",
        "rain_waterlogging": r"\b(?:rain\w*|water\s*logging|flood\w*|inundation|heavy precipitation)\b|बारिश|वर्षा|जलभराव|अतिवृष्टि",
    }
    for group, pattern in group_patterns.items():
        if re.search(pattern, text, flags=re.IGNORECASE):
            groups.add(group)
    return "|".join(sorted(groups)) if groups else _normalized_check_value(value)


def _area_comparison_check(
    claim: dict[str, Any],
    farm: dict[str, Any] | None,
    policy: dict[str, Any] | None,
    document_values: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    affected = list(document_values["area_affected"])
    capacities = list(document_values["area_capacity"])
    claim_area = claim.get("affected_area_hectares")
    if _known_value(claim_area):
        affected.insert(0, {"source": "Claim", "value": float(claim_area), "role": "affected"})
    farm_area = farm.get("area_hectares") if farm else None
    if _known_value(farm_area):
        capacities.insert(0, {"source": "Farm record", "value": float(farm_area), "role": "capacity"})
    insured_area = policy.get("insured_area_hectares") if policy else None
    if _known_value(insured_area):
        capacities.insert(0, {"source": "Policy record", "value": float(insured_area), "role": "capacity"})

    all_sources = affected + capacities
    if not _known_value(claim_area) or not affected or not capacities:
        result_status = "Missing"
    else:
        affected_values = [float(entry["value"]) for entry in affected]
        capacity_values = [float(entry["value"]) for entry in capacities]
        mismatch = (
            max(affected_values) - min(affected_values) > 0.01
            or max(capacity_values) - min(capacity_values) > 0.01
            or max(affected_values) > min(capacity_values) + 0.01
        )
        result_status = "Mismatch" if mismatch else "Match"

    return {
        "field": "affected_vs_insured_area",
        "label": "Affected vs insured area",
        "status": result_status,
        "sources": [
            {"source": entry["source"], "value": f"{float(entry['value']):g} ha"}
            for entry in all_sources
        ],
    }


def detect_contradictions(
    claim: dict[str, Any],
    farm: dict[str, Any] | None,
    policy: dict[str, Any] | None,
    evidence_items: list[dict[str, Any]],
    farmer: dict[str, Any] | None = None,
    documents: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Deterministically compare crop, area, dates, and location across records."""
    contradictions: list[dict[str, Any]] = []
    corroborated: list[dict[str, Any]] = []

    # 1. Crop name consistency
    claim_crop = (claim.get("crop_name") or "").strip().lower()
    if policy and policy.get("crop_name"):
        pol_crop = policy["crop_name"].strip().lower()
        if claim_crop and pol_crop and claim_crop != pol_crop:
            contradictions.append(
                {
                    "field": "crop_name",
                    "severity": "HIGH",
                    "message": f"Claim crop '{claim.get('crop_name')}' does not match policy crop '{policy.get('crop_name')}'.",
                    "sources": ["claim.crop_name", f"policy:{policy.get('policy_number') or policy['id']}"],
                }
            )
        elif claim_crop == pol_crop:
            corroborated.append({"field": "crop_name", "message": f"Crop '{claim.get('crop_name')}' matches policy."})

    # 2. Land area consistency (affected area vs registered farm area)
    affected = claim.get("affected_area_hectares")
    farm_area = farm.get("area_hectares") if farm else None
    if affected is not None and farm_area is not None:
        if float(affected) > float(farm_area) + 0.001:
            contradictions.append(
                {
                    "field": "area_hectares",
                    "severity": "HIGH",
                    "message": f"Affected area ({affected} ha) exceeds registered farm area ({farm_area} ha).",
                    "sources": ["claim.affected_area_hectares", f"farm:{farm.get('farm_name', '')}"],
                }
            )
        else:
            corroborated.append(
                {"field": "area_hectares", "message": f"Affected area ({affected} ha) is within farm area ({farm_area} ha)."}
            )

    # 3. Date coverage window check
    dmg_date = _parse_date(claim.get("damage_date"))
    if policy and dmg_date:
        start_dt = _parse_date(policy.get("coverage_start_date"))
        end_dt = _parse_date(policy.get("coverage_end_date"))
        if start_dt and dmg_date < start_dt:
            contradictions.append(
                {
                    "field": "damage_date",
                    "severity": "CRITICAL",
                    "message": f"Damage date ({dmg_date}) is BEFORE policy coverage start date ({start_dt}).",
                    "sources": ["claim.damage_date", "policy.coverage_start_date"],
                }
            )
        elif end_dt and dmg_date > end_dt:
            contradictions.append(
                {
                    "field": "damage_date",
                    "severity": "CRITICAL",
                    "message": f"Damage date ({dmg_date}) is AFTER policy coverage end date ({end_dt}).",
                    "sources": ["claim.damage_date", "policy.coverage_end_date"],
                }
            )
        elif start_dt and end_dt:
            corroborated.append(
                {"field": "damage_date", "message": f"Damage date ({dmg_date}) falls within coverage period ({start_dt} to {end_dt})."}
            )

    # 4. District/state consistency
    if farm and policy and policy.get("district") and farm.get("district"):
        if farm["district"].strip().lower() != policy["district"].strip().lower():
            contradictions.append(
                {
                    "field": "district",
                    "severity": "HIGH",
                    "message": f"Farm district '{farm['district']}' differs from policy district '{policy['district']}'.",
                    "sources": ["farm.district", "policy.district"],
                }
            )
        else:
            corroborated.append({"field": "district", "message": f"District '{farm['district']}' matches across farm and policy."})

    # 5. Evidence-item extracted contradictions (area or crop mismatches)
    for item in evidence_items:
        key = str(item.get("fact_key", "")).lower()
        val = str(item.get("fact_value", "")).strip()
        if key == "crop_name" and claim_crop and val.lower() != claim_crop:
            contradictions.append(
                {
                    "field": "evidence.crop_name",
                    "severity": "HIGH",
                    "message": f"Uploaded document mentions crop '{val}', while claim states '{claim.get('crop_name')}'.",
                    "sources": [f"evidence:{item.get('id')}", f"page:{item.get('source_page') or 'N/A'}"],
                }
            )
        if key == "land_area_hectares" and farm_area is not None:
            try:
                ev_area = float(val.split()[0])
                if abs(ev_area - float(farm_area)) > 0.15:
                    contradictions.append(
                        {
                            "field": "evidence.land_area_hectares",
                            "severity": "MEDIUM",
                            "message": f"Document land area ({ev_area} ha) differs from farm profile area ({farm_area} ha).",
                            "sources": [f"evidence:{item.get('id')}", f"page:{item.get('source_page') or 'N/A'}"],
                        }
                    )
            except ValueError:
                pass

    document_values = _document_crosscheck_values(documents or [], evidence_items)
    farmer_name_sources = []
    farmer_name = farmer.get("full_name") if farmer else None
    if _known_value(farmer_name):
        farmer_name_sources.append({"source": "Farmer profile", "value": str(farmer_name).strip()})
    farmer_name_sources.extend(document_values["farmer_name"])

    crop_sources = []
    if _known_value(claim.get("crop_name")):
        crop_sources.append({"source": "Claim", "value": str(claim["crop_name"]).strip()})
    if policy and _known_value(policy.get("crop_name")):
        crop_sources.append({"source": "Policy record", "value": str(policy["crop_name"]).strip()})
    crop_sources.extend(document_values["crop"])

    cause_sources = []
    if _known_value(claim.get("damage_cause")):
        cause_sources.append({"source": "Claim", "value": str(claim["damage_cause"]).strip()})
    cause_sources.extend(document_values["cause_of_loss"])

    policy_number_sources = []
    if policy and _known_value(policy.get("policy_number")):
        policy_number_sources.append({"source": "Policy record linked to claim", "value": str(policy["policy_number"]).strip()})
    policy_number_sources.extend(document_values["policy_number"])

    khasra_sources = []
    if farm and _known_value(farm.get("survey_or_khasra_number")):
        khasra_sources.append({"source": "Farm record", "value": str(farm["survey_or_khasra_number"]).strip()})
    khasra_sources.extend(document_values["khasra"])

    checks = [
        _comparison_check("farmer_name", "Farmer name", farmer_name_sources),
        _comparison_check("crop", "Crop", crop_sources),
        _comparison_check("cause_of_loss", "Cause of loss", cause_sources),
        _area_comparison_check(claim, farm, policy, document_values),
        _comparison_check("khasra", "Khasra number", khasra_sources),
        _comparison_check("policy_number", "Policy number", policy_number_sources),
    ]
    contradiction_fields = {item["field"] for item in contradictions}
    for check in checks:
        if check["status"] != "Mismatch" or check["field"] in contradiction_fields:
            continue
        values_summary = "; ".join(
            f"{source['source']}: {source['value']}" for source in check["sources"]
        )
        contradictions.append(
            {
                "field": check["field"],
                "severity": "HIGH",
                "message": f"{check['label']} values differ across available records: {values_summary}.",
                "sources": [source["source"] for source in check["sources"]],
            }
        )

    return {
        "contradiction_count": len(contradictions),
        "contradictions": contradictions,
        "corroborated": corroborated,
        "checks": checks,
        "summary": (
            f"Found {len(contradictions)} contradiction(s) and {len(corroborated)} corroborated check(s)."
        ),
    }


def calculate_policy_deadline(
    claim: dict[str, Any], policy: dict[str, Any] | None
) -> dict[str, Any]:
    """Calculate intimation/filing deadlines strictly from policy conditions (no hardcoded assumptions)."""
    if not policy:
        return {
            "status": "UNSPECIFIED_IN_POLICY",
            "urgency": "VERIFY_POLICY",
            "intimation_window_hours": None,
            "deadline_date": None,
            "hours_remaining": None,
            "is_overdue": None,
            "source_clause": None,
            "next_action": "Upload or link your insurance policy document so ClaimSaathi can extract its category-specific reporting deadline.",
            "summary": "No policy linked. Different claim categories (localized calamity, post-harvest, prevented sowing) have different deadlines — verify your official policy/state notification.",
        }

    conditions = policy.get("extracted_conditions") or {}
    hours = conditions.get("intimation_window_hours")
    source_clause = conditions.get("deadline_clause_ref")
    dmg_date = _parse_date(claim.get("damage_date"))

    if not hours or not dmg_date:
        return {
            "status": "UNSPECIFIED_IN_POLICY",
            "urgency": "VERIFY_POLICY",
            "intimation_window_hours": hours,
            "deadline_date": None,
            "hours_remaining": None,
            "is_overdue": None,
            "source_clause": source_clause,
            "next_action": "Add your exact incident date and policy intimation window to calculate the countdown.",
            "summary": "Policy deadline hours or damage date is missing. Verify applicable state/season notification guidelines for your claim category.",
        }

    days_offset = max(1, round(int(hours) / 24))
    deadline_dt = dmg_date + timedelta(days=days_offset)
    reported_dt = _parse_date(claim.get("reported_date")) or date.today()
    days_remaining = (deadline_dt - date.today()).days
    hours_remaining = days_remaining * 24
    is_overdue = reported_dt > deadline_dt

    if is_overdue or days_remaining < 0:
        urgency = "OVERDUE"
        next_action = "Contact your insurer/helpline 14447 immediately, intimate the loss, and keep a written explanation of any delay."
    elif days_remaining <= 1:
        urgency = "URGENT"
        next_action = "Submit loss intimation today via official portal/app/14447 and save the docket reference number."
    elif days_remaining <= 3:
        urgency = "UPCOMING"
        next_action = "Prepare missing documents and intimate loss before the policy deadline passes."
    else:
        urgency = "ON_TRACK"
        next_action = "Complete your evidence checklist and review the claim draft."

    return {
        "status": "PAST_POLICY_WINDOW" if is_overdue else "WITHIN_POLICY_WINDOW",
        "urgency": urgency,
        "intimation_window_hours": int(hours),
        "damage_date": dmg_date.isoformat(),
        "deadline_date": deadline_dt.isoformat(),
        "reported_date": reported_dt.isoformat(),
        "days_remaining": days_remaining,
        "hours_remaining": hours_remaining,
        "is_overdue": is_overdue,
        "source_clause": source_clause or "Extracted from policy conditions",
        "next_action": next_action,
        "summary": (
            f"Based on policy window ({hours} hours, ref: {source_clause or 'policy'}), "
            f"target intimation date is {deadline_dt.isoformat()}. "
            f"{'Reported date is past this window — document any delay justification.' if is_overdue else f'{max(0, days_remaining)} day(s) remaining based on policy window.'}"
        ),
    }


def evaluate_eligibility(
    claim: dict[str, Any],
    policy: dict[str, Any] | None,
    gaps: dict[str, Any],
    contradictions: dict[str, Any],
    deadline: dict[str, Any],
) -> dict[str, Any]:
    """Return strictly constrained eligibility status with clear source basis."""
    findings: list[dict[str, str]] = []

    if not policy:
        findings.append({"check": "Policy linked", "result": "MISSING", "basis": "No insurance policy record linked to this claim."})
        return {
            "outcome": "INSUFFICIENT_INFORMATION",
            "findings": findings,
            "summary": "Insufficient information: link or upload an insurance policy to evaluate eligibility.",
            "disclaimer": "This assessment is informational only and does NOT guarantee claim approval.",
        }

    findings.append({"check": "Policy linked", "result": "PASS", "basis": f"Linked to {policy.get('scheme_name')} ({policy.get('policy_number') or 'no number'})."})

    critical_contra = [c for c in contradictions.get("contradictions", []) if c.get("severity") == "CRITICAL"]
    if critical_contra:
        for c in critical_contra:
            findings.append({"check": c["field"], "result": "NOT_SATISFIED", "basis": c["message"]})
        return {
            "outcome": "CONDITION_NOT_SATISFIED",
            "findings": findings,
            "summary": "One or more critical policy conditions appear unsatisfied based on available dates/data.",
            "disclaimer": "This assessment is informational only and does NOT guarantee claim approval or replace insurer review.",
        }

    if gaps.get("missing_count", 0) > 0:
        findings.append({"check": "Document completeness", "result": "INCOMPLETE", "basis": gaps["summary"]})

    if contradictions.get("contradiction_count", 0) > 0:
        findings.append({"check": "Fact consistency", "result": "REVIEW_NEEDED", "basis": contradictions["summary"]})
    else:
        findings.append({"check": "Fact consistency", "result": "PASS", "basis": "No contradictions detected across available records."})

    if deadline.get("is_overdue") is True:
        findings.append({"check": "Notification deadline", "result": "OVERDUE", "basis": deadline["summary"]})
        outcome = "POTENTIALLY_ELIGIBLE"
    elif gaps.get("missing_count", 0) >= 3:
        outcome = "INSUFFICIENT_INFORMATION"
    elif gaps.get("missing_count", 0) > 0 or contradictions.get("contradiction_count", 0) > 0:
        outcome = "POTENTIALLY_ELIGIBLE"
    else:
        outcome = "ELIGIBLE_BASED_ON_AVAILABLE_INFORMATION"

    return {
        "outcome": outcome,
        "findings": findings,
        "summary": f"Assessment outcome: {outcome}. Based on {gaps['completed_requirements']}/{gaps['total_requirements']} present requirements and {contradictions['contradiction_count']} contradiction(s).",
        "disclaimer": "ClaimSaathi does NOT guarantee claim approval. Final determination rests solely with the insurer/authorized authority.",
    }


def compute_readiness_score(
    gaps: dict[str, Any],
    contradictions: dict[str, Any],
    evidence_items: list[dict[str, Any]],
) -> dict[str, Any]:
    """Measure evidence completeness and verification ratio (NOT approval probability)."""
    total = max(1, gaps.get("total_requirements", 1))
    completeness_pct = (gaps.get("completed_requirements", 0) / total) * 70.0

    # Verification quality accounts for 30 points
    if evidence_items:
        verified_count = sum(
            1 for e in evidence_items if e.get("verification_status") in {"VERIFIED", "CORROBORATED"}
        )
        verification_pct = (verified_count / len(evidence_items)) * 30.0
    else:
        verification_pct = 0.0

    penalty = min(25.0, contradictions.get("contradiction_count", 0) * 10.0)
    score = round(max(0.0, min(100.0, completeness_pct + verification_pct - penalty)), 1)

    return {
        "readiness_score": score,
        "completeness_points": round(completeness_pct, 1),
        "verification_points": round(verification_pct, 1),
        "contradiction_penalty": round(penalty, 1),
        "label": (
            "Ready for farmer review"
            if score >= 80 and contradictions.get("contradiction_count", 0) == 0
            else "Action required before review"
            if score >= 45
            else "Collecting core evidence"
        ),
        "disclaimer": "Readiness score measures evidence completeness and verification only — NOT insurance approval probability.",
    }


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None
