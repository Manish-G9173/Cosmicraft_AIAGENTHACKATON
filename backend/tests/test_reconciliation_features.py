"""Tests for explicit policy extraction, reconciliation, and weather series."""

from datetime import date, timedelta
from io import BytesIO

import pymupdf
from PIL import Image

from app.ai.agents.engine import _build_dynamic_plan, _understand_intent
from app.ai.providers.base import AIResponse
from app.api.v1 import documents as documents_api
from app.core.db import db_session
from app.integrations import weather as weather_module
from app.intelligence.policy_parser import parse_policy_metadata_from_text
from app.intelligence.reconciliation import build_reconciliation_report, extract_facts_from_document


def test_policy_parser_extracts_only_printed_metadata() -> None:
    result = parse_policy_metadata_from_text(
        """Pradhan Mantri Fasal Bima Yojana (PMFBY)
Policy Number: PM-2026-77
Crop: Wheat
Season: Rabi 2026
Coverage Period: 2026-01-01 to 2026-12-31
Sum Insured: INR 48,000
Loss must be intimated within 72 hours.
Coverage includes hail and flood.
Exclusions: intentional damage.
"""
    )

    assert result["scheme_name"] == "PMFBY"
    assert result["policy_number"] == "PM-2026-77"
    assert result["coverage_start_date"] == "2026-01-01"
    assert result["coverage_end_date"] == "2026-12-31"
    assert result["intimation_window_hours"] == 72
    assert result["sum_insured_inr"] == 48000
    assert result["coverage_risks"] == ["Coverage includes hail and flood."]
    assert result["exclusions"] == ["Exclusions: intentional damage."]
    assert parse_policy_metadata_from_text("unrelated text")["intimation_window_hours"] is None


def test_reconciliation_parses_provenance_masks_accounts_and_flags_integrity() -> None:
    doc = {
        "original_filename": "SYNTHETIC_DEMO.pdf",
        "document_type": "LAND_RECORD",
        "extracted_text": (
            "Insured Farmer: Asha Rao (Demo Farmer)\nPolicy Number: P-77\n"
            "Crop: Rice\nRecorded Area: 1.5 ha\nKhasra Number: K-20\n"
            "Bank Account Number: 123456789012\nIFSC Code: DEMO0000000\n"
            "Date of Loss: 2026-06-01\nReported Date: 2026-06-03\n"
            "Cause of Loss: Hail\nThis is synthetic, not a real document."
        ),
    }
    facts = extract_facts_from_document(doc)
    assert facts["bank_account_masked"] == "********9012"
    assert facts["is_synthetic_flagged"] is True

    report = build_reconciliation_report(
        {"crop_name": "Wheat", "damage_cause": "Rain", "damage_date": "2026-06-01", "reported_date": "2026-06-03", "affected_area_hectares": 2.0},
        {"full_name": "Asha Rao"},
        {"area_hectares": 2.0, "survey_or_khasra_number": "K-20"},
        {"policy_number": "P-77", "crop_name": "Wheat"},
        [doc],
    )
    rows = {row["field"]: row for row in report["rows"]}
    assert rows["farmer_name"]["status"] == "MATCH"
    assert rows["crop"]["status"] == "MISMATCH"
    assert rows["area"]["status"] == "MISMATCH"
    assert rows["ifsc"]["status"] == "WARNING"
    assert rows["loss_intimation_delay"]["status"] == "MATCH"
    assert rows["cause_of_loss"]["status"] == "MISMATCH"
    assert report["mismatch_count"] == 3
    assert report["warning_count"] == 2
    assert len(report["portal_autofill_fields"]) == 24

    conflicting_doc = dict(doc, extracted_text=doc["extracted_text"].replace(
        "Date of Loss: 2026-06-01", "Date of Loss: 2026-06-02"
    ))
    conflicting_report = build_reconciliation_report(
        {"damage_date": "2026-06-01", "reported_date": "2026-06-03"},
        {"full_name": "Asha Rao"}, None, None, [conflicting_doc],
    )
    date_row = next(row for row in conflicting_report["rows"] if row["field"] == "loss_intimation_delay")
    assert date_row["status"] == "MISMATCH"


