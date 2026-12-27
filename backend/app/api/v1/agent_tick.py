"""Cron endpoint for creating unsent claim follow-up drafts."""

import hmac
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Header, HTTPException, status

from app.core.auth import SettingsDep
from app.core.db import db_session, new_id

router = APIRouter(tags=["Automation"])
DEMO_INACTIVITY_SECONDS = 120


def _followup_draft(claim: dict[str, Any]) -> str:
    reference = claim.get("claim_reference") or claim["id"]
    crop = claim.get("crop_name") or "crop"
    if claim.get("preferred_language") == "hi":
        return (
            f"नमस्ते, मैं {crop} की फसल के दावे ({reference}) के संबंध में जानकारी लेना चाहता/चाहती हूँ। "
            "कृपया वर्तमान स्थिति साझा करें और बताएं कि क्या कोई अतिरिक्त जानकारी चाहिए।"
        )
    return (
        f"Hello, I’m following up on claim {reference} for {crop}. "
        "Could you please share the current status and let me know if any further information is needed?"
    )


@router.post("/agent/tick")
def agent_tick(
    settings: SettingsDep,
    x_cron_secret: str = Header(default=""),
) -> dict[str, Any]:
    configured_secret = (
        settings.cron_secret.get_secret_value().strip()
        if settings.cron_secret
        else ""
    )
    if not configured_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cron endpoint is not configured.",
        )
    if not hmac.compare_digest(
        x_cron_secret.encode("utf-8"), configured_secret.encode("utf-8")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid cron credentials.",
        )

    inactivity_seconds = (
        DEMO_INACTIVITY_SECONDS
        if settings.cron_demo_mode
        else settings.cron_followup_stale_days * 24 * 60 * 60
    )
    now = datetime.now(UTC)
    cutoff = (now - timedelta(seconds=inactivity_seconds)).isoformat()
    created_at = now.isoformat()
    drafts_created = 0
    duplicates_skipped = 0

    with db_session(settings.db_path) as conn:
        stale_claims = conn.execute(
            """
            SELECT c.*, p.preferred_language
            FROM claims c
            LEFT JOIN profiles p ON p.id = c.farmer_id
            WHERE c.updated_at <= ?
            ORDER BY c.updated_at ASC
            """,
            (cutoff,),
        ).fetchall()
        for row in stale_claims:
            claim = dict(row)
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO claim_tasks (
                  id, claim_id, title, description, priority, status, due_date,
                  created_by_agent, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'MEDIUM', 'OPEN', NULL, 'cron_followup', ?, ?)
                """,
                (
                    new_id(),
                    claim["id"],
                    f"Follow-up draft for {claim.get('claim_reference') or claim['id']}",
                    _followup_draft(claim),
                    created_at,
                    created_at,
                ),
            )
            if cursor.rowcount:
                drafts_created += 1
            else:
                duplicates_skipped += 1

    return {
        "drafted_count": drafts_created,
        "duplicates_skipped": duplicates_skipped,
        "stale_claims_checked": len(stale_claims),
        "demo_mode": settings.cron_demo_mode,
        "inactivity_threshold_seconds": inactivity_seconds,
    }
