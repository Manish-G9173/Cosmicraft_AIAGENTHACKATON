"""Local authentication using salted PBKDF2 passwords and signed HMAC-SHA256 tokens.

For production Supabase deployments, switch token verification to Supabase Auth JWTs.
"""

import base64
import hashlib
import hmac
import json
import secrets
import time
from pathlib import Path
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings
from app.core.db import db_session, row_to_dict

bearer_scheme = HTTPBearer(auto_error=False)
_EPHEMERAL_SECRET_FILE = Path("./.claimsaathi_session_secret")


def _get_signing_secret(settings: Settings) -> bytes:
    if settings.session_secret and settings.session_secret.get_secret_value().strip():
        return settings.session_secret.get_secret_value().encode("utf-8")
    # Persist a local random secret so tokens survive uvicorn --reload locally (never committed).
    if _EPHEMERAL_SECRET_FILE.exists():
        stored = _EPHEMERAL_SECRET_FILE.read_text(encoding="utf-8").strip()
        if len(stored) >= 32:
            return stored.encode("utf-8")
    generated = secrets.token_hex(32)
    try:
        _EPHEMERAL_SECRET_FILE.write_text(generated, encoding="utf-8")
    except OSError:
        pass
    return generated.encode("utf-8")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return f"pbkdf2_sha256${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, salt_b64, digest_b64 = stored_hash.split("$", 2)
        if algo != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
    except Exception:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return hmac.compare_digest(actual, expected)


def create_access_token(user_id: str, email: str, settings: Settings) -> str:
    now = int(time.time())
    payload = {
        "sub": user_id,
        "email": email,
        "iat": now,
        "exp": now + settings.session_ttl_hours * 3600,
    }
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).rstrip(b"=")
    sig = hmac.new(_get_signing_secret(settings), raw, hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=")
    return f"{raw.decode()}.{sig_b64.decode()}"


def decode_access_token(token: str, settings: Settings) -> dict:
    try:
        raw_part, sig_part = token.split(".", 1)
        expected_sig = hmac.new(
            _get_signing_secret(settings), raw_part.encode("utf-8"), hashlib.sha256
        ).digest()
        actual_sig = base64.urlsafe_b64decode(sig_part + "=" * (-len(sig_part) % 4))
        if not hmac.compare_digest(expected_sig, actual_sig):
            raise ValueError("Invalid signature")
        payload_bytes = base64.urlsafe_b64decode(raw_part + "=" * (-len(raw_part) % 4))
        payload = json.loads(payload_bytes.decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise ValueError("Token expired")
        return payload
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token. Please sign in again.",
        ) from exc


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    payload = decode_access_token(credentials.credentials, settings)
    user_id = payload.get("sub")
    with db_session(settings.db_path) as conn:
        user = row_to_dict(
            conn.execute(
                "SELECT id, email, is_demo FROM auth_users WHERE id = ?",
                (user_id,),
            ).fetchone()
        )
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account not found.",
            )
        profile = row_to_dict(
            conn.execute(
                "SELECT * FROM profiles WHERE id = ?",
                (user_id,),
            ).fetchone()
        )
    return {
        "id": user["id"],
        "email": user["email"],
        "is_demo": bool(user["is_demo"]),
        "profile": profile,
    }


CurrentUser = Annotated[dict, Depends(get_current_user)]
SettingsDep = Annotated[Settings, Depends(get_settings)]