def test_reconciliation_extracts_location_and_adds_cause_row_for_five_documents() -> None:
    documents = [
        {
            "original_filename": "test_policy.pdf",
            "document_type": "POLICY_DOCUMENT",
            "extracted_text": (
                "Insured Farmer: Kavita Singh\nInsurer: Crop Assurance Co\n"
                "Policy Number: POL-71\nState / District / Block: Madhya Pradesh / Indore / Mhow\n"
                "Crop: Soybean\nSeason: Kharif\nInsured Area: 3.0 ha\n"
                "Sum Insured: INR 120000\nPolicy Period: 2026-06-01 to 2026-10-31"
            ),
        },
        {
            "original_filename": "test_land_record.pdf",
            "document_type": "LAND_RECORD",
            "extracted_text": (
                "Village: Palda\nKhasra Number: K-4\nKhatauni Reference: KH-8\n"
                "Land relationship: Owner\nRecorded Area: 3.0 ha"
            ),
        },
        {
            "original_filename": "test_sowing_certificate.pdf",
            "document_type": "SOWING_CERTIFICATE",
            "extracted_text": (
                "Illustrative sowing date: 2026-06-15\nSeed variety: JS-335\n"
                "Crop Stage at Loss: Vegetative"
            ),
        },
        {
            "original_filename": "test_bank_sheet.pdf",
            "document_type": "BANK_PASSBOOK",
            "extracted_text": (
                "Bank Name: Bank of India\nBank Account Number: 012345678901\n"
                "IFSC Code: BKID0000001"
            ),
        },
        {
            "original_filename": "test_loss_intimation.pdf",
            "document_type": "LOSS_INTIMATION",
            "extracted_text": (
                "Claim Reference: C-1\nDocket Reference: D-91\nDate of Loss: 2026-07-01\n"
                "Reported Date: 2026-07-02\nReported cause: Insect attack / pest infestation"
            ),
        },
    ]
    claim = {
        "claim_reference": "C-1",
        "crop_name": "Soybean",
        "crop_season": "Kharif",
        "damage_cause": "Pest / Disease Attack",
        "damage_date": "2026-07-01",
        "reported_date": "2026-07-02",
        "affected_area_hectares": 1.0,
    }
    profile = {"full_name": "Kavita Singh", "phone_number": "9876501234", "state": "Madhya Pradesh"}
    farm = {
        "farm_name": "East Parcel",
        "village": "Palda",
        "district": "Indore",
        "tehsil_or_block": "Mhow",
        "area_hectares": 3.0,
        "survey_or_khasra_number": "K-4",
    }
    policy = {
        "policy_number": "POL-71",
        "insurer_name": "Crop Assurance Co",
        "crop_name": "Soybean",
        "season": "Kharif",
        "sum_insured_inr": 120000,
        "coverage_start_date": "2026-06-01",
        "coverage_end_date": "2026-10-31",
    }

    report = build_reconciliation_report(claim, profile, farm, policy, documents)
    causes = [row for row in report["rows"] if row["field"] == "cause_of_loss"]
    assert causes[0]["status"] == "MATCH"
    assert report["documents_scanned"] == 5
    assert len(report["portal_autofill_fields"]) == 24
    fields = {field["label"]: field["value"] for field in report["portal_autofill_fields"]}
    assert fields["State / District / Block"] == "Madhya Pradesh / Indore / Mhow"
    assert fields["Insurer Name"] == "Crop Assurance Co"
    assert fields["Sowing Date & Seed Variety"] == "Sowing date: 2026-06-15 · Seed variety: JS-335"
    assert fields["Land Ownership Type"] == "Owner"
    assert fields["Bank Name & Masked Account"] == "Bank of India · ********8901"
    assert "012345678901" not in str(fields["Bank Name & Masked Account"])
    assert "manually" in fields["Estimated Loss % (Portal)"]
    assert "not stored locally" in fields["Aadhaar / e-KYC (Official Portal)"]
    assert "fresh" in fields["Live Geo-Tagged Photo/Video"]

    documents[-1] = dict(
        documents[-1],
        extracted_text=documents[-1]["extracted_text"].replace(
            "Insect attack / pest infestation", "Heavy rainfall and temporary waterlogging"
        ),
    )
    mismatch_report = build_reconciliation_report(claim, profile, farm, policy, documents)
    mismatch = next(row for row in mismatch_report["rows"] if row["field"] == "cause_of_loss")
    assert mismatch["status"] == "MISMATCH"
    assert "Heavy rainfall" in mismatch["note"]
    assert "before official filing" in mismatch["note"]


