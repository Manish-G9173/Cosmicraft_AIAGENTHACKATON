"""Integration tests for authentication, claims, tools, and planning."""

import json
import logging

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.ai.agents import engine as orchestrator_engine
from app.ai.agents import planner
from app.ai.agents import summary as summary_writer
from app.ai.providers.base import AIProviderError
from app.ai.providers.factory import AIProviderFactory
from app.ai.tools.registry import ToolContext, ToolExecutionError, execute_tool
from app.core.config import Settings
from app.core.db import db_session
from app.intelligence.engine import (
    calculate_policy_deadline,
    detect_contradictions,
    detect_evidence_gaps,
)


def _register_and_auth(client: TestClient, email: str = "ravi@example.com") -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ravi Sharma",
            "email": email,
            "password": "StrongPassword123",
            "preferred_language": "hi",
        },
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_unauthenticated_access_blocked(client: TestClient) -> None:
    assert client.get("/api/v1/claims").status_code == 401
    assert client.get("/api/v1/dashboard/summary").status_code == 401


def test_full_farmer_claim_and_agent_workflow(client: TestClient) -> None:
    headers = _register_and_auth(client)
    farm = client.post(
        "/api/v1/farms",
        headers=headers,
        json={
            "farm_name": "East Plot",
            "survey_or_khasra_number": "KH-101",
            "state": "Haryana",
            "district": "Karnal",
            "area_hectares": 3.0,
        },
    )
    assert farm.status_code == 201
    farm_id = farm.json()["id"]
    policy = client.post(
        "/api/v1/policies",
        headers=headers,
        json={
            "policy_number": "POL-2026-01",
            "scheme_name": "PMFBY Test Policy",
            "crop_name": "Wheat",
            "state": "Haryana",
            "district": "Karnal",
            "coverage_start_date": "2026-01-01",
            "coverage_end_date": "2026-12-31",
            "intimation_window_hours": 72,
        },
    )
    assert policy.status_code == 201
    policy_id = policy.json()["id"]
    claim = client.post(
        "/api/v1/claims",
        headers=headers,
        json={
            "farm_id": farm_id,
            "policy_id": policy_id,
            "crop_name": "Wheat",
            "damage_cause": "Heavy Rainfall",
            "damage_date": "2026-12-24",
            "affected_area_hectares": 2.0,
            "description": "Heavy rainfall waterlogged my wheat field.",
        },
    )
    assert claim.status_code == 201
    claim_id = claim.json()["id"]
    bad_upload = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        data={"claim_id": claim_id},
        files={"file": ("evil.pdf", b"NOT_A_REAL_PDF", "application/pdf")},
    )
    assert bad_upload.status_code == 400
    run = client.post(
        "/api/v1/agents/run",
        headers=headers,
        json={
            "claim_id": claim_id,
            "objective": "भारी बारिश से मेरी गेहूं की फसल खराब हो गई है, दावा तैयार करें",
        },
    )
    assert run.status_code == 200, run.text
    run_data = run.json()
    assert run_data["intent"] == "PREPARE_CLAIM"
    assert run_data["language"] == "hi"
    assert run_data["steps_executed"] >= 5
    assert run_data["missing_count"] > 0
    assert run_data["status"] == "WAITING_FOR_USER"
    runs = client.get(f"/api/v1/claims/{claim_id}/agent-runs", headers=headers)
    assert runs.status_code == 200
    assert len(runs.json()) >= 5
    detail = client.get(f"/api/v1/claims/{claim_id}", headers=headers).json()
    assert detail["claim"]["claim_draft"] is not None
    assert len(detail["tasks"]) > 0
    bad_submit = client.post(
        f"/api/v1/claims/{claim_id}/transition",
        headers=headers,
        json={"target_status": "SUBMITTED"},
    )
    assert bad_submit.status_code == 400
    approved = client.post(f"/api/v1/claims/{claim_id}/approve", headers=headers)
    assert approved.status_code == 200
    assert approved.json()["status"] == "APPROVED_BY_FARMER"


