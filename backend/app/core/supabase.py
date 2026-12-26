"""Supabase client preparation layer (backend-only).

In Milestone 1, this module checks configuration readiness without forcing
the `supabase` SDK or live credentials to be present. Milestone 2 wires
authenticated user-scoped and service-role repositories through this boundary.
"""

from typing import Any

from app.core.config import Settings, get_settings


class SupabaseNotConfiguredError(RuntimeError):
    """Raised when Supabase client access is requested before configuration."""


def get_supabase_status(settings: Settings | None = None) -> dict[str, str]:
    """Return non-secret Supabase readiness status for health diagnostics."""
    cfg = settings or get_settings()
    if not cfg.supabase_url.strip():
        return {
            "status": "not_configured",
            "detail": "SUPABASE_URL is not set. Database persistence starts in Milestone 2.",
        }
    if not cfg.supabase_configured:
        return {
            "status": "not_configured",
            "detail": "SUPABASE_URL is set, but API key credentials are missing.",
        }
    try:
        import supabase  # noqa: F401
    except ImportError:
        return {
            "status": "degraded",
            "detail": "Supabase credentials found, but optional 'supabase' SDK is not installed.",
        }
    return {
        "status": "configured",
        "detail": "Supabase URL, credentials, and SDK are available.",
    }


def get_supabase_client(
    *, use_service_role: bool = False, settings: Settings | None = None
) -> Any:
    """Create a Supabase client on demand. Never expose service-role keys to clients."""
    cfg = settings or get_settings()
    if not cfg.supabase_url.strip():
        raise SupabaseNotConfiguredError("SUPABASE_URL is not configured.")

    secret = cfg.supabase_service_role_key if use_service_role else cfg.supabase_anon_key
    if secret is None or not secret.get_secret_value().strip():
        role_name = "service-role" if use_service_role else "anon"
        raise SupabaseNotConfiguredError(f"Supabase {role_name} key is not configured.")

    try:
        from supabase import create_client
    except ImportError as exc:
        raise SupabaseNotConfiguredError(
            "The optional 'supabase' Python package is not installed yet."
        ) from exc

    return create_client(cfg.supabase_url.strip(), secret.get_secret_value().strip())