def test_cause_peril_groups_match_english_and_hindi_synonyms() -> None:
    synonym_pairs = [
        ("Pest / Disease Attack", "कीट का हमला"),
        ("Hailstorm", "ओला"),
        ("सूखा", "dry spell"),
        ("बारिश", "temporary waterlogging"),
    ]
    for claim_cause, document_cause in synonym_pairs:
        report = build_reconciliation_report(
            {"damage_cause": claim_cause}, None, None, None,
            [{"original_filename": "loss_intimation.pdf", "document_type": "LOSS_INTIMATION", "extracted_text": f"Reported cause: {document_cause}"}],
        )
        cause_row = next(row for row in report["rows"] if row["field"] == "cause_of_loss")
        assert cause_row["status"] == "MATCH", (claim_cause, document_cause, cause_row)


def test_prepare_intent_precedes_monitoring_for_mixed_request() -> None:
    objective = "Analyze my policy, verify evidence, check deadlines, and prepare a claim draft"
    understanding = _understand_intent(objective)
    assert understanding["intent"] == "PREPARE_CLAIM"
    plan = _build_dynamic_plan(
        understanding["intent"],
        {"policy_id": "policy-1"},
        [{"id": "doc-1"}],
        12,
    )
    assert len(plan) == 8
    assert {step["tool"] for step in plan} >= {
        "analyze_policy", "extract_evidence", "detect_missing_evidence", "calculate_deadline"
    }


def test_policy_upload_links_policy_and_claim_detail_returns_reconciliation_and_pdf(client, test_settings) -> None:
    registration = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Asha Rao", "email": "policy-upload@example.com", "password": "StrongPassword123", "preferred_language": "en"},
    )
    headers = {"Authorization": f"Bearer {registration.json()['access_token']}"}
    farm = client.post(
        "/api/v1/farms", headers=headers,
        json={"farm_name": "North Field", "survey_or_khasra_number": "K-20", "state": "Haryana", "district": "Karnal", "area_hectares": 2.0},
    ).json()
    claim = client.post(
        "/api/v1/claims", headers=headers,
        json={"farm_id": farm["id"], "crop_name": "Wheat", "damage_cause": "Hail", "damage_date": "2026-06-01", "affected_area_hectares": 1.5},
    ).json()

    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_textbox((50, 50, 545, 300), "PMFBY\nPolicy Number: PM-88\nCrop: Wheat\nSeason: Kharif\nCoverage Period: 2026-01-01 to 2026-12-31\nSum Insured: INR 30000\nIntimate within 72 hours.\nInsured Area: 2.0 hectares")
    content = pdf.tobytes()
    pdf.close()
    uploaded = client.post(
        "/api/v1/documents/upload", headers=headers,
        data={"claim_id": claim["id"], "document_type_override": "POLICY_DOCUMENT"},
        files={"file": ("policy.pdf", BytesIO(content), "application/pdf")},
    )
    assert uploaded.status_code == 201, uploaded.text
    assert uploaded.json()["document"]["policy_id"]

    detail_response = client.get(f"/api/v1/claims/{claim['id']}", headers=headers)
    assert detail_response.status_code == 200, detail_response.text
    detail = detail_response.json()
    assert detail["claim"]["policy_id"] == uploaded.json()["document"]["policy_id"]
    assert detail["policy"]["policy_number"] == "PM-88"
    assert detail["policy"]["extracted_conditions"]["intimation_window_hours"] == 72
    assert detail["intelligence"]["deadline"]["intimation_window_hours"] == 72
    assert len(detail["reconciliation"]["portal_autofill_fields"]) == 24
    assert detail["reconciliation"]["match_count"] > 0
    assert all("extracted_text" not in document for document in detail["documents"])
    with db_session(test_settings.db_path) as conn:
        persisted = conn.execute("SELECT readiness_score, eligibility_status FROM claims WHERE id = ?", (claim["id"],)).fetchone()
    assert persisted["readiness_score"] is not None
    assert persisted["eligibility_status"]

    report_response = client.get(f"/api/v1/claims/{claim['id']}/report.pdf", headers=headers)
    assert report_response.status_code == 200
    assert report_response.content.startswith(b"%PDF-")
    rendered = pymupdf.open(stream=report_response.content, filetype="pdf")
    report_text = "\n".join(page.get_text() for page in rendered)
    rendered.close()
    assert "Cross-Document Verification" in report_text


