"""Idempotent synthetic demo data seeder for instant local demonstration.

All demo records and PDFs are explicitly labeled as SYNTHETIC DEMO DATA.
"""

from datetime import date, timedelta
from pathlib import Path

from app.core.auth import hash_password
from app.core.db import db_session, now_iso, to_json

DEMO_USER_ID = "demo-farmer-001"
DEMO_EMAIL = "demo@claimsaathi.local"
DEMO_PASSWORD = "Farmer@123"


def _write_synthetic_pdf(target: Path, title: str, lines: list[str]) -> tuple[int, str]:
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        import pymupdf

        doc = pymupdf.open()
        page = doc.new_page()
        y = 60
        page.insert_text((50, y), title, fontsize=15)
        y += 30
        for line in lines:
            page.insert_text((50, y), line[:105], fontsize=10.5)
            y += 18
            if y > 770:
                page = doc.new_page()
                y = 60
        doc.save(str(target))
        doc.close()
    except Exception:
        # Minimal valid PDF fallback if PyMuPDF ever fails
        target.write_bytes(
            b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
        )
    data = target.read_bytes()
    return len(data), "\n".join([title, *lines])


def _ensure_demo_area_mismatch_document(conn, upload_root: Path) -> None:
    claim = conn.execute(
        "SELECT id, policy_id FROM claims WHERE id = ?", ("demo-claim-001",)
    ).fetchone()
    if not claim:
        return
    storage_path = f"{DEMO_USER_ID}/synthetic_demo_land_record_area_mismatch.pdf"
    file_path = upload_root / storage_path

    lines = [
        "SYNTHETIC DEMO DOCUMENT - NOT AN OFFICIAL LAND RECORD",
        "Insured Farmer: Ramesh Kumar (Demo Farmer)",
        "Crop: Wheat",
        "Policy Number: DEMO-PMFBY-HR-2026-0091",
        "Khasra Number: KH-248/12",
        "Recorded Area: 1.5 Hectares",
        "Cause of Loss: Hailstorm",
        "DELIBERATE DEMO MISMATCH: Farm and policy records show 2.5 hectares.",
        "DELIBERATE CAUSE MISMATCH: Claim record says heavy rainfall and waterlogging.",
    ]
    file_size, extracted_text = _write_synthetic_pdf(
        file_path,
        "SYNTHETIC DEMO LAND RECORD WITH DELIBERATE AREA MISMATCH",
        lines,
    )
    now = now_iso()
    conn.execute(
        """
        INSERT OR IGNORE INTO documents (
          id, farmer_id, claim_id, policy_id, storage_path, original_filename,
          mime_type, file_size_bytes, document_type, extraction_status,
          extraction_method, extraction_confidence, extracted_text, pages_json,
          created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, 'application/pdf', ?, 'SUPPORTING_DOCUMENT',
          'COMPLETED', 'synthetic_demo_text', 1.0, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
          farmer_id = excluded.farmer_id,
          claim_id = excluded.claim_id,
          policy_id = excluded.policy_id,
          storage_path = excluded.storage_path,
          original_filename = excluded.original_filename,
          file_size_bytes = excluded.file_size_bytes,
          document_type = excluded.document_type,
          extraction_status = excluded.extraction_status,
          extraction_method = excluded.extraction_method,
          extraction_confidence = excluded.extraction_confidence,
          extracted_text = excluded.extracted_text,
          pages_json = excluded.pages_json,
          updated_at = excluded.updated_at
        """,
        (
            "demo-doc-area-mismatch",
            DEMO_USER_ID,
            claim["id"],
            claim["policy_id"],
            storage_path,
            "SYNTHETIC_DEMO_LAND_RECORD_AREA_MISMATCH.pdf",
            file_size,
            extracted_text,
            '[{"page": 1}]',
            now,
            now,
        ),
    )