def test_cross_farmer_isolation(client: TestClient) -> None:
    h1 = _register_and_auth(client, "farmer1@example.com")
    h2 = _register_and_auth(client, "farmer2@example.com")
    claim_id = client.post(
        "/api/v1/claims",
        headers=h1,
        json={"crop_name": "Wheat", "damage_cause": "Hailstorm"},
    ).json()["id"]
    assert client.get(f"/api/v1/claims/{claim_id}", headers=h2).status_code == 404


def test_tool_registry_blocks_unauthorized_agent_and_ai_submission(test_settings: Settings) -> None:
    client = TestClient(__import__("app.main", fromlist=["create_app"]).create_app(test_settings))
    with client:
        h = _register_and_auth(client, "tooltest@example.com")
        me = client.get("/api/v1/auth/me", headers=h).json()
        cid = client.post(
            "/api/v1/claims",
            headers=h,
            json={"crop_name": "Rice", "damage_cause": "Flood"},
        ).json()["id"]

        with db_session(test_settings.db_path) as conn:
            ctx = ToolContext(
                conn=conn,
                farmer_id=me["id"],
                claim_id=cid,
                workflow_state_id=None,
                agent_task_id=None,
                agent_name="monitoring",
                settings=test_settings,
                ai_factory=AIProviderFactory(test_settings),
            )
            try:
                execute_tool(ctx, "generate_claim_draft", {}, input_summary="Unauthorized attempt")
                raise AssertionError("Expected ToolExecutionError")
            except ToolExecutionError:
                pass
            orch_ctx = ToolContext(
                conn=conn,
                farmer_id=me["id"],
                claim_id=cid,
                workflow_state_id=None,
                agent_task_id=None,
                agent_name="orchestrator",
                settings=test_settings,
                ai_factory=AIProviderFactory(test_settings),
            )
            res = execute_tool(
                orch_ctx,
                "update_claim_status",
                {"target_status": "SUBMITTED", "reason": "Try illegal auto submit"},
                input_summary="Illegal submit check",
            )
            assert res["transitioned"] is False
            assert "cannot transition" in res["blocked_reason"].lower()


def test_deterministic_intelligence_engines() -> None:
    claim = {
        "crop_name": "Wheat",
        "damage_date": "2026-12-20",
        "reported_date": "2026-12-25",
        "affected_area_hectares": 4.0,
    }
    farm = {"farm_name": "Test Plot", "area_hectares": 2.5, "district": "Karnal"}
    policy = {
        "id": "p1",
        "policy_number": "P-1",
        "crop_name": "Rice",
        "district": "Hisar",
        "coverage_start_date": "2026-01-01",
        "coverage_end_date": "2026-12-31",
        "extracted_conditions": {"intimation_window_hours": 72, "deadline_clause_ref": "Clause 8"},
    }
    gaps = detect_evidence_gaps([], [], claim, policy)
    assert gaps["missing_count"] == 5

    contras = detect_contradictions(claim, farm, policy, [])
    fields = {c["field"] for c in contras["contradictions"]}
    assert {"crop_name", "area_hectares", "district"}.issubset(fields)

    deadline = calculate_policy_deadline(claim, policy)
    assert deadline["status"] == "PAST_POLICY_WINDOW"
    assert deadline["is_overdue"] is True


