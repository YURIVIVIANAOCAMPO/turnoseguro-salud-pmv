"""Capa de persistencia SQLite (modo WAL) con integridad referencial y control ACID."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    email_masked TEXT NOT NULL,
    email_hash TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'admin')) DEFAULT 'user',
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until TEXT,
    consent_accepted INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS slots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_name TEXT NOT NULL,
    slot_date TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    location TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('AVAILABLE', 'BOOKED', 'CLOSED')) DEFAULT 'AVAILABLE',
    version INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    UNIQUE(service_name, slot_date, start_time, location)
);

CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_id INTEGER NOT NULL REFERENCES slots(id) ON DELETE RESTRICT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    reference_code TEXT NOT NULL UNIQUE,
    notes TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL CHECK (status IN ('CONFIRMED', 'CANCELLED')) DEFAULT 'CONFIRMED',
    created_at TEXT NOT NULL,
    cancelled_at TEXT
);

-- Garantía ACID a nivel de motor de base de datos: un turno solo puede tener una reserva activa.
CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_active_slot
ON appointments(slot_id)
WHERE status = 'CONFIRMED';

CREATE INDEX IF NOT EXISTS idx_appointments_user ON appointments(user_id);
CREATE INDEX IF NOT EXISTS idx_slots_date_status ON slots(slot_date, status);

CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    actor_user_id INTEGER,
    actor_username TEXT NOT NULL,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('SUCCESS', 'DENIED', 'FAILURE')),
    ip_address TEXT NOT NULL,
    metadata_json TEXT NOT NULL,
    prev_hash TEXT NOT NULL,
    entry_hash TEXT NOT NULL UNIQUE
);

CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_logs(action);
"""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=15.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA busy_timeout=10000;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


@contextmanager
def db_session(db_path: Path) -> Iterator[sqlite3.Connection]:
    conn = get_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: Path) -> None:
    with db_session(db_path) as conn:
        conn.executescript(SCHEMA_SQL)


def seed_demo_records(db_path: Path, hash_password_fn, mask_email_fn, hash_email_fn) -> None:
    """Crea usuarios de demostración y franjas de turnos iniciales solo si la BD está vacía."""
    with db_session(db_path) as conn:
        existing = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        if existing > 0:
            return

        now = utc_now_iso()
        demo_users = [
            (
                "admin",
                "Administradora de Turnos",
                mask_email_fn("admin@turnoseguro.demo"),
                hash_email_fn("admin@turnoseguro.demo"),
                hash_password_fn("AdminTurno#2026"),
                "admin",
                1,
                now,
            ),
            (
                "usuario.demo",
                "Usuario Demostración",
                mask_email_fn("usuario.demo@turnoseguro.demo"),
                hash_email_fn("usuario.demo@turnoseguro.demo"),
                hash_password_fn("TurnoDemo#2026"),
                "user",
                1,
                now,
            ),
        ]
        conn.executemany(
            """
            INSERT INTO users (
                username, display_name, email_masked, email_hash,
                password_hash, role, consent_accepted, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            demo_users,
        )

        base_date = datetime.now(timezone.utc).date() + timedelta(days=1)
        services = [
            ("Medicina General", "Consultorio 101 - Piso 1"),
            ("Odontología General", "Consultorio 204 - Piso 2"),
            ("Laboratorio Clínico", "Sala de Toma de Muestras - Piso 1"),
        ]
        hours = [("08:00", "08:30"), ("09:00", "09:30"), ("10:00", "10:30"), ("14:00", "14:30")]

        slot_rows = []
        for idx, (service_name, location) in enumerate(services):
            target_day = (base_date + timedelta(days=idx % 2)).isoformat()
            for start_t, end_t in hours:
                slot_rows.append(
                    (service_name, target_day, start_t, end_t, location, "AVAILABLE", 1, now)
                )

        conn.executemany(
            """
            INSERT INTO slots (
                service_name, slot_date, start_time, end_time,
                location, status, version, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            slot_rows,
        )