def seed_demo_data(db_path: Path, upload_root: Path) -> None:
    """Create clearly labeled synthetic farmer, farm, policy, documents, and 2 demo claims."""
    now = now_iso()
    today = date.today()
    damage_dt = (today - timedelta(days=2)).isoformat()
    cov_start = (today - timedelta(days=90)).isoformat()
    cov_end = (today + timedelta(days=90)).isoformat()
    rej_damage_dt = (today - timedelta(days=45)).isoformat()

    with db_session(db_path) as conn:
        existing = conn.execute("SELECT id FROM auth_users WHERE id = ?", (DEMO_USER_ID,)).fetchone()
        if existing:
            _ensure_demo_area_mismatch_document(conn, upload_root)
            return

        conn.execute(
            "INSERT INTO auth_users (id, email, password_hash, is_demo, created_at) VALUES (?, ?, ?, 1, ?)",
            (DEMO_USER_ID, DEMO_EMAIL, hash_password(DEMO_PASSWORD), now),
        )
        conn.execute(
            """
            INSERT INTO profiles (id, full_name, preferred_language, phone_number, state, district, village, onboarding_completed, created_at, updated_at)
            VALUES (?, ?, 'hi', ?, ?, ?, ?, 1, ?, ?)
            """,
            (DEMO_USER_ID, "Ramesh Kumar (Demo Farmer)", "+91-90000-00001", "Haryana", "Karnal", "Nissing", now, now),
        )

        farm_id = "demo-farm-001"
        conn.execute(
            """
            INSERT INTO farms (id, farmer_id, farm_name, survey_or_khasra_number, state, district, tehsil_or_block, village, area_hectares, irrigation_type, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (farm_id, DEMO_USER_ID, "North Canal Wheat Field (Demo)", "KH-248/12", "Haryana", "Karnal", "Nissing", "Nissing", 2.5, "Canal + Tube-well", now, now),
        )

        policy_id = "demo-policy-001"
        extracted_conditions = {
            "coverage_risks": [
                "Localized heavy rainfall & waterlogging (Clause 4.2, Page 1)",
                "Hailstorm and cyclone damage (Clause 4.3, Page 1)",
                "Unseasonal rainfall post-harvest within 14 days (Clause 5.1, Page 1)",
            ],
            "exclusions": [
                "Damage due to negligence or poor drainage maintenance (Clause 7.1, Page 1)",
                "Crop mismatch between policy schedule and field inspection (Clause 7.4, Page 1)",
            ],
            "intimation_window_hours": 72,
            "deadline_clause_ref": "Clause 8.1, Page 1 (SYNTHETIC DEMO POLICY)",
            "required_documents": [
                "Policy Copy",
                "Land Record (Khasra/Khatauni)",
                "Sowing Certificate",
                "Field Damage Photos",
                "Bank Passbook",
                "Loss Intimation Docket",
            ],
            "is_demo": True,
        }
        conn.execute(
            """
            INSERT INTO policies (id, farmer_id, policy_number, scheme_name, insurer_name, season, crop_name, state, district, coverage_start_date, coverage_end_date, sum_insured_inr, extracted_conditions, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                policy_id, DEMO_USER_ID, "DEMO-PMFBY-HR-2026-0091",
                "PMFBY Rabi Crop Cover (Synthetic Demo Policy)",
                "Demo Agri Insurance Co.", "Rabi 2026", "Wheat", "Haryana", "Karnal",
                cov_start, cov_end, 145000.0, to_json(extracted_conditions), now, now,
            ),
        )

        # Claim 1: Active heavy rainfall wheat damage claim (intentionally missing land record & bank passbook so agents shine!)
        claim1_id = "demo-claim-001"
        conn.execute(
            """
            INSERT INTO claims (
              id, farmer_id, farm_id, policy_id, claim_reference, crop_name, damage_cause,
              damage_date, reported_date, description, affected_area_hectares,
              status, eligibility_status, readiness_score, is_demo_data, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'COLLECTING_EVIDENCE', NULL, NULL, 1, ?, ?)
            """,
            (
                claim1_id, DEMO_USER_ID, farm_id, policy_id, "CS-DEMO-2026-001",
                "Wheat", "Heavy Rainfall / Waterlogging", damage_dt, today.isoformat(),
                "Standing wheat crop damaged due to continuous heavy rainfall and waterlogging on approximately 2.0 hectares. (SYNTHETIC DEMO CLAIM)",
                2.0, now, now,
            ),
        )

        # Real synthetic PDF for Policy
        pol_rel = f"{DEMO_USER_ID}/demo_policy_pmfby.pdf"
        pol_lines = [
            "SYNTHETIC DEMO DOCUMENT - NOT AN OFFICIAL GOVERNMENT POLICY",
            "Policy Number: DEMO-PMFBY-HR-2026-0091",
            "Insured Farmer: Ramesh Kumar (Demo Farmer)",
            "District: Karnal, Haryana | Crop: Wheat | Insured Area: 2.5 Hectares",
            f"Coverage Period: {cov_start} to {cov_end}",
            "Sum Insured: INR 1,45,000",
            "Clause 4.2: Covers localized heavy rainfall, inundation, and waterlogging.",
            "Clause 7.1: Excludes intentional damage or gross negligence.",
            "Clause 7.4: Excludes claims where sown crop differs from insured crop.",
            "Clause 8.1: Farmer should intimate localized loss within 72 hours of event.",
            "Required Documents: Policy Copy, Land Record (Khasra/Khatauni), Sowing Certificate,",
            "Field Damage Photos, Bank Passbook/IFSC, and Loss Intimation Docket.",
        ]
        pol_size, pol_text = _write_synthetic_pdf(upload_root / pol_rel, "SYNTHETIC CROP INSURANCE POLICY SCHEDULE", pol_lines)
        conn.execute(
            """
            INSERT INTO documents (
              id, farmer_id, claim_id, policy_id, storage_path, original_filename, mime_type,
              file_size_bytes, document_type, extraction_status, extraction_method,
              extraction_confidence, extracted_text, pages_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'application/pdf', ?, 'POLICY_DOCUMENT', 'COMPLETED', 'pymupdf_text', 0.94, ?, ?, ?, ?)
            """,
            ("demo-doc-policy", DEMO_USER_ID, claim1_id, policy_id, pol_rel, "demo_pmfby_policy.pdf", pol_size, pol_text, to_json([{"page": 1, "text": pol_text}]), now, now),
        )

        # Real synthetic PDF for Loss Intimation Docket
        int_rel = f"{DEMO_USER_ID}/demo_intimation_docket.pdf"
        int_lines = [
            "SYNTHETIC DEMO DOCUMENT",
            "Docket Ref: INT-HR-2026-88412",
            "Farmer: Ramesh Kumar (Demo Farmer) | Crop: Wheat | Area Affected: 2.0 Hectares",
            f"Date of Loss: {damage_dt} | Reported Date: {today.isoformat()}",
            "Cause: Heavy Rainfall and Waterlogging in Karnal district.",
        ]
        int_size, int_text = _write_synthetic_pdf(upload_root / int_rel, "CROP LOSS INTIMATION ACKNOWLEDGEMENT (DEMO)", int_lines)
        conn.execute(
            """
            INSERT INTO documents (
              id, farmer_id, claim_id, storage_path, original_filename, mime_type,
              file_size_bytes, document_type, extraction_status, extraction_method,
              extraction_confidence, extracted_text, pages_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, 'application/pdf', ?, 'LOSS_INTIMATION', 'COMPLETED', 'pymupdf_text', 0.91, ?, ?, ?, ?)
            """,
            ("demo-doc-intimation", DEMO_USER_ID, claim1_id, int_rel, "demo_intimation_docket.pdf", int_size, int_text, to_json([{"page": 1, "text": int_text}]), now, now),
        )

        _ensure_demo_area_mismatch_document(conn, upload_root)

        # Initial extracted evidence items for Claim 1
        conn.execute(
            """
            INSERT INTO evidence_items (id, claim_id, document_id, fact_key, fact_value, source_page, extraction_method, confidence, verification_status, notes, extracted_at)
            VALUES (?, ?, ?, 'crop_name', 'Wheat', 1, 'pymupdf_text', 0.94, 'CORROBORATED', 'Matches policy schedule and intimation docket.', ?)
            """,
            ("demo-ev-1", claim1_id, "demo-doc-policy", now),
        )
        conn.execute(
            """
            INSERT INTO evidence_items (id, claim_id, document_id, fact_key, fact_value, source_page, extraction_method, confidence, verification_status, notes, extracted_at)
            VALUES (?, ?, ?, 'land_area_hectares', '2.5 ha', 1, 'pymupdf_text', 0.92, 'CORROBORATED', 'Matches farm profile area (2.5 ha).', ?)
            """,
            ("demo-ev-2", claim1_id, "demo-doc-policy", now),
        )
        conn.execute(
            """
            INSERT INTO evidence_items (id, claim_id, document_id, fact_key, fact_value, source_page, extraction_method, confidence, verification_status, notes, extracted_at)
            VALUES (?, ?, NULL, 'land_record_khasra', 'Not uploaded yet', NULL, 'gap_check', 1.0, 'MISSING', 'Upload Khasra/Khatauni land record to complete verification.', ?)
            """,
            ("demo-ev-3", claim1_id, now),
        )

        # Claim 2: Rejected claim with a synthetic rejection letter for Rejection Agent demo
        claim2_id = "demo-claim-002"
        conn.execute(
            """
            INSERT INTO claims (
              id, farmer_id, farm_id, policy_id, claim_reference, crop_name, damage_cause,
              damage_date, reported_date, description, affected_area_hectares,
              status, eligibility_status, readiness_score, is_demo_data, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'REJECTED', 'CONDITION_NOT_SATISFIED', 58.0, 1, ?, ?)
            """,
            (
                claim2_id, DEMO_USER_ID, farm_id, policy_id, "CS-DEMO-2026-002",
                "Wheat", "Hailstorm", rej_damage_dt, (today - timedelta(days=43)).isoformat(),
                "Hailstorm lodged wheat crop in eastern corner of plot. Insurer issued a demo rejection letter citing delayed intimation. (SYNTHETIC DEMO CLAIM)",
                1.2, now, now,
            ),
        )
        rej_rel = f"{DEMO_USER_ID}/demo_rejection_letter.pdf"
        rej_lines = [
            "SYNTHETIC DEMO REJECTION LETTER - NOT AN OFFICIAL INSURER LETTER",
            "Claim Reference: CS-DEMO-2026-002 | Policy: DEMO-PMFBY-HR-2026-0091",
            "Decision: Claim Repudiated / Rejected",
            "Reason 1: Loss intimation alleged to be beyond the 72-hour window under Clause 8.1.",
            "Reason 2: Insufficient field-level damage photographs submitted with assessment form.",
            f"Recorded Date of Loss: {rej_damage_dt}",
            f"Recorded Intimation Date: {(today - timedelta(days=43)).isoformat()} (within 48 hours!)",
            "Note: Farmer may submit a written grievance or appeal with supporting docket proof.",
        ]
        rej_size, rej_text = _write_synthetic_pdf(upload_root / rej_rel, "CLAIM REPUDIATION NOTICE (SYNTHETIC DEMO)", rej_lines)
        conn.execute(
            """
            INSERT INTO documents (
              id, farmer_id, claim_id, storage_path, original_filename, mime_type,
              file_size_bytes, document_type, extraction_status, extraction_method,
              extraction_confidence, extracted_text, pages_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, 'application/pdf', ?, 'REJECTION_LETTER', 'COMPLETED', 'pymupdf_text', 0.93, ?, ?, ?, ?)
            """,
            ("demo-doc-rejection", DEMO_USER_ID, claim2_id, rej_rel, "demo_rejection_letter.pdf", rej_size, rej_text, to_json([{"page": 1, "text": rej_text}]), now, now),
        )

        # Open starter reminder for Claim 1
        conn.execute(
            """
            INSERT INTO reminders (id, claim_id, title, message, remind_at, source_clause, is_acknowledged, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 0, ?)
            """,
            (
                "demo-rem-1", claim1_id,
                "Confirm loss intimation within 72-hour policy window",
                "Verify docket reference INT-HR-2026-88412 and upload missing Khasra/Khatauni land record.",
                (today + timedelta(days=1)).isoformat() + "T10:00:00+00:00",
                "Clause 8.1, Page 1 (Demo Policy)", now,
            ),
        )
