"""Módulo de auditoría mínima verificable con encadenamiento criptográfico SHA-256."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from typing import Any

from app.database import utc_now_iso

GENESIS_HASH = "0" * 64
SENSITIVE_KEYS = {"password", "password_hash", "token", "secret", "email", "authorization"}


def scrub_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Elimina claves sensibles para garantizar privacidad por diseño en los registros."""
    if not metadata:
        return {}
    clean: dict[str, Any] = {}
    for key, value in metadata.items():
        if key.lower() in SENSITIVE_KEYS:
            clean[key] = "[REDACTED]"
        elif isinstance(value, (str, int, float, bool)) or value is None:
            clean[key] = value
        else:
            clean[key] = str(value)[:200]
    return clean


def compute_entry_hash(
    timestamp: str,
    actor_user_id: int | None,
    actor_username: str,
    action: str,
    resource_type: str,
    resource_id: str,
    outcome: str,
    ip_address: str,
    metadata_json: str,
    prev_hash: str,
) -> str:
    payload = "|".join(
        [
            timestamp,
            "" if actor_user_id is None else str(actor_user_id),
            actor_username,
            action,
            resource_type,
            resource_id,
            outcome,
            ip_address,
            metadata_json,
            prev_hash,
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def append_audit_event(
    conn: sqlite3.Connection,
    *,
    actor_user_id: int | None,
    actor_username: str,
    action: str,
    resource_type: str,
    resource_id: str,
    outcome: str,
    ip_address: str,
    metadata: dict[str, Any] | None = None,
    in_transaction: bool = False,
) -> dict[str, Any]:
    """Inserta un evento en la bitácora encadenándolo al hash del registro anterior."""
    timestamp = utc_now_iso()
    clean_meta = scrub_metadata(metadata)
    metadata_json = json.dumps(clean_meta, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    if not in_transaction:
        conn.execute("BEGIN IMMEDIATE")
    try:
        last_row = conn.execute(
            "SELECT entry_hash FROM audit_logs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        prev_hash = last_row["entry_hash"] if last_row else GENESIS_HASH
        entry_hash = compute_entry_hash(
            timestamp=timestamp,
            actor_user_id=actor_user_id,
            actor_username=actor_username,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id),
            outcome=outcome,
            ip_address=ip_address,
            metadata_json=metadata_json,
            prev_hash=prev_hash,
        )
        cur = conn.execute(
            """
            INSERT INTO audit_logs (
                timestamp, actor_user_id, actor_username, action,
                resource_type, resource_id, outcome, ip_address,
                metadata_json, prev_hash, entry_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                timestamp,
                actor_user_id,
                actor_username,
                action,
                resource_type,
                str(resource_id),
                outcome,
                ip_address,
                metadata_json,
                prev_hash,
                entry_hash,
            ),
        )
        if not in_transaction:
            conn.execute("COMMIT")
        return {
            "id": cur.lastrowid,
            "timestamp": timestamp,
            "action": action,
            "outcome": outcome,
            "entry_hash": entry_hash,
        }
    except Exception:
        if not in_transaction:
            conn.execute("ROLLBACK")
        raise


def verify_audit_chain(conn: sqlite3.Connection) -> dict[str, Any]:
    """Recalcula la cadena SHA-256 completa para detectar alteraciones o borrados."""
    rows = conn.execute(
        """
        SELECT id, timestamp, actor_user_id, actor_username, action,
               resource_type, resource_id, outcome, ip_address,
               metadata_json, prev_hash, entry_hash
        FROM audit_logs
        ORDER BY id ASC
        """
    ).fetchall()

    expected_prev = GENESIS_HASH
    for row in rows:
        if row["prev_hash"] != expected_prev:
            return {
                "valid": False,
                "total_entries": len(rows),
                "broken_at_id": row["id"],
                "reason": "Discontinuidad en prev_hash (posible eliminación o reordenamiento).",
            }
        recomputed = compute_entry_hash(
            timestamp=row["timestamp"],
            actor_user_id=row["actor_user_id"],
            actor_username=row["actor_username"],
            action=row["action"],
            resource_type=row["resource_type"],
            resource_id=row["resource_id"],
            outcome=row["outcome"],
            ip_address=row["ip_address"],
            metadata_json=row["metadata_json"],
            prev_hash=row["prev_hash"],
        )
        if recomputed != row["entry_hash"]:
            return {
                "valid": False,
                "total_entries": len(rows),
                "broken_at_id": row["id"],
                "reason": "Alteración detectada en el contenido del registro de auditoría.",
            }
        expected_prev = row["entry_hash"]

    return {
        "valid": True,
        "total_entries": len(rows),
        "broken_at_id": None,
        "latest_hash": expected_prev,
        "reason": "Cadena de auditoría íntegra y verificada.",
    }