def test_rejected_claim_summary_uses_live_readiness_and_logs_ai_fallback(
    client: TestClient,
    test_settings: Settings,
    monkeypatch,
    caplog,
) -> None:
    headers = _register_and_auth(client, "rejected-summary@example.com")
    policy = client.post(
        "/api/v1/policies",
        headers=headers,
        json={
            "policy_number": "POL-REJECTED-1",
            "scheme_name": "PMFBY Test Policy",
            "crop_name": "Wheat",
            "state": "Haryana",
            "district": "Karnal",
            "coverage_start_date": "2026-01-01",
            "coverage_end_date": "2026-12-31",
        },
    )
    assert policy.status_code == 201, policy.text
    claim = client.post(
        "/api/v1/claims",
        headers=headers,
        json={
            "policy_id": policy.json()["id"],
            "crop_name": "Wheat",
            "damage_cause": "Hailstorm",
            "damage_date": "2026-12-01",
            "affected_area_hectares": 2.0,
        },
    )
    assert claim.status_code == 201, claim.text
    claim_id = claim.json()["id"]
    with db_session(test_settings.db_path) as conn:
        conn.execute("UPDATE claims SET status = 'REJECTED' WHERE id = ?", (claim_id,))
        conn.commit()

    detail = client.get(f"/api/v1/claims/{claim_id}", headers=headers).json()
    expected_readiness = detail["intelligence"]["readiness"]["readiness_score"]
    expected_missing = [item["label"] for item in detail["intelligence"]["gaps"]["missing_items"]]
    assert len(expected_missing) == 5

    test_key = "test-gemini-secret"
    test_settings.gemini_api_key = SecretStr(test_key)
    test_settings.gemini_model = "test-model"

    def fail_gemini(*args, **kwargs):
        raise AIProviderError(f"upstream rejected key {test_key}: temporary outage")

    monkeypatch.setattr(orchestrator_engine, "build_gemini_plan", fail_gemini)
    monkeypatch.setattr(orchestrator_engine, "write_gemini_summary", fail_gemini)
    with caplog.at_level(logging.WARNING, logger="app.ai.agents.engine"):
        response = client.post(
            "/api/v1/agents/run",
            headers=headers,
            json={"claim_id": claim_id, "objective": "Help me appeal this rejected claim"},
        )

    assert response.status_code == 200, response.text
    workflow = response.json()
    assert workflow["plan_source"] == "backup"
    assert all(step["reason"] for step in workflow["plan"])
    summary = workflow["summary"]
    assert summary.startswith("AI summary unavailable.")
    assert f"Readiness score: {expected_readiness}%" in summary
    assert "Missing items: None" not in summary
    for label in expected_missing:
        assert label in summary
    assert "upstream rejected key [REDACTED]: temporary outage" in caplog.text
    assert test_key not in caplog.text


def test_gemini_summary_is_limited_to_successful_tool_results() -> None:
    plan = [
        {"agent": "monitoring", "tool": "calculate_deadline"},
        {"agent": "evidence", "tool": "detect_missing_evidence"},
    ]
    results = {
        "monitoring.calculate_deadline": {
            "status": "PAST_POLICY_WINDOW",
            "deadline_date": "2026-12-04",
            "summary": "The policy deadline was 2026-12-04.",
            "private_note": "Do not send this to Gemini.",
        },
        "evidence.detect_missing_evidence": {
            "missing_count": 1,
            "missing_items": [{"label": "Field Damage Photographs", "status": "MISSING"}],
        },
        "eligibility.verify_claim_requirements.error": "Tool failed.",
    }
    verified = summary_writer.verified_tool_results(plan, results)

    assert set(verified) == {"calculate_deadline", "detect_missing_evidence"}
    assert "private_note" not in verified["calculate_deadline"]
    assert verified["detect_missing_evidence"]["missing_items"] == [
        {"label": "Field Damage Photographs", "status": "MISSING"}
    ]
    response = json.dumps({
        "lines": [
            {"tool": "calculate_deadline", "text": "The policy deadline was December 4."},
            {"tool": "detect_missing_evidence", "text": "Field damage photos are missing."},
        ]
    })
    assert summary_writer._validated_summary(response, verified) == (
        "The policy deadline was December 4.\nField damage photos are missing."
    )
    with pytest.raises(ValueError, match="without a successful result"):
        summary_writer._validated_summary(
            json.dumps({"lines": [{"tool": "verify_claim_requirements", "text": "Not verified."}]}),
            verified,
        )
    with pytest.raises(ValueError, match="approval promise"):
        summary_writer._validated_summary(
            json.dumps({"lines": [{"tool": "calculate_deadline", "text": "Your claim is guaranteed."}]}),
            verified,
        )


