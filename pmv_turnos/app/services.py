"""Servicios de dominio del PMV TurnoSeguro: autenticación, turnos atómicos y auditoría."""

from __future__ import annotations

import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from app.audit import append_audit_event, verify_audit_chain
from app.config import Settings
from app.database import db_session, utc_now_iso
from app.security import (
    TokenManager,
    hash_email,
    hash_password,
    mask_email,
    sanitize_text,
    validate_email,
    validate_password_strength,
    validate_username,
    verify_password,
)


class DomainError(Exception):
    """Error controlado de negocio o seguridad mapeado a códigos HTTP seguros."""

    def __init__(self, message: str, status_code: int = 400, code: str = "DOMAIN_ERROR") -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class TurnoSeguroService:
    def __init__(self, settings: Settings, token_manager: TokenManager) -> None:
        self.settings = settings
        self.tokens = token_manager

    def register_user(
        self,
        *,
        username: str,
        display_name: str,
        email: str,
        password: str,
        consent_accepted: bool,
        ip_address: str,
    ) -> dict[str, Any]:
        if not consent_accepted:
            raise DomainError(
                "Debe aceptar el aviso de tratamiento mínimo de datos personales.",
                status_code=400,
                code="CONSENT_REQUIRED",
            )
        try:
            clean_user = validate_username(username)
            clean_email = validate_email(email)
            validate_password_strength(password)
        except ValueError as exc:
            raise DomainError(str(exc), status_code=422, code="VALIDATION_ERROR") from exc

        clean_name = sanitize_text(display_name, max_len=80)
        if len(clean_name) < 3:
            raise DomainError(
                "El nombre visible debe tener al menos 3 caracteres.",
                status_code=422,
                code="VALIDATION_ERROR",
            )

        pw_hash = hash_password(password)
        e_masked = mask_email(clean_email)
        e_hash = hash_email(clean_email)
        now = utc_now_iso()

        with db_session(self.settings.db_path) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                cur = conn.execute(
                    """
                    INSERT INTO users (
                        username, display_name, email_masked, email_hash,
                        password_hash, role, consent_accepted, created_at
                    ) VALUES (?, ?, ?, ?, ?, 'user', 1, ?)
                    """,
                    (clean_user, clean_name, e_masked, e_hash, pw_hash, now),
                )
                user_id = int(cur.lastrowid)
                append_audit_event(
                    conn,
                    actor_user_id=user_id,
                    actor_username=clean_user,
                    action="USER_REGISTER",
                    resource_type="user",
                    resource_id=str(user_id),
                    outcome="SUCCESS",
                    ip_address=ip_address,
                    metadata={"role": "user", "consent_accepted": True},
                    in_transaction=True,
                )
                conn.execute("COMMIT")
            except sqlite3.IntegrityError as exc:
                conn.execute("ROLLBACK")
                append_audit_event(
                    conn,
                    actor_user_id=None,
                    actor_username=clean_user,
                    action="USER_REGISTER",
                    resource_type="user",
                    resource_id=clean_user,
                    outcome="FAILURE",
                    ip_address=ip_address,
                    metadata={"reason": "duplicate_user_or_email"},
                )
                raise DomainError(
                    "El nombre de usuario o correo ya se encuentra registrado.",
                    status_code=409,
                    code="USER_EXISTS",
                ) from exc
            except Exception:
                conn.execute("ROLLBACK")
                raise

        return {
            "id": user_id,
            "username": clean_user,
            "display_name": clean_name,
            "email_masked": e_masked,
            "role": "user",
            "created_at": now,
        }

    def authenticate_user(
        self, *, username: str, password: str, ip_address: str
    ) -> tuple[dict[str, Any], str]:
        clean_user = (username or "").strip().lower()
        now_dt = datetime.now(timezone.utc)

        with db_session(self.settings.db_path) as conn:
            row = conn.execute(
                """
                SELECT id, username, display_name, email_masked, password_hash,
                       role, failed_attempts, locked_until
                FROM users WHERE username = ?
                """,
                (clean_user,),
            ).fetchone()

            if not row:
                append_audit_event(
                    conn,
                    actor_user_id=None,
                    actor_username=clean_user or "unknown",
                    action="AUTH_LOGIN",
                    resource_type="session",
                    resource_id=clean_user or "unknown",
                    outcome="DENIED",
                    ip_address=ip_address,
                    metadata={"reason": "invalid_credentials"},
                )
                raise DomainError(
                    "Credenciales inválidas.", status_code=401, code="INVALID_CREDENTIALS"
                )

            if row["locked_until"]:
                locked_until_dt = datetime.fromisoformat(row["locked_until"])
                if locked_until_dt > now_dt:
                    remaining = int((locked_until_dt - now_dt).total_seconds())
                    append_audit_event(
                        conn,
                        actor_user_id=row["id"],
                        actor_username=row["username"],
                        action="AUTH_LOGIN",
                        resource_type="session",
                        resource_id=str(row["id"]),
                        outcome="DENIED",
                        ip_address=ip_address,
                        metadata={"reason": "account_locked", "remaining_seconds": remaining},
                    )
                    raise DomainError(
                        f"Cuenta bloqueada temporalmente por seguridad. Intente en {remaining} segundos.",
                        status_code=423,
                        code="ACCOUNT_LOCKED",
                    )

            if not verify_password(password or "", row["password_hash"]):
                new_attempts = int(row["failed_attempts"]) + 1
                locked_until_str = None
                if new_attempts >= self.settings.max_login_attempts:
                    locked_until_str = (
                        now_dt + timedelta(seconds=self.settings.lockout_seconds)
                    ).isoformat()

                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "UPDATE users SET failed_attempts = ?, locked_until = ? WHERE id = ?",
                    (new_attempts, locked_until_str, row["id"]),
                )
                append_audit_event(
                    conn,
                    actor_user_id=row["id"],
                    actor_username=row["username"],
                    action="AUTH_LOGIN",
                    resource_type="session",
                    resource_id=str(row["id"]),
                    outcome="DENIED",
                    ip_address=ip_address,
                    metadata={
                        "reason": "wrong_password",
                        "failed_attempts": new_attempts,
                        "locked": locked_until_str is not None,
                    },
                    in_transaction=True,
                )
                conn.execute("COMMIT")
                if locked_until_str:
                    raise DomainError(
                        "Cuenta bloqueada temporalmente tras múltiples intentos fallidos.",
                        status_code=423,
                        code="ACCOUNT_LOCKED",
                    )
                raise DomainError(
                    "Credenciales inválidas.", status_code=401, code="INVALID_CREDENTIALS"
                )

            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                "UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?",
                (row["id"],),
            )
            append_audit_event(
                conn,
                actor_user_id=row["id"],
                actor_username=row["username"],
                action="AUTH_LOGIN",
                resource_type="session",
                resource_id=str(row["id"]),
                outcome="SUCCESS",
                ip_address=ip_address,
                metadata={"role": row["role"]},
                in_transaction=True,
            )
            conn.execute("COMMIT")

            token = self.tokens.create_token(row["id"], row["username"], row["role"])
            user_data = {
                "id": row["id"],
                "username": row["username"],
                "display_name": row["display_name"],
                "email_masked": row["email_masked"],
                "role": row["role"],
            }
            return user_data, token

    def record_logout(self, *, actor: dict[str, Any], token: str, ip_address: str) -> None:
        self.tokens.revoke_token(token)
        with db_session(self.settings.db_path) as conn:
            append_audit_event(
                conn,
                actor_user_id=int(actor["sub"]),
                actor_username=str(actor["username"]),
                action="AUTH_LOGOUT",
                resource_type="session",
                resource_id=str(actor["sub"]),
                outcome="SUCCESS",
                ip_address=ip_address,
                metadata={},
            )

    def get_user_profile(self, user_id: int) -> dict[str, Any]:
        with db_session(self.settings.db_path) as conn:
            row = conn.execute(
                """
                SELECT id, username, display_name, email_masked, role, created_at
                FROM users WHERE id = ?
                """,
                (user_id,),
            ).fetchone()
            if not row:
                raise DomainError("Usuario no encontrado.", status_code=404, code="NOT_FOUND")
            return dict(row)

    def list_slots(self, *, status: str | None = None, service_name: str | None = None) -> list[dict[str, Any]]:
        query = """
            SELECT id, service_name, slot_date, start_time, end_time, location, status, version
            FROM slots
            WHERE 1=1
        """
        params: list[Any] = []
        if status and status in {"AVAILABLE", "BOOKED", "CLOSED"}:
            query += " AND status = ?"
            params.append(status)
        if service_name:
            query += " AND service_name = ?"
            params.append(sanitize_text(service_name, max_len=100))
        query += " ORDER BY slot_date ASC, start_time ASC, id ASC"

        with db_session(self.settings.db_path) as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def create_slot(
        self,
        *,
        actor: dict[str, Any],
        service_name: str,
        slot_date: str,
        start_time: str,
        end_time: str,
        location: str,
        ip_address: str,
    ) -> dict[str, Any]:
        s_name = sanitize_text(service_name, max_len=100)
        s_loc = sanitize_text(location, max_len=100)
        if len(s_name) < 3 or len(s_loc) < 3:
            raise DomainError("Servicio y ubicación deben tener al menos 3 caracteres.", 422, "VALIDATION_ERROR")
        if start_time >= end_time:
            raise DomainError("La hora de inicio debe ser anterior a la hora de fin.", 422, "VALIDATION_ERROR")
        now = utc_now_iso()

        with db_session(self.settings.db_path) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                cur = conn.execute(
                    """
                    INSERT INTO slots (
                        service_name, slot_date, start_time, end_time,
                        location, status, version, created_at
                    ) VALUES (?, ?, ?, ?, ?, 'AVAILABLE', 1, ?)
                    """,
                    (s_name, slot_date, start_time, end_time, s_loc, now),
                )
                slot_id = int(cur.lastrowid)
                append_audit_event(
                    conn,
                    actor_user_id=int(actor["sub"]),
                    actor_username=str(actor["username"]),
                    action="SLOT_CREATE",
                    resource_type="slot",
                    resource_id=str(slot_id),
                    outcome="SUCCESS",
                    ip_address=ip_address,
                    metadata={"service_name": s_name, "slot_date": slot_date, "start_time": start_time},
                    in_transaction=True,
                )
                conn.execute("COMMIT")
            except sqlite3.IntegrityError as exc:
                conn.execute("ROLLBACK")
                raise DomainError(
                    "Ya existe una franja idéntica para ese servicio, fecha, hora y ubicación.",
                    status_code=409,
                    code="SLOT_DUPLICATE",
                ) from exc
            except Exception:
                conn.execute("ROLLBACK")
                raise

        return {
            "id": slot_id,
            "service_name": s_name,
            "slot_date": slot_date,
            "start_time": start_time,
            "end_time": end_time,
            "location": s_loc,
            "status": "AVAILABLE",
            "version": 1,
        }

    def book_slot_atomic(
        self,
        *,
        actor: dict[str, Any],
        slot_id: int,
        notes: str,
        ip_address: str,
    ) -> dict[str, Any]:
        """Reserva atómica con bloqueo de escritura SQLite + índice único parcial anti-colisión."""
        clean_notes = sanitize_text(notes, max_len=240)
        user_id = int(actor["sub"])
        username = str(actor["username"])
        now = utc_now_iso()
        ref_code = f"TS-{secrets.token_hex(4).upper()}"

        with db_session(self.settings.db_path) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                slot = conn.execute(
                    """
                    SELECT id, service_name, slot_date, start_time, end_time, location, status, version
                    FROM slots WHERE id = ?
                    """,
                    (slot_id,),
                ).fetchone()

                if not slot:
                    append_audit_event(
                        conn,
                        actor_user_id=user_id,
                        actor_username=username,
                        action="APPOINTMENT_BOOK",
                        resource_type="slot",
                        resource_id=str(slot_id),
                        outcome="FAILURE",
                        ip_address=ip_address,
                        metadata={"reason": "slot_not_found"},
                        in_transaction=True,
                    )
                    conn.execute("COMMIT")
                    raise DomainError("La franja solicitada no existe.", status_code=404, code="SLOT_NOT_FOUND")

                if slot["status"] != "AVAILABLE":
                    append_audit_event(
                        conn,
                        actor_user_id=user_id,
                        actor_username=username,
                        action="APPOINTMENT_BOOK",
                        resource_type="slot",
                        resource_id=str(slot_id),
                        outcome="DENIED",
                        ip_address=ip_address,
                        metadata={"reason": "slot_unavailable", "current_status": slot["status"]},
                        in_transaction=True,
                    )
                    conn.execute("COMMIT")
                    raise DomainError(
                        "El turno seleccionado ya fue asignado o no está disponible.",
                        status_code=409,
                        code="SLOT_CONFLICT",
                    )

                # Control optimista + atómico adicional sobre la versión de la franja
                upd = conn.execute(
                    """
                    UPDATE slots
                    SET status = 'BOOKED', version = version + 1
                    WHERE id = ? AND status = 'AVAILABLE' AND version = ?
                    """,
                    (slot_id, slot["version"]),
                )
                if upd.rowcount != 1:
                    conn.execute("ROLLBACK")
                    raise DomainError(
                        "Conflicto de concurrencia al reservar el turno. Seleccione otra franja.",
                        status_code=409,
                        code="SLOT_CONFLICT",
                    )

                cur = conn.execute(
                    """
                    INSERT INTO appointments (slot_id, user_id, reference_code, notes, status, created_at)
                    VALUES (?, ?, ?, ?, 'CONFIRMED', ?)
                    """,
                    (slot_id, user_id, ref_code, clean_notes, now),
                )
                appt_id = int(cur.lastrowid)

                append_audit_event(
                    conn,
                    actor_user_id=user_id,
                    actor_username=username,
                    action="APPOINTMENT_BOOK",
                    resource_type="appointment",
                    resource_id=str(appt_id),
                    outcome="SUCCESS",
                    ip_address=ip_address,
                    metadata={
                        "slot_id": slot_id,
                        "reference_code": ref_code,
                        "service_name": slot["service_name"],
                    },
                    in_transaction=True,
                )
                conn.execute("COMMIT")
            except DomainError:
                raise
            except sqlite3.IntegrityError as exc:
                conn.execute("ROLLBACK")
                raise DomainError(
                    "El turno ya cuenta con una reserva confirmada.",
                    status_code=409,
                    code="SLOT_CONFLICT",
                ) from exc
            except Exception:
                conn.execute("ROLLBACK")
                raise

        return {
            "id": appt_id,
            "slot_id": slot_id,
            "reference_code": ref_code,
            "service_name": slot["service_name"],
            "slot_date": slot["slot_date"],
            "start_time": slot["start_time"],
            "end_time": slot["end_time"],
            "location": slot["location"],
            "notes": clean_notes,
            "status": "CONFIRMED",
            "created_at": now,
        }

    def list_appointments(self, *, actor: dict[str, Any], all_records: bool = False) -> list[dict[str, Any]]:
        is_admin = actor.get("role") == "admin"
        with db_session(self.settings.db_path) as conn:
            if all_records and is_admin:
                rows = conn.execute(
                    """
                    SELECT a.id, a.slot_id, a.user_id, u.username, u.display_name,
                           a.reference_code, a.notes, a.status, a.created_at, a.cancelled_at,
                           s.service_name, s.slot_date, s.start_time, s.end_time, s.location
                    FROM appointments a
                    JOIN slots s ON s.id = a.slot_id
                    JOIN users u ON u.id = a.user_id
                    ORDER BY a.created_at DESC, a.id DESC
                    """
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT a.id, a.slot_id, a.user_id, u.username, u.display_name,
                           a.reference_code, a.notes, a.status, a.created_at, a.cancelled_at,
                           s.service_name, s.slot_date, s.start_time, s.end_time, s.location
                    FROM appointments a
                    JOIN slots s ON s.id = a.slot_id
                    JOIN users u ON u.id = a.user_id
                    WHERE a.user_id = ?
                    ORDER BY a.created_at DESC, a.id DESC
                    """,
                    (int(actor["sub"]),),
                ).fetchall()
            return [dict(r) for r in rows]

    def cancel_appointment(
        self, *, actor: dict[str, Any], appointment_id: int, ip_address: str
    ) -> dict[str, Any]:
        user_id = int(actor["sub"])
        username = str(actor["username"])
        is_admin = actor.get("role") == "admin"
        now = utc_now_iso()

        with db_session(self.settings.db_path) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                appt = conn.execute(
                    """
                    SELECT id, slot_id, user_id, reference_code, status
                    FROM appointments WHERE id = ?
                    """,
                    (appointment_id,),
                ).fetchone()

                if not appt:
                    conn.execute("ROLLBACK")
                    raise DomainError("Reserva no encontrada.", status_code=404, code="NOT_FOUND")

                # Control estricto anti-IDOR: solo el titular o un administrador puede cancelar
                if int(appt["user_id"]) != user_id and not is_admin:
                    append_audit_event(
                        conn,
                        actor_user_id=user_id,
                        actor_username=username,
                        action="APPOINTMENT_CANCEL",
                        resource_type="appointment",
                        resource_id=str(appointment_id),
                        outcome="DENIED",
                        ip_address=ip_address,
                        metadata={"reason": "idor_ownership_violation"},
                        in_transaction=True,
                    )
                    conn.execute("COMMIT")
                    raise DomainError(
                        "No tiene permisos para cancelar una reserva perteneciente a otro usuario.",
                        status_code=403,
                        code="FORBIDDEN",
                    )

                if appt["status"] == "CANCELLED":
                    conn.execute("ROLLBACK")
                    raise DomainError("La reserva ya fue cancelada previamente.", status_code=409, code="ALREADY_CANCELLED")

                conn.execute(
                    "UPDATE appointments SET status = 'CANCELLED', cancelled_at = ? WHERE id = ?",
                    (now, appointment_id),
                )
                conn.execute(
                    "UPDATE slots SET status = 'AVAILABLE', version = version + 1 WHERE id = ?",
                    (appt["slot_id"],),
                )
                append_audit_event(
                    conn,
                    actor_user_id=user_id,
                    actor_username=username,
                    action="APPOINTMENT_CANCEL",
                    resource_type="appointment",
                    resource_id=str(appointment_id),
                    outcome="SUCCESS",
                    ip_address=ip_address,
                    metadata={"slot_id": appt["slot_id"], "reference_code": appt["reference_code"]},
                    in_transaction=True,
                )
                conn.execute("COMMIT")
            except DomainError:
                raise
            except Exception:
                conn.execute("ROLLBACK")
                raise

        return {
            "id": appointment_id,
            "slot_id": appt["slot_id"],
            "reference_code": appt["reference_code"],
            "status": "CANCELLED",
            "cancelled_at": now,
        }

    def list_audit_logs(self, *, limit: int = 100) -> list[dict[str, Any]]:
        safe_limit = max(1, min(limit, 500))
        with db_session(self.settings.db_path) as conn:
            rows = conn.execute(
                """
                SELECT id, timestamp, actor_user_id, actor_username, action,
                       resource_type, resource_id, outcome, ip_address,
                       metadata_json, prev_hash, entry_hash
                FROM audit_logs
                ORDER BY id DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def verify_audit_integrity(self) -> dict[str, Any]:
        with db_session(self.settings.db_path) as conn:
            return verify_audit_chain(conn)

    def get_summary_metrics(self) -> dict[str, Any]:
        with db_session(self.settings.db_path) as conn:
            total_users = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
            slots_available = conn.execute(
                "SELECT COUNT(*) AS c FROM slots WHERE status = 'AVAILABLE'"
            ).fetchone()["c"]
            slots_booked = conn.execute(
                "SELECT COUNT(*) AS c FROM slots WHERE status = 'BOOKED'"
            ).fetchone()["c"]
            active_appts = conn.execute(
                "SELECT COUNT(*) AS c FROM appointments WHERE status = 'CONFIRMED'"
            ).fetchone()["c"]
            cancelled_appts = conn.execute(
                "SELECT COUNT(*) AS c FROM appointments WHERE status = 'CANCELLED'"
            ).fetchone()["c"]
            audit_total = conn.execute("SELECT COUNT(*) AS c FROM audit_logs").fetchone()["c"]
            audit_denied = conn.execute(
                "SELECT COUNT(*) AS c FROM audit_logs WHERE outcome = 'DENIED'"
            ).fetchone()["c"]
            integrity = verify_audit_chain(conn)

        return {
            "users_total": total_users,
            "slots_available": slots_available,
            "slots_booked": slots_booked,
            "appointments_confirmed": active_appts,
            "appointments_cancelled": cancelled_appts,
            "audit_events_total": audit_total,
            "audit_events_denied": audit_denied,
            "audit_chain_valid": integrity["valid"],
            "audit_retention_days": self.settings.audit_retention_days,
        }
