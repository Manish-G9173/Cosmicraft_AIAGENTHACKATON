"""Tests for the authenticated scheduled follow-up draft endpoint."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.core.db import db_session


def _auth(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Ravi Sharma",
            "email": "cron-demo@example.com",
            "password": "StrongPassword123",
            "preferred_language": "en",
        },
    )
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _create_claim(client: TestClient, headers: dict[str, str], crop: str) -> str:
    response = client.post(
        "/api/v1/claims",
        headers=headers,
        json={
            "crop_name": crop,
            "damage_cause": "Hailstorm",
            "damage_date": "2026-12-01",
            "affected_area_hectares": 1.5,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_agent_tick_rejects_missing_secret_and_unconfigured_endpoint(
    client: TestClient,
    test_settings: Settings,
) -> None:
    missing_config = client.post("/api/v1/agent/tick")
    assert missing_config.status_code == 503

    test_settings.cron_secret = SecretStr("cron-demo-test-token")
    missing_header = client.post("/api/v1/agent/tick")
    wrong_header = client.post(
        "/api/v1/agent/tick",
        headers={"X-Cron-Secret": "wrong-token"},
    )
    assert missing_header.status_code == 401
    assert wrong_header.status_code == 401


def test_demo_tick_drafts_once_after_two_minutes_and_claim_page_returns_it(
    client: TestClient,
    test_settings: Settings,
) -> None:
    test_settings.cron_secret = SecretStr("cron-demo-test-token")
    test_settings.cron_demo_mode = True
    headers = _auth(client)
    stale_claim_id = _create_claim(client, headers, "Wheat")
    fresh_claim_id = _create_claim(client, headers, "Rice")
    stale_time = (datetime.now(UTC) - timedelta(seconds=121)).isoformat()
    with db_session(test_settings.db_path) as conn:
        conn.execute(
            "UPDATE claims SET updated_at = ? WHERE id = ?",
            (stale_time, stale_claim_id),
        )

    cron_headers = {"X-Cron-Secret": "cron-demo-test-token"}
    first_tick = client.post("/api/v1/agent/tick", headers=cron_headers)
    assert first_tick.status_code == 200, first_tick.text
    assert first_tick.json() == {
        "drafted_count": 1,
        "duplicates_skipped": 0,
        "stale_claims_checked": 1,
        "demo_mode": True,
        "inactivity_threshold_seconds": 120,
    }

    stale_detail = client.get(
        f"/api/v1/claims/{stale_claim_id}", headers=headers
    ).json()
    drafts = [
        task
        for task in stale_detail["tasks"]
        if task["created_by_agent"] == "cron_followup"
    ]
    assert len(drafts) == 1
    assert stale_detail["automation_demo_mode"] is True
    assert "following up on claim" in drafts[0]["description"]

    fresh_detail = client.get(
        f"/api/v1/claims/{fresh_claim_id}", headers=headers
    ).json()
    assert not any(
        task["created_by_agent"] == "cron_followup"
        for task in fresh_detail["tasks"]
    )

    second_tick = client.post("/api/v1/agent/tick", headers=cron_headers)
    assert second_tick.status_code == 200, second_tick.text
    assert second_tick.json()["drafted_count"] == 0
    assert second_tick.json()["duplicates_skipped"] == 1
    stale_detail_again = client.get(
        f"/api/v1/claims/{stale_claim_id}", headers=headers
    ).json()
    assert len([
        task
        for task in stale_detail_again["tasks"]
        if task["created_by_agent"] == "cron_followup"
    ]) == 1
