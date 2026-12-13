"""Pruebas proporcionales de seguridad OWASP y auditoría criptográfica (TS-01 a TS-10)."""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.audit import scrub_metadata
from app.main import create_app
from tests.test_functional import make_test_settings


class SecurityAndAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.settings = make_test_settings(self._tmp.name, rate_limit_rpm=500)
        self.app = create_app(self.settings)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        self._tmp.cleanup()

    def _login_bearer(self, username: str, password: str) -> dict[str, str]:
        resp = self.client.post(
            "/api/v1/auth/login", json={"username": username, "password": password}
        )
        self.assertEqual(resp.status_code, 200)
        return {"Authorization": f"Bearer {resp.json()['access_token']}"}

    def test_ts01_unauthenticated_requests_denied(self) -> None:
        for path in ["/api/v1/slots", "/api/v1/appointments", "/api/v1/audit/logs", "/api/v1/admin/metrics"]:
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 401, f"Ruta {path} debería exigir autenticación")

    def test_ts02_brute_force_account_lockout(self) -> None:
        for attempt in range(4):
            r = self.client.post(
                "/api/v1/auth/login",
                json={"username": "usuario.demo", "password": f"WrongPass#{attempt}00"},
            )
            self.assertEqual(r.status_code, 401)

        # Quinto intento fallido bloquea temporalmente la cuenta (HTTP 423)
        r_lock = self.client.post(
            "/api/v1/auth/login",
            json={"username": "usuario.demo", "password": "WrongPass#500"},
        )
        self.assertEqual(r_lock.status_code, 423)

        # Incluso con contraseña correcta, mientras dure el bloqueo se deniega acceso
        r_valid_while_locked = self.client.post(
            "/api/v1/auth/login",
            json={"username": "usuario.demo", "password": "TurnoDemo#2026"},
        )
        self.assertEqual(r_valid_while_locked.status_code, 423)

    def test_ts03_rbac_blocks_standard_user_from_admin_endpoints(self) -> None:
        user_h = self._login_bearer("usuario.demo", "TurnoDemo#2026")
        self.assertEqual(self.client.get("/api/v1/audit/logs", headers=user_h).status_code, 403)
        self.assertEqual(self.client.get("/api/v1/audit/verify", headers=user_h).status_code, 403)
        self.assertEqual(self.client.get("/api/v1/admin/metrics", headers=user_h).status_code, 403)
        self.assertEqual(
            self.client.get("/api/v1/appointments?all_records=true", headers=user_h).status_code, 403
        )
        self.assertEqual(
            self.client.post(
                "/api/v1/slots",
                headers=user_h,
                json={
                    "service_name": "No autorizado",
                    "slot_date": "2026-12-22",
                    "start_time": "08:00",
                    "end_time": "08:30",
                    "location": "Sala X",
                },
            ).status_code,
            403,
        )

    def test_ts04_idor_prevention_on_appointment_cancellation(self) -> None:
        # Registrar segundo usuario
        self.client.post(
            "/api/v1/auth/register",
            json={
                "username": "atacante.test",
                "display_name": "Usuario Dos",
                "email": "dos@ejemplo.edu",
                "password": "ClaveSegura#2026",
                "consent_accepted": True,
            },
        )
        user_a = self._login_bearer("usuario.demo", "TurnoDemo#2026")
        user_b = self._login_bearer("atacante.test", "ClaveSegura#2026")

        slots = self.client.get("/api/v1/slots?status=AVAILABLE", headers=user_a).json()["slots"]
        appt_id = self.client.post(
            "/api/v1/appointments",
            headers=user_a,
            json={"slot_id": slots[0]["id"], "notes": "Reserva privada de A"},
        ).json()["appointment"]["id"]

        # Usuario B intenta cancelar el turno de Usuario A -> HTTP 403
        r_idor = self.client.delete(f"/api/v1/appointments/{appt_id}", headers=user_b)
        self.assertEqual(r_idor.status_code, 403)

        # Verificar que el intento IDOR quedó registrado en la bitácora de auditoría
        admin_h = self._login_bearer("admin", "AdminTurno#2026")
        logs = self.client.get("/api/v1/audit/logs?limit=20", headers=admin_h).json()["logs"]
        idor_events = [
            l for l in logs if l["action"] == "APPOINTMENT_CANCEL" and l["outcome"] == "DENIED"
        ]
        self.assertGreaterEqual(len(idor_events), 1)

    def test_ts05_csrf_header_enforced_for_cookie_mutations(self) -> None:
        # Iniciar sesión vía cookie (sin enviar Authorization Bearer)
        r_login = self.client.post(
            "/api/v1/auth/login",
            json={"username": "usuario.demo", "password": "TurnoDemo#2026"},
        )
        self.assertEqual(r_login.status_code, 200)
        slots = self.client.get("/api/v1/slots?status=AVAILABLE").json()["slots"]

        # POST mutador solo con cookie pero SIN X-Requested-With debe bloquearse (403)
        r_no_csrf = self.client.post(
            "/api/v1/appointments",
            json={"slot_id": slots[0]["id"], "notes": "Intento CSRF"},
        )
        self.assertEqual(r_no_csrf.status_code, 403)

        # Con encabezado X-Requested-With: TurnoSeguroUI debe proceder (201)
        r_ok = self.client.post(
            "/api/v1/appointments",
            headers={"X-Requested-With": "TurnoSeguroUI"},
            json={"slot_id": slots[0]["id"], "notes": "Solicitud legítima UI"},
        )
        self.assertEqual(r_ok.status_code, 201)

    def test_ts06_sql_injection_neutralized(self) -> None:
        r_sqli_login = self.client.post(
            "/api/v1/auth/login",
            json={"username": "admin' OR '1'='1' --", "password": "x"},
        )
        self.assertEqual(r_sqli_login.status_code, 401)

        user_h = self._login_bearer("usuario.demo", "TurnoDemo#2026")
        r_sqli_query = self.client.get(
            "/api/v1/slots",
            headers=user_h,
            params={"service_name": "'; DROP TABLE slots; --"},
        )
        self.assertEqual(r_sqli_query.status_code, 200)
        self.assertEqual(r_sqli_query.json()["count"], 0)

        # Confirmar que la tabla slots sigue intacta
        r_after = self.client.get("/api/v1/slots", headers=user_h)
        self.assertGreaterEqual(r_after.json()["count"], 12)

    def test_ts07_owasp_security_headers_and_scrypt_storage(self) -> None:
        resp = self.client.get("/api/v1/health")
        self.assertEqual(resp.headers.get("x-content-type-options"), "nosniff")
        self.assertEqual(resp.headers.get("x-frame-options"), "DENY")
        self.assertEqual(resp.headers.get("referrer-policy"), "no-referrer")
        self.assertIn("default-src 'self'", resp.headers.get("content-security-policy", ""))
        self.assertEqual(resp.headers.get("cache-control"), "no-store")
        self.assertIn("x-response-time-ms", resp.headers)

        # Confirmar almacenamiento scrypt (sin contraseñas en texto plano)
        conn = sqlite3.connect(str(self.settings.db_path))
        rows = conn.execute("SELECT password_hash FROM users").fetchall()
        conn.close()
        for (pw_hash,) in rows:
            self.assertTrue(pw_hash.startswith("scrypt$"))
            self.assertNotIn("TurnoDemo#2026", pw_hash)
            self.assertNotIn("AdminTurno#2026", pw_hash)

    def test_ts08_rate_limiting_triggers_http_429(self) -> None:
        tmp_rl = tempfile.TemporaryDirectory()
        try:
            low_settings = make_test_settings(tmp_rl.name, rate_limit_rpm=5)
            rl_app = create_app(low_settings)
            rl_client = TestClient(rl_app)
            statuses = [rl_client.get("/api/v1/health").status_code for _ in range(7)]
            rl_client.close()
            self.assertEqual(statuses[:5], [200, 200, 200, 200, 200])
            self.assertIn(429, statuses[5:])
        finally:
            tmp_rl.cleanup()

    def test_ts09_audit_chain_integrity_and_tamper_detection(self) -> None:
        user_h = self._login_bearer("usuario.demo", "TurnoDemo#2026")
        admin_h = self._login_bearer("admin", "AdminTurno#2026")
        slots = self.client.get("/api/v1/slots?status=AVAILABLE", headers=user_h).json()["slots"]
        self.client.post(
            "/api/v1/appointments",
            headers=user_h,
            json={"slot_id": slots[0]["id"], "notes": "Evento auditable"},
        )

        # En operación normal, la cadena SHA-256 debe ser 100% íntegra
        r_valid = self.client.get("/api/v1/audit/verify", headers=admin_h)
        self.assertEqual(r_valid.status_code, 200)
        self.assertTrue(r_valid.json()["valid"])
        self.assertGreaterEqual(r_valid.json()["total_entries"], 3)

        # Simular manipulación maliciosa directa sobre la BD SQLite
        conn = sqlite3.connect(str(self.settings.db_path))
        conn.execute("UPDATE audit_logs SET outcome = 'SUCCESS', actor_username = 'manipulado' WHERE id = 1")
        conn.commit()
        conn.close()

        # El verificador criptográfico debe detectar inmediatamente la alteración en id=1
        r_tampered = self.client.get("/api/v1/audit/verify", headers=admin_h)
        self.assertEqual(r_tampered.status_code, 200)
        body = r_tampered.json()
        self.assertFalse(body["valid"])
        self.assertEqual(body["broken_at_id"], 1)

    def test_ts10_privacy_by_design_redacts_sensitive_metadata(self) -> None:
        scrubbed = scrub_metadata(
            {
                "password": "Secret#123",
                "token": "abc.def.ghi",
                "email": "persona@dominio.com",
                "slot_id": 4,
            }
        )
        self.assertEqual(scrubbed["password"], "[REDACTED]")
        self.assertEqual(scrubbed["token"], "[REDACTED]")
        self.assertEqual(scrubbed["email"], "[REDACTED]")
        self.assertEqual(scrubbed["slot_id"], 4)

    def test_ts11_token_tampering_and_expiration_rejected(self) -> None:
        from app.config import load_settings
        from app.security import TokenManager

        cfg = load_settings()
        self.assertGreaterEqual(len(cfg.secret_key), 32)

        tm = TokenManager("unit-test-secret-key-at-least-32-bytes-long", ttl_seconds=-1)
        expired_token = tm.create_token(1, "user1", "user")
        self.assertIsNone(tm.verify_token(expired_token))

        tm_ok = TokenManager("unit-test-secret-key-at-least-32-bytes-long", ttl_seconds=600)
        valid_token = tm_ok.create_token(1, "user1", "user")
        tampered = valid_token[:-4] + "AAAA"
        self.assertIsNone(tm_ok.verify_token(tampered))
        self.assertIsNone(tm_ok.verify_token("malformed.token"))


if __name__ == "__main__":
    unittest.main()
