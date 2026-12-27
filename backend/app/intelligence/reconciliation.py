"""Rule-based extraction and provenance-preserving cross-document reconciliation."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

FIELD_LABELS: dict[str, tuple[str, ...]] = {
    "farmer_name": ("insured farmer", "farmer name", "farmer", "insured name", "applicant name"),
    "policy_number": ("policy number", "policy no", "policy no.", "policy #", "policy id"),
    "claim_reference": ("claim reference", "claim ref", "claim number", "claim no", "claim #"),
    "crop": ("crop name", "crop"),
    "season": ("crop season", "season"),
    "area": ("area affected", "affected area", "insured area", "land area", "parcel area", "recorded area", "area"),
    "khasra": ("khasra number", "khasra no", "khasra no.", "khasra", "survey number", "survey no"),
    "khatauni": ("khatauni reference", "khatauni number", "khatauni no", "khatauni no.", "khatauni", "khata number", "khata no"),
    "state": ("state",),
    "district": ("district",),
    "block": ("block", "tehsil", "tehsil or block"),
    "location_hierarchy": ("state / district / block", "village / block / district"),
    "village": ("village", "reported location"),
    "insurer": ("insurer", "insurance company"),
    "ownership": ("land relationship", "ownership type", "land ownership"),
    "sowing_date": ("illustrative sowing date", "sowing date"),
    "seed_variety": ("seed variety",),
    "reported_cause": ("reported cause", "cause of loss"),
    "crop_stage": ("crop stage at loss", "crop stage", "stage of crop"),
    "mobile_number": ("mobile number", "mobile no", "phone number", "phone no"),
    "bank_name": ("bank name", "bank"),
    "bank_account_masked": ("bank account number", "account number", "account no", "account no.", "a/c no", "a/c number"),
    "ifsc": ("ifsc code", "ifsc"),
    "docket_ref": ("docket reference", "docket ref", "docket number", "docket no", "acknowledgement number", "ack no"),
    "damage_date": ("date of loss", "damage noticed date", "damage date", "incident date", "loss date"),
    "reported_date": ("reported date", "intimation date", "date reported", "date of intimation"),
    "sum_insured": ("sum insured", "insured amount", "sum assured"),
    "policy_period": ("coverage period", "policy period", "coverage dates", "validity period"),
    "cause_of_loss": ("cause of loss", "damage cause", "loss cause", "cause"),
}

_ALIAS_TO_FIELD = {
    re.sub(r"[^a-z0-9]", "", alias.casefold()): field
    for field, aliases in FIELD_LABELS.items()
    for alias in aliases
}
_SYNTHETIC_PATTERN = re.compile(r"\b(?:synthetic|fictional|demo\s+only|not\s+a\s+real)\b", re.I)
_IFSC_PATTERN = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")
_PLACEHOLDER_IFSC_PATTERN = re.compile(r"(?:DEMO|TEST)|^.{4}0{7}$|^[X*]{11}$", re.I)


def _normalise_label(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def _mask_account(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) > 4:
        return "*" * (len(digits) - 4) + digits[-4:]
    if len(digits) == 4 and re.search(r"[xX*•]", value):
        return "****" + digits
    return value.strip()


def _clean_value(value: str) -> str:
    return value.strip().strip(" \t|•;,")


def _structured_text(doc: dict[str, Any]) -> str:
    parts = [str(doc.get("extracted_text") or "")]
    pages = doc.get("pages_json")
    if isinstance(pages, str):
        try:
            pages = json.loads(pages)
        except json.JSONDecodeError:
            pages = []
    if isinstance(pages, list):
        for page in pages:
            if isinstance(page, dict) and page.get("text"):
                parts.append(str(page["text"]))
    file_path = doc.get("file_path")
    if file_path:
        try:
            import pymupdf

            pdf = pymupdf.open(str(Path(file_path)))
            try:
                for page in pdf:
                    finder = getattr(page, "find_tables", None)
                    if not finder:
                        continue
                    for table in finder().tables:
                        for row in table.extract():
                            cells = [str(cell or "").strip() for cell in row]
                            for index, cell in enumerate(cells[:-1]):
                                if _normalise_label(cell) in _ALIAS_TO_FIELD and cells[index + 1]:
                                    parts.append(f"{cell}: {cells[index + 1]}")
                            parts.extend(cell for cell in cells if "\n" in cell)
            finally:
                pdf.close()
        except Exception:
            # A table extraction failure must not replace or fabricate the stored text.
            pass
    return "\n".join(part for part in parts if part)


def _labeled_values(text: str, field: str) -> list[tuple[str, str]]:
    aliases = FIELD_LABELS[field]
    alias_pattern = "|".join(re.escape(alias).replace(r"\ ", r"\s+") for alias in sorted(aliases, key=len, reverse=True))
    values: list[tuple[str, str]] = []
    lines = text.splitlines()
    for index, raw_line in enumerate(lines):
        line = re.sub(r"^\s*[•●▪*\-]+\s*", "", raw_line).strip()
        match = re.match(rf"(?i)^\s*(?:{alias_pattern})\s*[:#=\-]\s*(.*?)\s*$", line)
        if match and match.group(1):
            values.append((match.group(0).split(match.group(1), 1)[0].strip(" :#=-"), _clean_value(match.group(1))))
            continue
        if _normalise_label(line.rstrip(":")) in {
            _normalise_label(alias) for alias in FIELD_LABELS[field]
        }:
            next_line = next((candidate.strip() for candidate in lines[index + 1 :] if candidate.strip()), "")
            if next_line and _normalise_label(next_line.rstrip(":")) not in _ALIAS_TO_FIELD:
                values.append((line.rstrip(":"), _clean_value(next_line)))

    # Also accept labels and values laid out on the same line with a bullet prefix.
    if not values:
        inline = re.compile(rf"(?i)(?:^|[|;])\s*(?:{alias_pattern})\s*[:#=]\s*([^|;\n\r]+)")
        values.extend((field, _clean_value(match.group(1))) for match in inline.finditer(text))
    return values


def _date_iso(value: str) -> str | None:
    candidate = value.strip()
    try:
        return date.fromisoformat(candidate[:10]).isoformat()
    except ValueError:
        pass
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y/%m/%d"):
        try:
            from datetime import datetime

            return datetime.strptime(candidate, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _date_key(value: Any) -> str:
    return _date_iso(str(value)) or str(value).strip()[:10]


def extract_facts_from_document(doc: dict[str, Any]) -> dict[str, Any]:
    """Extract labeled facts from stored text and PDF table cells, masking account digits."""
    text = _structured_text(doc)
    facts: dict[str, Any] = {}
    for field in FIELD_LABELS:
        found = _labeled_values(text, field)
        if not found:
            continue
        _, raw_value = found[0]
        if field == "bank_account_masked":
            value = _mask_account(raw_value)
        elif field == "ifsc":
            value = raw_value.upper().replace(" ", "")
        elif field in {"damage_date", "reported_date", "sowing_date"}:
            value = _date_iso(raw_value) or raw_value
        elif field == "area":
            number = re.search(r"\d+(?:,\d{3})*(?:\.\d+)?", raw_value)
            value = number.group(0).replace(",", "") if number else raw_value
            label = _normalise_label(found[0][0])
            facts["area_role"] = "affected" if "affected" in label else "insured" if any(token in label for token in ("insured", "land", "parcel")) else "unknown"
        else:
            value = raw_value
        facts[field] = value

    hierarchy = facts.get("location_hierarchy")
    if hierarchy:
        hierarchy_label = next(
            (label for label, value in _labeled_values(text, "location_hierarchy") if value == hierarchy),
            "",
        )
        parts = [part.strip() for part in re.split(r"\s*(?:/|,|\|)\s*", str(hierarchy)) if part.strip()]
        if len(parts) >= 3:
            label = _normalise_label(hierarchy_label)
            if label.startswith("state"):
                location_parts = {"state": parts[0], "district": parts[1], "block": parts[2]}
                facts["location_hierarchy_kind"] = "state_district_block"
            else:
                location_parts = {"village": parts[0], "block": parts[1], "district": parts[2]}
                facts["location_hierarchy_kind"] = "village_block_district"
            facts["location_parts"] = location_parts
            for field, value in location_parts.items():
                facts.setdefault(field, value)

    if "policy_period" in facts:
        dates = re.findall(r"\d{4}-\d{2}-\d{2}|\d{1,2}[./-]\d{1,2}[./-]\d{4}", facts["policy_period"])
        normalized = [_date_iso(item) for item in dates]
        facts["policy_period"] = " to ".join(item for item in normalized if item) or facts["policy_period"]

    facts["is_synthetic_flagged"] = bool(_SYNTHETIC_PATTERN.search(text))
    return facts


def _normalise_comparison(field: str, value: Any) -> str:
    clean = str(value or "").strip()
    if field == "farmer_name":
        clean = re.sub(r"\s*\([^)]*\)", "", clean)
    if field == "ifsc":
        return re.sub(r"\s+", "", clean).upper()
    return re.sub(r"[^a-z0-9]", "", clean.casefold())


def _peril_group(value: Any) -> str | None:
    if not _present(value):
        return None
    cause = str(value).casefold()
    groups = (
        ("PEST_DISEASE", r"\b(?:pest|disease|insect|locust)\b|कीट|रोग"),
        ("HAIL", r"\bhail\w*\b|ओला"),
        ("DROUGHT", r"\b(?:drought|dry)\b|सूखा"),
        ("RAIN_FLOOD", r"\b(?:rain\w*|waterlog\w*|flood\w*|inundat\w*)\b|बारिश|बाढ़"),
    )
    for group, pattern in groups:
        if re.search(pattern, cause, flags=re.IGNORECASE):
            return group
    normalized = re.sub(r"\s+", " ", cause).strip()
    return f"OTHER:{normalized}"


def _present(value: Any) -> bool:
    return value is not None and str(value).strip().casefold() not in {"", "n/a", "na", "none", "unknown", "not set"}


def _source(source: str, doc_type: str | None, value: Any) -> dict[str, Any]:
    return {"source": source, "doc_type": doc_type, "value": str(value)}


def _sources_for(
    field: str,
    *,
    claim: dict[str, Any],
    profile: dict[str, Any],
    farm: dict[str, Any] | None,
    policy: dict[str, Any] | None,
    documents: list[dict[str, Any]],
    parsed: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    sources: list[dict[str, Any]] = []
    record_values: list[tuple[str, Any]] = []
    if field == "farmer_name":
        record_values = [("Farmer profile", profile.get("full_name"))]
    elif field == "crop":
        record_values = [("Claim record", claim.get("crop_name")), ("Policy record", (policy or {}).get("crop_name"))]
    elif field == "khasra":
        record_values = [("Farm record", (farm or {}).get("survey_or_khasra_number"))]
    elif field == "policy_number":
        record_values = [("Policy record", (policy or {}).get("policy_number"))]
    elif field == "ifsc":
        record_values = []

    for label, value in record_values:
        if _present(value):
            sources.append(_source(label, None, value))
    for doc, facts in zip(documents, parsed):
        value = facts.get(field)
        if _present(value):
            sources.append(
                _source(
                    f"Uploaded document: {doc.get('original_filename') or 'document'}",
                    doc.get("document_type"),
                    value,
                )
            )
    return sources


def _comparison_row(
    field: str,
    label: str,
    claim_value: Any,
    sources: list[dict[str, Any]],
) -> dict[str, Any]:
    distinct = {_normalise_comparison(field, item["value"]) for item in sources}
    if len(sources) < 2:
        status = "MISSING"
        note = f"Not enough recorded sources were found to compare {label.lower()}."
    elif len(distinct) == 1:
        status = "MATCH"
        note = f"Available sources agree on the {label.lower()}."
    else:
        status = "MISMATCH"
        note = f"Recorded values differ for {label.lower()}; review the listed sources."
    return {
        "field": field,
        "label": label,
        "status": status,
        "claim_value": str(claim_value) if _present(claim_value) else None,
        "sources": sources,
        "note": note,
    }


def build_reconciliation_report(
    claim: dict[str, Any],
    profile: dict[str, Any] | None,
    farm: dict[str, Any] | None,
    policy: dict[str, Any] | None,
    documents: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare available records and documents while retaining source-level provenance."""
    profile = profile or {}
    parsed = [extract_facts_from_document(doc) for doc in documents]
    rows: list[dict[str, Any]] = []

    farmer_sources = _sources_for("farmer_name", claim=claim, profile=profile, farm=farm, policy=policy, documents=documents, parsed=parsed)
    rows.append(_comparison_row("farmer_name", "Farmer Name", profile.get("full_name"), farmer_sources))

    crop_sources = _sources_for("crop", claim=claim, profile=profile, farm=farm, policy=policy, documents=documents, parsed=parsed)
    rows.append(_comparison_row("crop", "Crop Name", claim.get("crop_name"), crop_sources))

    area_sources: list[dict[str, Any]] = []
    affected_value = claim.get("affected_area_hectares")
    capacity_values: list[float] = []
    if _present(affected_value):
        area_sources.append(_source("Claim record · affected", None, f"{affected_value} ha"))
    farm_area = (farm or {}).get("area_hectares")
    if _present(farm_area):
        area_sources.append(_source("Farm record · parcel", None, f"{farm_area} ha"))
        capacity_values.append(float(farm_area))
    policy_area = ((policy or {}).get("extracted_conditions") or {}).get("insured_area_hectares")
    if _present(policy_area):
        area_sources.append(_source("Policy record · insured", None, f"{policy_area} ha"))
        capacity_values.append(float(policy_area))
    for doc, facts in zip(documents, parsed):
        if not _present(facts.get("area")):
            continue
        value = float(facts["area"])
        role = facts.get("area_role")
        area_sources.append(_source(f"Uploaded document: {doc.get('original_filename') or 'document'}", doc.get("document_type"), f"{facts['area']} ha"))
        if role in {"insured", "unknown"} and (
            role == "insured" or doc.get("document_type") in {"POLICY_DOCUMENT", "LAND_RECORD"}
        ):
            capacity_values.append(value)
        elif not _present(affected_value):
            affected_value = value

    if not _present(affected_value) or not capacity_values:
        area_status = "MISSING"
        area_note = "Affected area or insured/parcel area is missing from the available sources."
    elif any(float(affected_value) > capacity + 0.001 for capacity in capacity_values):
        area_status = "MISMATCH"
        area_note = "Affected area exceeds at least one recorded insured or parcel area. Review the source documents."
    elif all(abs(float(affected_value) - capacity) <= 0.001 for capacity in capacity_values):
        area_status = "MATCH"
        area_note = "Affected and recorded insured/parcel areas are equal."
    else:
        area_status = "WARNING"
        area_note = "Reported area is a partial loss relative to the recorded insured or parcel area."
    rows.append({
        "field": "area",
        "label": "Land / Insured Area",
        "status": area_status,
        "claim_value": f"{claim.get('affected_area_hectares')} ha" if _present(claim.get("affected_area_hectares")) else (f"{affected_value} ha" if _present(affected_value) else None),
        "sources": area_sources,
        "note": area_note,
    })

    khasra_sources = _sources_for("khasra", claim=claim, profile=profile, farm=farm, policy=policy, documents=documents, parsed=parsed)
    rows.append(_comparison_row("khasra", "Khasra / Parcel No.", (farm or {}).get("survey_or_khasra_number"), khasra_sources))

    policy_sources = _sources_for("policy_number", claim=claim, profile=profile, farm=farm, policy=policy, documents=documents, parsed=parsed)
    rows.append(_comparison_row("policy_number", "Policy Number", (policy or {}).get("policy_number"), policy_sources))

    ifsc_sources = _sources_for("ifsc", claim=claim, profile=profile, farm=farm, policy=policy, documents=documents, parsed=parsed)
    ifsc_values = [str(item["value"]).upper() for item in ifsc_sources]
    placeholder_ifscs = [value for value in ifsc_values if _PLACEHOLDER_IFSC_PATTERN.search(value)]
    if placeholder_ifscs:
        ifsc_status = "WARNING"
        ifsc_note = "A demo or all-zero placeholder IFSC was found. Verify the real bank code before use."
    elif any(not _IFSC_PATTERN.fullmatch(value) for value in ifsc_values):
        ifsc_status = "MISMATCH"
        ifsc_note = "At least one recorded IFSC does not match the standard 11-character format."
    elif len(ifsc_values) >= 2 and len(set(ifsc_values)) == 1:
        ifsc_status = "MATCH"
        ifsc_note = "Available IFSC values agree and match the standard format."
    elif len(ifsc_values) >= 2:
        ifsc_status = "MISMATCH"
        ifsc_note = "Uploaded documents contain different IFSC values."
    else:
        ifsc_status = "MISSING"
        ifsc_note = "No IFSC value was found in the available sources."
    rows.append({"field": "ifsc", "label": "Bank IFSC Code", "status": ifsc_status, "claim_value": ifsc_values[0] if ifsc_values else None, "sources": ifsc_sources, "note": ifsc_note})

    damage_dates = [claim.get("damage_date")] if _present(claim.get("damage_date")) else []
    reported_dates = [claim.get("reported_date")] if _present(claim.get("reported_date")) else []
    date_sources = []
    if damage_dates:
        date_sources.append(_source("Claim record · date of loss", None, damage_dates[0]))
    if reported_dates:
        date_sources.append(_source("Claim record · reported date", None, reported_dates[0]))
    for doc, facts in zip(documents, parsed):
        for field, candidates in (("damage_date", damage_dates), ("reported_date", reported_dates)):
            value = facts.get(field)
            if _present(value):
                candidates.append(value)
                date_sources.append(_source(f"Uploaded document: {doc.get('original_filename') or 'document'} · {field.replace('_', ' ')}", doc.get("document_type"), value))
    damage_value = damage_dates[0] if damage_dates else None
    reported_value = reported_dates[0] if reported_dates else None
    date_conflict = len({_date_key(value) for value in damage_dates}) > 1 or len(
        {_date_key(value) for value in reported_dates}
    ) > 1
    try:
        if not damage_value or not reported_value:
            raise ValueError("missing date")
        loss_date = date.fromisoformat(str(damage_value)[:10])
        report_date = date.fromisoformat(str(reported_value)[:10])
        delay_hours = (report_date - loss_date).total_seconds() / 3600
        if date_conflict:
            delay_status = "MISMATCH"
            delay_note = "Uploaded and claim-record dates differ; review the date sources before relying on this delay."
        elif 0 <= delay_hours <= 72:
            delay_status = "MATCH"
            delay_note = f"Reported {delay_hours:g} hours after the recorded loss date (within 72 hours)."
        else:
            delay_status = "MISMATCH"
            delay_note = f"Reported {delay_hours:g} hours after the recorded loss date; this is outside 0–72 hours."
    except (TypeError, ValueError):
        delay_hours = None
        delay_status = "MISMATCH" if date_conflict else "MISSING"
        delay_note = (
            "Uploaded and claim-record dates differ; review the date sources before relying on this delay."
            if date_conflict
            else "Both a valid date of loss and a reported date are required to calculate delay."
        )
    rows.append({"field": "loss_intimation_delay", "label": "Loss → Intimation Delay", "status": delay_status, "claim_value": f"{delay_hours:g} hours" if delay_hours is not None else None, "sources": date_sources, "note": delay_note})

    claim_cause = claim.get("damage_cause")
    claim_peril = _peril_group(claim_cause)
    cause_sources = []
    if _present(claim_cause):
        cause_sources.append(_source("Claim record", None, claim_cause))
    document_perils: list[tuple[str, str, str]] = []
    peril_labels = {
        "PEST_DISEASE": "pest or disease damage",
        "HAIL": "hail damage",
        "DROUGHT": "drought damage",
        "RAIN_FLOOD": "rain or flood damage",
    }
    for doc, facts in zip(documents, parsed):
        reported_cause = facts.get("reported_cause") or facts.get("cause_of_loss")
        if not _present(reported_cause):
            continue
        group = _peril_group(reported_cause)
        if group is None:
            continue
        filename = doc.get("original_filename") or "uploaded document"
        document_perils.append((filename, str(reported_cause), group))
        cause_sources.append(
            _source(f"Uploaded document: {filename}", doc.get("document_type"), reported_cause)
        )
    if not claim_peril or not document_perils:
        cause_status = "MISSING"
        cause_note = "A claim cause and at least one reported cause from an uploaded document are needed for comparison."
    elif all(group == claim_peril for _, _, group in document_perils):
        cause_status = "MATCH"
        cause_note = f"The claim and uploaded document causes all indicate {peril_labels.get(claim_peril, claim_peril)}."
    else:
        cause_status = "MISMATCH"
        disagreements = "; ".join(
            f"{filename} reports {reported_cause} ({peril_labels.get(group, group)})"
            for filename, reported_cause, group in document_perils
            if group != claim_peril
        )
        cause_note = (
            f"The claim reports {claim_cause} ({peril_labels.get(claim_peril, claim_peril)}), "
            f"but {disagreements}. Correct the cause discrepancy before official filing."
        )
    rows.append({
        "field": "cause_of_loss",
        "label": "Cause of Loss",
        "status": cause_status,
        "claim_value": str(claim_cause) if _present(claim_cause) else None,
        "sources": cause_sources,
        "note": cause_note,
    })

    warnings: list[dict[str, Any]] = []
    if placeholder_ifscs:
        warnings.append({"severity": "HIGH", "field": "ifsc", "message": "Placeholder/demo IFSC value detected; do not use it for a real submission."})
    synthetic_docs = [
        doc.get("original_filename") or "Uploaded document"
        for doc, facts in zip(documents, parsed)
        if facts.get("is_synthetic_flagged")
    ]
    if synthetic_docs:
        warnings.append({"severity": "WARNING", "field": "documents", "message": f"{len(synthetic_docs)} synthetic/test document(s) are present: {', '.join(synthetic_docs)}."})

    def document_value(field: str) -> Any:
        return next((facts.get(field) for facts in parsed if _present(facts.get(field))), None)

    def choose(*values: Any) -> Any:
        return next((value for value in values if _present(value)), None)

    def join_values(values: list[Any], separator: str = " · ") -> str | None:
        return separator.join(str(value) for value in values if _present(value)) or None

    policy_conditions = (policy or {}).get("extracted_conditions") or {}
    farmer_name = choose(document_value("farmer_name"), profile.get("full_name"))
    if _present(farmer_name):
        farmer_name = re.sub(r"\s*\([^)]*\)", "", str(farmer_name)).strip()

    state = choose(document_value("state"), profile.get("state"), (farm or {}).get("state"), (policy or {}).get("state"))
    district = choose(document_value("district"), profile.get("district"), (farm or {}).get("district"), (policy or {}).get("district"))
    block = choose(document_value("block"), (farm or {}).get("tehsil_or_block"), profile.get("block"))
    state_hierarchy = next(
        (facts.get("location_hierarchy") for facts in parsed
         if facts.get("location_hierarchy_kind") == "state_district_block"),
        None,
    )
    state_location = state_hierarchy or join_values([state, district, block], " / ")
    village = choose(document_value("village"), (farm or {}).get("village"), profile.get("village"))
    parcel_location = join_values(
        [f"Village: {village}" if _present(village) else None,
         f"Parcel: {(farm or {}).get('farm_name')}" if _present((farm or {}).get("farm_name")) else None]
    )

    crop = choose(document_value("crop"), claim.get("crop_name"), (policy or {}).get("crop_name"))
    season = choose(document_value("season"), claim.get("crop_season"), (policy or {}).get("season"))
    crop_and_season = join_values([crop, season])
    sowing_details = join_values([
        f"Sowing date: {document_value('sowing_date')}" if _present(document_value("sowing_date")) else None,
        f"Seed variety: {document_value('seed_variety')}" if _present(document_value("seed_variety")) else None,
    ])

    insured_area = next((
        facts.get("area") for doc, facts in zip(documents, parsed)
        if _present(facts.get("area")) and (
            facts.get("area_role") == "insured"
            or (facts.get("area_role") == "unknown" and doc.get("document_type") in {"POLICY_DOCUMENT", "LAND_RECORD"})
        )
    ), None)
    claimed_area = next((
        facts.get("area") for facts in parsed
        if _present(facts.get("area")) and facts.get("area_role") == "affected"
    ), None)
    insured_area = choose(insured_area, policy_conditions.get("insured_area_hectares"), (farm or {}).get("area_hectares"))
    claimed_area = choose(claimed_area, claim.get("affected_area_hectares"))
    area_details = join_values([
        f"Insured: {insured_area} ha" if _present(insured_area) else None,
        f"Claimed: {claimed_area} ha" if _present(claimed_area) else None,
    ], "; ")

    policy_start = (policy or {}).get("coverage_start_date")
    policy_end = (policy or {}).get("coverage_end_date")
    policy_period = choose(
        document_value("policy_period"),
        f"{policy_start} to {policy_end}" if _present(policy_start) or _present(policy_end) else None,
    )
    bank_name = choose(document_value("bank_name"), profile.get("bank_name"), (farm or {}).get("bank_name"))
    bank_account = choose(
        document_value("bank_account_masked"),
        profile.get("bank_account_masked"),
        (farm or {}).get("bank_account_masked"),
    )
    if _present(bank_account) and not re.search(r"[xX*â€¢]", str(bank_account)):
        bank_account = _mask_account(str(bank_account))
    bank_display = join_values([bank_name, bank_account])
    raw_account = choose(profile.get("bank_account_number"), (farm or {}).get("bank_account_number"))
    if not _present(bank_account) and _present(raw_account):
        bank_display = join_values([bank_name, _mask_account(str(raw_account))])

    sum_insured = choose(document_value("sum_insured"), (policy or {}).get("sum_insured_inr"))
    policy_number = choose(document_value("policy_number"), (policy or {}).get("policy_number"))
    document_docket = choose(document_value("docket_ref"), document_value("claim_reference"))
    docket = choose(
        document_docket,
        (claim or {}).get("submitted_confirmation_ref"),
        f"ClaimSaathi ref: {(claim or {}).get('claim_reference')}"
        if _present((claim or {}).get("claim_reference")) else None,
    )
    khatauni = choose(document_value("khatauni"), (farm or {}).get("khatauni_number"), profile.get("khatauni_number"))
    khasra = choose(document_value("khasra"), (farm or {}).get("survey_or_khasra_number"))
    ownership = choose(document_value("ownership"), (farm or {}).get("ownership"), profile.get("ownership"))
    insurer = choose(document_value("insurer"), (policy or {}).get("insurer_name"))
    ifsc = choose(document_value("ifsc"), (profile or {}).get("ifsc"), (farm or {}).get("ifsc"))
    loss_date = choose(document_value("damage_date"), claim.get("damage_date"))
    intimation_date = choose(document_value("reported_date"), claim.get("reported_date"))
    cause_of_loss = choose(document_value("reported_cause"), document_value("cause_of_loss"), claim.get("damage_cause"))
    mobile = choose(document_value("mobile_number"), profile.get("phone_number"))
    crop_stage = choose(document_value("crop_stage"), claim.get("crop_stage"))

    portal_fields = [
        {"label": "Farmer Name", "value": farmer_name},
        {"label": "Mobile No. (OTP on portal)", "value": mobile},
        {"label": "State / District / Block", "value": state_location},
        {"label": "Village / Parcel Location", "value": parcel_location},
        {"label": "Insurer Name", "value": insurer},
        {"label": "Policy Number", "value": policy_number},
        {"label": "Claim / Intimation Docket", "value": docket},
        {"label": "Crop & Season", "value": crop_and_season},
        {"label": "Sowing Date & Seed Variety", "value": sowing_details},
        {"label": "Crop Stage at Loss", "value": crop_stage},
        {"label": "Khasra / Survey Number", "value": khasra},
        {"label": "Khatauni Reference", "value": khatauni},
        {"label": "Land Ownership Type", "value": ownership},
        {"label": "Insured / Claimed Area", "value": area_details},
        {"label": "Sum Insured", "value": f"INR {sum_insured}" if _present(sum_insured) else None},
        {"label": "Policy Period", "value": policy_period},
        {"label": "Bank Name & Masked Account", "value": bank_display},
        {"label": "Bank IFSC Code", "value": ifsc},
        {"label": "Date of Loss", "value": loss_date},
        {"label": "Reported / Intimation Date", "value": intimation_date},
        {"label": "Cause of Loss (from PDF)", "value": cause_of_loss},
        {"label": "Estimated Loss % (Portal)", "value": "Enter the estimated loss percentage manually on the official portal."},
        {"label": "Aadhaar / e-KYC (Official Portal)", "value": "Verify directly on pmfby.gov.in; Aadhaar/e-KYC is not stored locally."},
        {"label": "Live Geo-Tagged Photo/Video", "value": "Capture a fresh photo/video inside the official Crop Insurance App."},
    ]

    status_counts = {status: sum(1 for row in rows if row["status"] == status) for status in ("MATCH", "MISMATCH", "WARNING", "MISSING")}
    return {
        "documents_scanned": len(documents),
        "structured_docs_parsed": sum(1 for facts in parsed if any(key != "is_synthetic_flagged" for key in facts)),
        "match_count": status_counts["MATCH"],
        "mismatch_count": status_counts["MISMATCH"],
        "warning_count": status_counts["WARNING"] + int(bool(synthetic_docs)),
        "rows": rows,
        "warnings": warnings,
        "portal_autofill_fields": portal_fields,
    }
