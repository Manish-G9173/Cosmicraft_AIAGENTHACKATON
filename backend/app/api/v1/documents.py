"""Secure document upload, extraction, duplicate detection, GPS consent, and descriptions."""

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.core.auth import CurrentUser, SettingsDep
from app.core.db import db_session, from_json, new_id, now_iso, row_to_dict, to_json
from app.integrations.document_parser import (
    DocumentValidationError,
    classify_document_deterministic,
    extract_document_content,
    save_private_document,
)
from app.services.lifecycle import log_audit_event

router = APIRouter(prefix="/documents", tags=["Documents"])

DOC_SELECT = (
    "id, claim_id, policy_id, original_filename, mime_type, file_size_bytes, "
    "sha256_checksum, document_type, extraction_status, extraction_method, "
    "extraction_confidence, description, gps_latitude, gps_longitude, "
    "gps_accuracy_m, gps_consent, is_duplicate, created_at"
)


class DocumentUpdateRequest(BaseModel):
    description: str | None = Field(default=None, max_length=600)
    document_type: str | None = Field(default=None, max_length=60)


@router.get("")
def list_documents(user: CurrentUser, settings: SettingsDep, claim_id: str | None = None) -> list[dict]:
    with db_session(settings.db_path) as conn:
        if claim_id:
            rows = conn.execute(
                f"SELECT {DOC_SELECT} FROM documents WHERE farmer_id = ? AND claim_id = ? ORDER BY created_at DESC",
                (user["id"], claim_id),
            ).fetchall()
        else:
            rows = conn.execute(
                f"SELECT {DOC_SELECT} FROM documents WHERE farmer_id = ? ORDER BY created_at DESC",
                (user["id"],),
            ).fetchall()
    return [dict(r) for r in rows]


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    user: CurrentUser,
    settings: SettingsDep,
    file: UploadFile = File(...),  # noqa: B008
    claim_id: str | None = Form(default=None),
    document_type_override: str | None = Form(default=None),
    description: str | None = Form(default=None),
    gps_latitude: float | None = Form(default=None),
    gps_longitude: float | None = Form(default=None),
    gps_accuracy_m: float | None = Form(default=None),
    gps_consent: bool = Form(default=False),
) -> dict:
    content = await file.read()
    try:
        saved = save_private_document(
            content,
            file.filename or "document",
            file.content_type,
            storage_root=settings.upload_path,
            farmer_id=user["id"],
            max_size_mb=settings.max_upload_size_mb,
        )
    except DocumentValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    extracted = extract_document_content(saved["full_path"], saved["mime_type"])
    auto_type, auto_conf = classify_document_deterministic(saved["original_filename"], extracted["text"])
    doc_type = (document_type_override or "").strip().upper() or auto_type

    # Only store GPS coordinates when farmer gave explicit consent
    stored_lat = gps_latitude if gps_consent else None
    stored_lon = gps_longitude if gps_consent else None
    stored_acc = gps_accuracy_m if gps_consent else None

    doc_id = new_id()
    now = now_iso()
    warnings: list[str] = []
    is_duplicate = 0

    with db_session(settings.db_path) as conn:
        if claim_id:
            if not conn.execute("SELECT id FROM claims WHERE id = ? AND farmer_id = ?", (claim_id, user["id"])).fetchone():
                raise HTTPException(status_code=404, detail="Claim not found or unauthorized.")
            dup = conn.execute(
                "SELECT original_filename FROM documents WHERE claim_id = ? AND sha256_checksum = ?",
                (claim_id, saved["sha256_checksum"]),
            ).fetchone()
            if dup:
                is_duplicate = 1
                warnings.append(f"Duplicate file detected — matches previously uploaded '{dup['original_filename']}'.")

        if extracted["confidence"] < 0.4 and saved["mime_type"] == "application/pdf":
            warnings.append("Low readable text detected (possibly scanned or blurry PDF). Please upload a clearer copy if needed.")

        conn.execute(
            """
            INSERT INTO documents (
              id, farmer_id, claim_id, storage_path, original_filename, mime_type,
              file_size_bytes, sha256_checksum, document_type, extraction_status,
              extraction_method, extraction_confidence, extracted_text, pages_json,
              description, gps_latitude, gps_longitude, gps_accuracy_m, gps_consent, is_duplicate,
              created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                doc_id, user["id"], claim_id, saved["storage_path"], saved["original_filename"],
                saved["mime_type"], saved["file_size_bytes"], saved["sha256_checksum"],
                doc_type, extracted["status"], extracted["method"],
                max(extracted["confidence"], auto_conf) if extracted["status"] == "COMPLETED" else 0.0,
                extracted["text"], to_json(extracted["pages"]),
                (description or "").strip() or None,
                stored_lat, stored_lon, stored_acc, 1 if gps_consent else 0, is_duplicate,
                now, now,
            ),
        )
        if claim_id:
            conn.execute(
                """
                INSERT INTO evidence_items (
                  id, claim_id, document_id, fact_key, fact_value, source_page,
                  extraction_method, confidence, verification_status, notes, extracted_at
                ) VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?)
                """,
                (
                    new_id(), claim_id, doc_id, doc_type.lower(),
                    f"Uploaded {saved['original_filename']}" + (f" — {description.strip()}" if description else ""),
                    extracted["method"], extracted["confidence"],
                    "UNVERIFIED" if is_duplicate or extracted["confidence"] < 0.4 else "CORROBORATED",
                    "; ".join(warnings) if warnings else extracted["note"],
                    now,
                ),
            )
            if doc_type == "LAND_RECORD":
                conn.execute(
                    "DELETE FROM evidence_items WHERE claim_id = ? AND fact_key = 'land_record_khasra' AND verification_status = 'MISSING'",
                    (claim_id,),
                )
            log_audit_event(
                conn, claim_id, "DOCUMENT_UPLOADED", actor_id=user["id"], actor_type="FARMER",
                detail=f"Uploaded {saved['original_filename']} ({doc_type})." + (" [DUPLICATE]" if is_duplicate else ""),
            )
        row = row_to_dict(conn.execute(f"SELECT {DOC_SELECT}, extracted_text FROM documents WHERE id = ?", (doc_id,)).fetchone())
    return {"document": row, "extraction_note": extracted["note"], "warnings": warnings}


@router.patch("/{document_id}")
def update_document_metadata(
    document_id: str, payload: DocumentUpdateRequest, user: CurrentUser, settings: SettingsDep
) -> dict:
    with db_session(settings.db_path) as conn:
        doc = row_to_dict(
            conn.execute("SELECT * FROM documents WHERE id = ? AND farmer_id = ?", (document_id, user["id"])).fetchone()
        )
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found.")
        updates = {}
        if payload.description is not None:
            updates["description"] = payload.description.strip() or None
        if payload.document_type:
            updates["document_type"] = payload.document_type.strip().upper()
        if updates:
            updates["updated_at"] = now_iso()
            cols = ", ".join(f"{k} = ?" for k in updates)
            conn.execute(f"UPDATE documents SET {cols} WHERE id = ?", list(updates.values()) + [document_id])
        return dict(conn.execute(f"SELECT {DOC_SELECT} FROM documents WHERE id = ?", (document_id,)).fetchone())


@router.get("/{document_id}/download")
def download_document(document_id: str, user: CurrentUser, settings: SettingsDep) -> FileResponse:
    with db_session(settings.db_path) as conn:
        doc = row_to_dict(
            conn.execute("SELECT * FROM documents WHERE id = ? AND farmer_id = ?", (document_id, user["id"])).fetchone()
        )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    full_path = settings.upload_path / doc["storage_path"]
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="Stored file not found on disk.")
    return FileResponse(path=str(full_path), filename=doc["original_filename"], media_type=doc["mime_type"])


@router.get("/{document_id}")
def get_document(document_id: str, user: CurrentUser, settings: SettingsDep) -> dict:
    with db_session(settings.db_path) as conn:
        doc = row_to_dict(
            conn.execute("SELECT * FROM documents WHERE id = ? AND farmer_id = ?", (document_id, user["id"])).fetchone()
        )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    doc["pages"] = from_json(doc.get("pages_json"), [])
    return doc


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: str, user: CurrentUser, settings: SettingsDep) -> None:
    with db_session(settings.db_path) as conn:
        doc = row_to_dict(
            conn.execute("SELECT * FROM documents WHERE id = ? AND farmer_id = ?", (document_id, user["id"])).fetchone()
        )
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found.")
        conn.execute("DELETE FROM documents WHERE id = ? AND farmer_id = ?", (document_id, user["id"]))
    full_path = settings.upload_path / doc["storage_path"]
    if full_path.exists():
        full_path.unlink(missing_ok=True)
