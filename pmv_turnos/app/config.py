"""Configuración centralizada del PMV TurnoSeguro mediante variables de entorno."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "turnoseguro.db"


@dataclass(frozen=True)
class Settings:
    app_name: str
    version: str
    db_path: Path
    secret_key: str
    token_ttl_seconds: int
    max_login_attempts: int
    lockout_seconds: int
    rate_limit_rpm: int
    audit_retention_days: int
    seed_demo_data: bool
    cookie_secure: bool


def load_settings() -> Settings:
    """Carga configuración segura sin credenciales productivas codificadas en fuente."""
    db_env = os.getenv("TURNOSEGURO_DB_PATH")
    db_path = Path(db_env) if db_env else DEFAULT_DB_PATH

    secret_key = os.getenv("TURNOSEGURO_SECRET_KEY")
    if not secret_key or len(secret_key) < 32:
        # Clave efímera criptográficamente segura para ejecución local/demostración
        secret_key = secrets.token_hex(32)

    return Settings(
        app_name="TurnoSeguro PMV",
        version="1.0.0",
        db_path=db_path,
        secret_key=secret_key,
        token_ttl_seconds=int(os.getenv("TURNOSEGURO_TOKEN_TTL_SECONDS", "3600")),
        max_login_attempts=int(os.getenv("TURNOSEGURO_MAX_LOGIN_ATTEMPTS", "5")),
        lockout_seconds=int(os.getenv("TURNOSEGURO_LOCKOUT_SECONDS", "300")),
        rate_limit_rpm=int(os.getenv("TURNOSEGURO_RATE_LIMIT_RPM", "300")),
        audit_retention_days=int(os.getenv("TURNOSEGURO_AUDIT_RETENTION_DAYS", "90")),
        seed_demo_data=os.getenv("TURNOSEGURO_SEED_DEMO", "true").lower() == "true",
        cookie_secure=os.getenv("TURNOSEGURO_COOKIE_SECURE", "false").lower() == "true",
    )