def test_final_gemini_summary_runs_after_required_tools_and_keeps_request_language(
    client: TestClient,
    monkeypatch,
) -> None:
    headers = _register_and_auth(client, "summary-after-tools@example.com")
    claim = client.post(
        "/api/v1/claims",
        headers=headers,
        json={
            "crop_name": "Wheat",
            "damage_cause": "Hailstorm",
            "damage_date": "2026-12-01",
            "affected_area_hectares": 1.5,
        },
    )
    assert claim.status_code == 201, claim.text
    claim_id = claim.json()["id"]

    monkeypatch.setattr(
        orchestrator_engine,
        "build_gemini_plan",
        lambda *args: (
            "MONITORING",
            [
                {
                    "agent": "monitoring",
                    "title": "Calculate deadline",
                    "tool": "calculate_deadline",
                    "reason": "The farmer requested a deadline check.",
                },
                {
                    "agent": "evidence",
                    "title": "Check missing evidence",
                    "tool": "detect_missing_evidence",
                    "reason": "Always check missing evidence.",
                },
            ],
        ),
    )
    observed = {}

    def summarize(settings, farmer_request, plan, results):
        observed["request"] = farmer_request
        observed["results"] = set(results)
        return "दावा समय-सीमा जाँची गई।\nज़रूरी दस्तावेज़ों की जाँच पूरी हुई।"

    monkeypatch.setattr(orchestrator_engine, "write_gemini_summary", summarize)
    response = client.post(
        "/api/v1/agents/run",
        headers=headers,
        json={"claim_id": claim_id, "objective": "मेरे दावे की समय-सीमा बताएं"},
    )

    assert response.status_code == 200, response.text
    workflow = response.json()
    assert workflow["summary"] == "दावा समय-सीमा जाँची गई।\nज़रूरी दस्तावेज़ों की जाँच पूरी हुई।"
    assert observed["request"] == "मेरे दावे की समय-सीमा बताएं"
    assert "monitoring.calculate_deadline" in observed["results"]
    assert "evidence.detect_missing_evidence" in observed["results"]


def test_gemini_plan_follows_rejected_claim_request_and_adds_required_checks(
    client: TestClient,
    test_settings: Settings,
    monkeypatch,
) -> None:
    auth = _register_and_auth(client, "rejected-deadline@example.com")
    policy = client.post(
        "/api/v1/policies",
        headers=auth,
        json={
            "policy_number": "POL-REJECTED-DEADLINE",
            "scheme_name": "PMFBY Test Policy",
            "crop_name": "Wheat",
            "state": "Haryana",
            "district": "Karnal",
            "coverage_start_date": "2026-01-01",
            "coverage_end_date": "2026-12-31",
        },
    )
    assert policy.status_code == 201, policy.text
    claim = client.post(
        "/api/v1/claims",
        headers=auth,
        json={
            "policy_id": policy.json()["id"],
            "crop_name": "Wheat",
            "damage_cause": "Hailstorm",
            "damage_date": "2026-12-01",
            "affected_area_hectares": 2.0,
        },
    )
    assert claim.status_code == 201, claim.text
    claim_id = claim.json()["id"]
    with db_session(test_settings.db_path) as conn:
        conn.execute("UPDATE claims SET status = 'REJECTED' WHERE id = ?", (claim_id,))
        conn.commit()

    observed = {}

    def request_plan(settings, farmer_request, claim_state, max_steps):
        observed["request"] = farmer_request
        observed["status"] = claim_state["status"]
        return json.dumps({
            "intent": "MONITORING",
            "steps": [
                {
                    "tool": "calculate_deadline",
                    "reason": "The farmer asked when the loss must be reported.",
                }
            ],
        })

    monkeypatch.setattr(planner, "_request_plan", request_plan)
    response = client.post(
        "/api/v1/agents/run",
        headers=auth,
        json={"claim_id": claim_id, "objective": "When is the reporting deadline?"},
    )

    assert response.status_code == 200, response.text
    workflow = response.json()
    assert observed == {
        "request": "When is the reporting deadline?",
        "status": "REJECTED",
    }
    assert workflow["plan_source"] == "gemini"
    assert workflow["intent"] == "MONITORING"
    tools = [step["tool"] for step in workflow["plan"]]
    assert tools == ["calculate_deadline", "detect_missing_evidence"]
    assert workflow["plan"][0]["reason"] == "The farmer asked when the loss must be reported."
    assert all(step["reason"] for step in workflow["plan"])
    assert "compare_claim_facts" not in tools


def test_gemini_plan_validation_rejects_tools_outside_allow_list() -> None:
    raw_plan = json.dumps({
        "intent": "MONITORING",
        "steps": [{"tool": "update_claim_status", "reason": "Change the claim status."}],
    })
    with pytest.raises(ValueError, match="outside the allow-list"):
        planner._validated_plan(raw_plan, max_steps=12)
