"""Tests for sourced claim consistency checks and the synthetic demo sample."""

from app.core.db import db_session, init_db
from app.intelligence.engine import detect_contradictions
from app.services.demo_seed import DEMO_USER_ID, seed_demo_data


def test_cross_record_checks_show_match_mismatch_and_missing_sources() -> None:
    claim = {"crop_name": "Wheat", "affected_area_hectares": 2.0}
    farm = {"area_hectares": 2.5, "survey_or_khasra_number": "KH-248/12"}
    policy = {"crop_name": "Wheat", "policy_number": "POL-001"}
    farmer = {"full_name": "Asha Kumar"}
    documents = [
        {
            "id": "policy-doc",
            "original_filename": "policy.pdf",
            "extracted_text": (
                "Insured Farmer: Asha Kumar\nPolicy Number: POL-001\n"
                "Crop: Wheat\nInsured Area: 2.5 Hectares"
            ),
        },
        {
            "id": "land-doc",
            "original_filename": "land-record.pdf",
            "extracted_text": (
                "Farmer: Asha Kumar\nKhasra Number: KH-248/12\n"
                "Recorded Area: 1.5 Hectares"
            ),
        },
    ]

    result = detect_contradictions(
        claim, farm, policy, [], farmer=farmer, documents=documents
    )
    checks = {check["field"]: check for check in result["checks"]}

    assert checks["farmer_name"]["status"] == "Match"
    assert checks["crop"]["status"] == "Match"
    assert checks["affected_vs_insured_area"]["status"] == "Mismatch"
    assert checks["khasra"]["status"] == "Match"
    assert checks["policy_number"]["status"] == "Match"
    assert any(
        source["source"] == "Uploaded document: land-record.pdf"
        and source["value"] == "1.5 ha"
        for source in checks["affected_vs_insured_area"]["sources"]
    )

    missing = detect_contradictions({"crop_name": "Wheat"}, None, None, [])
    missing_checks = {check["field"]: check for check in missing["checks"]}
    assert all(check["status"] == "Missing" for check in missing_checks.values())
    assert missing_checks["crop"]["sources"] == [
        {"source": "Claim", "value": "Wheat"}
    ]
    assert all(
        not check["sources"]
        for field, check in missing_checks.items()
        if field != "crop"
    )


def test_demo_seed_adds_area_mismatch_document_even_when_demo_user_exists(
    tmp_path,
) -> None:
    db_path = tmp_path / "demo.db"
    upload_root = tmp_path / "uploads"
    init_db(db_path)
    seed_demo_data(db_path, upload_root)
    seed_demo_data(db_path, upload_root)

    with db_session(db_path) as conn:
        claim = dict(conn.execute(
            "SELECT * FROM claims WHERE id = 'demo-claim-001'"
        ).fetchone())
        farm = dict(conn.execute(
            "SELECT * FROM farms WHERE id = ?", (claim["farm_id"],)
        ).fetchone())
        policy = dict(conn.execute(
            "SELECT * FROM policies WHERE id = ?", (claim["policy_id"],)
        ).fetchone())
        farmer = dict(conn.execute(
            "SELECT * FROM profiles WHERE id = ?", (DEMO_USER_ID,)
        ).fetchone())
        documents = [dict(row) for row in conn.execute(
            "SELECT * FROM documents WHERE claim_id = ?", (claim["id"],)
        ).fetchall()]
        mismatch_docs = [
            doc for doc in documents
            if doc["id"] == "demo-doc-area-mismatch"
        ]

    assert len(mismatch_docs) == 1
    assert "SYNTHETIC" in mismatch_docs[0]["original_filename"]
    checks = detect_contradictions(
        claim,
        farm,
        policy,
        [],
        farmer=farmer,
        documents=documents,
    )["checks"]
    by_field = {check["field"]: check for check in checks}
    assert by_field["farmer_name"]["status"] == "Match"
    assert by_field["crop"]["status"] == "Match"
    assert by_field["khasra"]["status"] == "Match"
    assert by_field["policy_number"]["status"] == "Match"
    area_check = next(
        check for check in checks if check["field"] == "affected_vs_insured_area"
    )
    assert area_check["status"] == "Mismatch"
    assert any(
        source["source"] == "Uploaded document: SYNTHETIC_DEMO_LAND_RECORD_AREA_MISMATCH.pdf"
        for source in area_check["sources"]
    )
