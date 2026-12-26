"""Backend-enforced claim lifecycle state machine and immutable audit logging.

AI agents may recommend transitions, but only this backend service validates
and persists them. SUBMITTED requires a non-empty verified confirmation reference.
"""

import sqlite3
from typing import Literal

from app.core.db import new_id, now_iso

ClaimStatus = Literal[
    "CREATED",
    "COLLECTING_EVIDENCE",
    "VERIFYING",
    "ACTION_REQUIRED",
    "READY_FOR_REVIEW",
    "APPROVED_BY_FARMER",
    "SUBMITTED",
    "UNDER_REVIEW",
    "ACCEPTED",
    "REJECTED",
]

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "CREATED": {"COLLECTING_EVIDENCE", "VERIFYING", "ACTION_REQUIRED"},
    "COLLECTING_EVIDENCE": {"VERIFYING", "ACTION_REQUIRED", "READY_FOR_REVIEW"},
    "VERIFYING": {"COLLECTING_EVIDENCE", "ACTION_REQUIRED", "READY_FOR_REVIEW"},
    "ACTION_REQUIRED": {"COLLECTING_EVIDENCE", "VERIFYING", "READY_FOR_REVIEW"},
    "READY_FOR_REVIEW": {"ACTION_REQUIRED", "COLLECTING_EVIDENCE", "APPROVED_BY_FARMER"},
    "APPROVED_BY_FARMER": {"READY_FOR_REVIEW", "SUBMITTED"},
    "SUBMITTED": {"UNDER_REVIEW"},
    "UNDER_REVIEW": {"ACCEPTED", "REJECTED"},
    "ACCEPTED": set(),
    "REJECTED": {"ACTION_REQUIRED"},  # appeal / grievance rework
}

AI_PROHIBITED_TARGET_STATUSES = {"APPROVED_BY_FARMER", "SUBMITTED", "UNDER_REVIEW", "ACCEPTED", "REJECTED"}


class InvalidTransitionError(ValueError):
    """Raised when a requested lifecycle transition violates backend rules."""


def log_audit_event(
    conn: sqlite3.Connection,
    claim_id: str,
    event_type: str,
    *,
    actor_id: str | None = None,
    actor_type: str = "SYSTEM",
    from_status: str | None = None,
    to_status: str | None = None,
    detail: str = "",
) -> None:
    conn.execute(
        """
        INSERT INTO audit_events (id, claim_id, actor_id, actor_type, event_type, from_status, to_status, detail, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (new_id(), claim_id, actor_id, actor_type, event_type, from_status, to_status, detail, now_iso()),
    )


def transition_claim_status(
    conn: sqlite3.Connection,
    claim_id: str,
    farmer_id: str,
    target_status: str,
    *,
    actor_type: Literal["FARMER", "AGENT", "SYSTEM"] = "FARMER",
    confirmation_ref: str | None = None,
    reason: str = "",
) -> dict:
    row = conn.execute(
        "SELECT * FROM claims WHERE id = ? AND farmer_id = ?",
        (claim_id, farmer_id),
    ).fetchone()
    if row is None:
        raise LookupError("Claim not found or access denied.")

    current_status = row["status"]
    if target_status == current_status:
        return dict(row)

    if actor_type == "AGENT" and target_status in AI_PROHIBITED_TARGET_STATUSES:
        raise InvalidTransitionError(
            f"AI agents cannot transition a claim to '{target_status}'. Human approval or verified authority action is required."
        )

    allowed = ALLOWED_TRANSITIONS.get(current_status, set())
    if target_status not in allowed:
        raise InvalidTransitionError(
            f"Transition from '{current_status}' to '{target_status}' is not allowed."
        )

    if target_status == "SUBMITTED":
        if not confirmation_ref or not confirmation_ref.strip():
            raise InvalidTransitionError(
                "Transition to SUBMITTED requires a verified external submission confirmation reference."
            )
    if target_status == "APPROVED_BY_FARMER" and actor_type != "FARMER":
        raise InvalidTransitionError("Only the authenticated farmer can approve a claim draft.")

    now = now_iso()
    updates = ["status = ?", "updated_at = ?"]
    params: list = [target_status, now]

    if target_status == "APPROVED_BY_FARMER":
        updates.append("farmer_approved_at = ?")
        params.append(now)
    if target_status == "SUBMITTED" and confirmation_ref:
        updates.append("submitted_confirmation_ref = ?")
        params.append(confirmation_ref.strip())

    params.extend([claim_id, farmer_id])
    conn.execute(f"UPDATE claims SET {', '.join(updates)} WHERE id = ? AND farmer_id = ?", params)

    log_audit_event(
        conn,
        claim_id,
        "STATUS_CHANGED",
        actor_id=farmer_id,
        actor_type=actor_type,
        from_status=current_status,
        to_status=target_status,
        detail=reason or f"Claim status changed from {current_status} to {target_status}.",
    )

    updated = conn.execute("SELECT * FROM claims WHERE id = ?", (claim_id,)).fetchone()
    return dict(updated)