def test_weather_endpoint_and_open_meteo_return_honest_series(client, test_settings, monkeypatch) -> None:
    registration = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Weather Farmer", "email": "weather@example.com", "password": "StrongPassword123", "preferred_language": "en"},
    )
    headers = {"Authorization": f"Bearer {registration.json()['access_token']}"}
    claim = client.post(
        "/api/v1/claims", headers=headers,
        json={"crop_name": "Rice", "damage_cause": "Rain", "damage_date": date.today().isoformat()},
    ).json()
    disabled = client.get(f"/api/v1/claims/{claim['id']}/weather", headers=headers)
    assert disabled.status_code == 200
    assert disabled.json()["status"] == "DISABLED"
    assert disabled.json()["series"] == []
    assert "cannot independently prove" in disabled.json()["disclaimer"]

    event = date.today() - timedelta(days=2)
    records = [event - timedelta(days=3) + timedelta(days=index) for index in range(6)]

    class FakeResponse:
        status_code = 200

        @staticmethod
        def json():
            return {"daily": {
                "time": [day.isoformat() for day in records],
                "precipitation_sum": [0, 1, 2, 3, 4, 5],
                "wind_speed_10m_max": [10, 11, 12, 13, 14, 15],
                "temperature_2m_max": [20, 21, 22, 23, 24, 25],
            }}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, params):
            assert url.endswith("/v1/archive")
            assert params["start_date"] == (event - timedelta(days=3)).isoformat()
            assert params["end_date"] == min(event + timedelta(days=3), date.today()).isoformat()
            assert params["daily"] == "precipitation_sum,wind_speed_10m_max,temperature_2m_max"
            return FakeResponse()

    monkeypatch.setattr(weather_module.httpx, "Client", FakeClient)
    result = weather_module.OpenMeteoWeatherProvider().check_local_weather("Karnal", "Haryana", event.isoformat())
    assert len(result["series"]) == 6
    assert sum(item["is_incident_date"] for item in result["series"]) == 1
    assert result["series"][3]["precipitation_mm"] == 3


def test_photo_analysis_saves_unverified_evidence_and_agent_run(client, test_settings, monkeypatch) -> None:
    registration = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Photo Farmer", "email": "photo@example.com", "password": "StrongPassword123", "preferred_language": "en"},
    )
    headers = {"Authorization": f"Bearer {registration.json()['access_token']}"}
    claim = client.post(
        "/api/v1/claims", headers=headers,
        json={"crop_name": "Wheat", "damage_cause": "Hail"},
    ).json()
    image_file = BytesIO()
    Image.new("RGB", (16, 16), (32, 128, 64)).save(image_file, format="JPEG")
    upload = client.post(
        "/api/v1/documents/upload", headers=headers,
        data={"claim_id": claim["id"], "document_type_override": "DAMAGE_PHOTO"},
        files={"file": ("field.jpg", BytesIO(image_file.getvalue()), "image/jpeg")},
    )
    assert upload.status_code == 201, upload.text

    class FakeGemini:
        def __init__(self, settings):
            pass

        def is_configured(self):
            return True

        def analyze_image(self, image_bytes, mime_type, prompt):
            assert image_bytes and mime_type == "image/jpeg"
            assert "exactly four concise bullets" in prompt
            return AIResponse("- Visible content: field crop\n- Quality: clear\n- Tip: include a wider view\n- AI vision is not definitive proof.", "gemini", "test-model")

    monkeypatch.setattr(documents_api, "GeminiProvider", FakeGemini)
    response = client.post(f"/api/v1/documents/{upload.json()['document']['id']}/analyze-photo", headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["model"] == "test-model"
    assert "not definitive proof" in response.json()["disclaimer"]
    with db_session(test_settings.db_path) as conn:
        evidence = conn.execute(
            "SELECT fact_key, verification_status FROM evidence_items WHERE document_id = ? AND fact_key = 'ai_photo_observation'",
            (upload.json()["document"]["id"],),
        ).fetchone()
        run = conn.execute(
            "SELECT selected_tool, execution_status FROM agent_runs WHERE claim_id = ? AND selected_tool = 'analyze_photo'",
            (claim["id"],),
        ).fetchone()
    assert evidence["fact_key"] == "ai_photo_observation"
    assert evidence["verification_status"] == "UNVERIFIED"
    assert run["execution_status"] == "SUCCEEDED"
