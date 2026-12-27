"""Local SQLite persistence layer matching ClaimSaathi's 13-table relational schema.

This allows the entire multi-agent application to work end-to-end locally with zero
cloud setup, while keeping the Supabase/PostgreSQL schema draft ready for migration.
"""

import json
import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

CREATE TABLE IF NOT EXISTS auth_users (
  id TEXT PRIMARY KEY,
  email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  is_demo INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profiles (
  id TEXT PRIMARY KEY REFERENCES auth_users(id) ON DELETE CASCADE,
  full_name TEXT NOT NULL,
  preferred_language TEXT NOT NULL DEFAULT 'en' CHECK (preferred_language IN ('en', 'hi')),
  phone_number TEXT,
  state TEXT,
  district TEXT,
  village TEXT,
  onboarding_completed INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS farms (
  id TEXT PRIMARY KEY,
  farmer_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  farm_name TEXT NOT NULL,
  survey_or_khasra_number TEXT,
  state TEXT NOT NULL,
  district TEXT NOT NULL,
  tehsil_or_block TEXT,
  village TEXT,
  area_hectares REAL NOT NULL CHECK (area_hectares > 0),
  irrigation_type TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS policies (
  id TEXT PRIMARY KEY,
  farmer_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  policy_number TEXT,
  scheme_name TEXT NOT NULL,
  insurer_name TEXT,
  season TEXT,
  crop_name TEXT,
  state TEXT,
  district TEXT,
  coverage_start_date TEXT,
  coverage_end_date TEXT,
  sum_insured_inr REAL CHECK (sum_insured_inr IS NULL OR sum_insured_inr >= 0),
  extracted_conditions TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS claims (
  id TEXT PRIMARY KEY,
  farmer_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  farm_id TEXT REFERENCES farms(id) ON DELETE SET NULL,
  policy_id TEXT REFERENCES policies(id) ON DELETE SET NULL,
  claim_reference TEXT UNIQUE,
  crop_name TEXT NOT NULL,
  damage_cause TEXT NOT NULL,
  damage_date TEXT,
  reported_date TEXT NOT NULL,
  description TEXT,
  affected_area_hectares REAL CHECK (affected_area_hectares IS NULL OR affected_area_hectares > 0),
  status TEXT NOT NULL DEFAULT 'CREATED' CHECK (
    status IN (
      'CREATED','COLLECTING_EVIDENCE','VERIFYING','ACTION_REQUIRED',
      'READY_FOR_REVIEW','APPROVED_BY_FARMER','SUBMITTED','UNDER_REVIEW',
      'ACCEPTED','REJECTED'
    )
  ),
  eligibility_status TEXT CHECK (
    eligibility_status IS NULL OR eligibility_status IN (
      'ELIGIBLE_BASED_ON_AVAILABLE_INFORMATION','POTENTIALLY_ELIGIBLE',
      'INSUFFICIENT_INFORMATION','CONDITION_NOT_SATISFIED'
    )
  ),
  readiness_score REAL CHECK (readiness_score IS NULL OR (readiness_score >= 0 AND readiness_score <= 100)),
  claim_draft TEXT,
  is_demo_data INTEGER NOT NULL DEFAULT 0,
  farmer_approved_at TEXT,
  submitted_confirmation_ref TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS documents (
  id TEXT PRIMARY KEY,
  farmer_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  claim_id TEXT REFERENCES claims(id) ON DELETE CASCADE,
  policy_id TEXT REFERENCES policies(id) ON DELETE SET NULL,
  storage_bucket TEXT NOT NULL DEFAULT 'local-private',
  storage_path TEXT NOT NULL UNIQUE,
  original_filename TEXT NOT NULL,
  mime_type TEXT NOT NULL CHECK (mime_type IN ('application/pdf','image/jpeg','image/png')),
  file_size_bytes INTEGER NOT NULL CHECK (file_size_bytes > 0),
  sha256_checksum TEXT,
  document_type TEXT NOT NULL DEFAULT 'UNCLASSIFIED',
  extraction_status TEXT NOT NULL DEFAULT 'PENDING' CHECK (extraction_status IN ('PENDING','COMPLETED','FAILED')),
  extraction_method TEXT,
  extraction_confidence REAL,
  extracted_text TEXT,
  pages_json TEXT NOT NULL DEFAULT '[]',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evidence_items (
  id TEXT PRIMARY KEY,
  claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
  document_id TEXT REFERENCES documents(id) ON DELETE SET NULL,
  fact_key TEXT NOT NULL,
  fact_value TEXT NOT NULL,
  source_page INTEGER,
  extraction_method TEXT,
  confidence REAL,
  verification_status TEXT NOT NULL DEFAULT 'UNVERIFIED' CHECK (
    verification_status IN ('VERIFIED','CORROBORATED','UNVERIFIED','CONTRADICTED','MISSING')
  ),
  notes TEXT,
  extracted_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS verification_results (
  id TEXT PRIMARY KEY,
  claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
  check_type TEXT NOT NULL CHECK (
    check_type IN ('EVIDENCE_GAP','CONTRADICTION','WEATHER_CORROBORATION','ELIGIBILITY','DEADLINE')
  ),
  status TEXT NOT NULL,
  summary TEXT NOT NULL,
  details TEXT NOT NULL DEFAULT '{}',
  source_references TEXT NOT NULL DEFAULT '[]',
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS workflow_states (
  id TEXT PRIMARY KEY,
  claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
  objective TEXT NOT NULL,
  current_phase TEXT NOT NULL DEFAULT 'OBSERVE',
  status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (
    status IN ('ACTIVE','WAITING_FOR_USER','WAITING_FOR_APPROVAL','COMPLETED','FAILED','CANCELLED')
  ),
  step_count INTEGER NOT NULL DEFAULT 0,
  max_steps INTEGER NOT NULL DEFAULT 12,
  shared_context TEXT NOT NULL DEFAULT '{}',
  plan TEXT NOT NULL DEFAULT '[]',
  last_error TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_tasks (
  id TEXT PRIMARY KEY,
  workflow_state_id TEXT NOT NULL REFERENCES workflow_states(id) ON DELETE CASCADE,
  claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
  agent_name TEXT NOT NULL,
  title TEXT NOT NULL,
  description TEXT,
  depends_on_task_id TEXT REFERENCES agent_tasks(id) ON DELETE SET NULL,
  status TEXT NOT NULL DEFAULT 'PENDING' CHECK (
    status IN ('PENDING','RUNNING','COMPLETED','FAILED','SKIPPED','WAITING_FOR_USER')
  ),
  retry_count INTEGER NOT NULL DEFAULT 0,
  max_retries INTEGER NOT NULL DEFAULT 2,
  output_payload TEXT NOT NULL DEFAULT '{}',
  error_message TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_runs (
  id TEXT PRIMARY KEY,
  claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
  workflow_state_id TEXT REFERENCES workflow_states(id) ON DELETE SET NULL,
  agent_task_id TEXT REFERENCES agent_tasks(id) ON DELETE SET NULL,
  agent_name TEXT NOT NULL,
  input_summary TEXT NOT NULL,
  selected_tool TEXT,
  tool_arguments TEXT NOT NULL DEFAULT '{}',
  tool_result TEXT,
  execution_status TEXT NOT NULL CHECK (
    execution_status IN ('STARTED','SUCCEEDED','FAILED','BLOCKED','RETRYING')
  ),
  error_information TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS claim_tasks (
  id TEXT PRIMARY KEY,
  claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
  title TEXT NOT NULL,
  description TEXT,
  priority TEXT NOT NULL DEFAULT 'MEDIUM' CHECK (priority IN ('LOW','MEDIUM','HIGH','CRITICAL')),
  status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN','IN_PROGRESS','DONE','DISMISSED')),
  due_date TEXT,
  created_by_agent TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reminders (
  id TEXT PRIMARY KEY,
  claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
  title TEXT NOT NULL,
  message TEXT,
  remind_at TEXT NOT NULL,
  source_clause TEXT,
  is_acknowledged INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS rejection_analyses (
  id TEXT PRIMARY KEY,
  claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
  rejection_document_id TEXT REFERENCES documents(id) ON DELETE SET NULL,
  extracted_reasons TEXT NOT NULL DEFAULT '[]',
  referenced_clauses TEXT NOT NULL DEFAULT '[]',
  factual_inconsistencies TEXT NOT NULL DEFAULT '[]',
  missing_evidence TEXT NOT NULL DEFAULT '[]',
  grievance_draft TEXT,
  appeal_draft TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_events (
  id TEXT PRIMARY KEY,
  claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
  actor_id TEXT,
  actor_type TEXT NOT NULL,
  event_type TEXT NOT NULL,
  from_status TEXT,
  to_status TEXT,
  detail TEXT,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_farms_farmer ON farms(farmer_id);
CREATE INDEX IF NOT EXISTS idx_policies_farmer ON policies(farmer_id);
CREATE INDEX IF NOT EXISTS idx_claims_farmer ON claims(farmer_id);
CREATE INDEX IF NOT EXISTS idx_documents_claim ON documents(claim_id);
CREATE INDEX IF NOT EXISTS idx_evidence_claim ON evidence_items(claim_id);
CREATE INDEX IF NOT EXISTS idx_verification_claim ON verification_results(claim_id);
CREATE INDEX IF NOT EXISTS idx_workflow_claim ON workflow_states(claim_id);
CREATE INDEX IF NOT EXISTS idx_agent_runs_claim ON agent_runs(claim_id);
CREATE INDEX IF NOT EXISTS idx_claim_tasks_claim ON claim_tasks(claim_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_cron_followup_task_claim
  ON claim_tasks(claim_id) WHERE created_by_agent = 'cron_followup';
CREATE INDEX IF NOT EXISTS idx_reminders_claim ON reminders(claim_id);
"""


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def new_id() -> str:
    return str(uuid4())


def to_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def from_json(value: str | None, default: Any = None) -> Any:
    if not value:
        return {} if default is None else default
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return {} if default is None else default


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    cols = {row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db(db_path: Path) -> None:
    """Create parent directory and initialize all tables + idempotent migrations."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    try:
        conn.executescript(SCHEMA_SQL)
        # Idempotent schema upgrades for existing local DBs
        _ensure_column(conn, "profiles", "notification_consent", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(conn, "claims", "loss_category", "TEXT")
        _ensure_column(conn, "claims", "incident_time", "TEXT")
        _ensure_column(conn, "claims", "crop_season", "TEXT")
        _ensure_column(conn, "claims", "cultivation_details", "TEXT")
        _ensure_column(conn, "claims", "official_submission_date", "TEXT")
        _ensure_column(conn, "claims", "follow_up_notes", "TEXT")
        _ensure_column(conn, "documents", "description", "TEXT")
        _ensure_column(conn, "documents", "gps_latitude", "REAL")
        _ensure_column(conn, "documents", "gps_longitude", "REAL")
        _ensure_column(conn, "documents", "gps_accuracy_m", "REAL")
        _ensure_column(conn, "documents", "gps_consent", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(conn, "documents", "is_duplicate", "INTEGER NOT NULL DEFAULT 0")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS assistant_messages (
              id TEXT PRIMARY KEY,
              farmer_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
              claim_id TEXT REFERENCES claims(id) ON DELETE SET NULL,
              role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
              content TEXT NOT NULL,
              meta TEXT,
              created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_assistant_farmer ON assistant_messages(farmer_id, created_at)"
        )
        conn.commit()
    finally:
        conn.close()


@contextmanager
def db_session(db_path: Path) -> Generator[sqlite3.Connection, None, None]:
    """Yield a SQLite connection configured with row dict access and FK enforcement."""
    conn = sqlite3.connect(str(db_path), check_same_thread=False, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 30000;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return dict(row)
