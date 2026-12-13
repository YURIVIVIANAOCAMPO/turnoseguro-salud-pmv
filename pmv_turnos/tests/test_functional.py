"""Pruebas funcionales extremo a extremo (TF-01 a TF-08) del PMV TurnoSeguro."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def make_test_settings(tmp_dir: str, rate_limit_rpm: int = 1000) -> Settings:
    return Settings(
        app_name="TurnoSeguro PMV Test",
        version="1.0.0",
        db_path=Path(tmp_dir) / "test_turnoseguro.db",
        secret_key="test-secret-key-with-sufficient-entropy-for-hmac-sha256-signing",
        token_ttl_seconds=3600,
        max_login_attempts=5,
        lockout_seconds=300,
        rate_limit_rpm=rate_limit_rpm,
        audit_retention_days=90,
        seed_demo_data=True,
        cookie_secure=False,
    )


class FunctionalTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.settings = make_test_settings(self._tmp.name)
        self.app = create_app(self.settings)
        self.client = TestClient(self.app)
        self.ui_headers = {"X-Requested-With": "TurnoSeguroUI"}

    def tearDown(self) -> None:
        self.client.close()
        self._tmp.cleanup()

    def _login_bearer(self, username: str, password: str) -> dict[str, str]:
        resp = self.client.post(
            "/api/v1/auth/login", json={"username": username, "password": password}
        )
        self.assertEqual(resp.status_code, 200)
        token = resp.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    def test_tf01_health_and_frontend_served(self) -> None:
        r_health = self.client.get("/api/v1/health")
        self.assertEqual(r_health.status_code, 200)
        self.assertEqual(r_health.json()["status"], "ok")

        r_ui = self.client.get("/")
        self.assertEqual(r_ui.status_code, 200)
        self.assertIn("TurnoSeguro PMV", r_ui.text)

    def test_tf02_register_valid_user_masks_email(self) -> None:
        resp = self.client.post(
            "/api/v1/auth/register",
            json={
                "username": "camila.ruiz",
                "display_name": "Camila Ruiz",
                "email": "camila.ruiz@universidad.edu",
                "password": "ClaveSegura#2026",
                "consent_accepted": True,
            },
        )
        self.assertEqual(resp.status_code, 201)
        user = resp.json()["user"]
        self.assertEqual(user["username"], "camila.ruiz")
        self.assertEqual(user["role"], "user")
        self.assertIn("*", user["email_masked"])
        self.assertNotIn("camila.ruiz@", user["email_masked"])

        # Duplicado debe fallar con 409
        dup = self.client.post(
            "/api/v1/auth/register",
            json={
                "username": "camila.ruiz",
                "display_name": "Camila Ruiz",
                "email": "otra@universidad.edu",
                "password": "ClaveSegura#2026",
                "consent_accepted": True,
            },
        )
        self.assertEqual(dup.status_code, 409)

    def test_tf03_register_rejects_missing_consent_and_weak_password(self) -> None:
        r_no_consent = self.client.post(
            "/api/v1/auth/register",
            json={
                "username": "sin.consent",
                "display_name": "Sin Consentimiento",
                "email": "sin@ejemplo.edu",
                "password": "ClaveSegura#2026",
                "consent_accepted": False,
            },
        )
        self.assertEqual(r_no_consent.status_code, 400)

        r_weak_pw = self.client.post(
            "/api/v1/auth/register",
            json={
                "username": "clave.debil",
                "display_name": "Clave Debil",
                "email": "debil@ejemplo.edu",
                "password": "password1234",
                "consent_accepted": True,
            },
        )
        self.assertEqual(r_weak_pw.status_code, 422)

    def test_tf04_login_profile_and_logout_revocation(self) -> None:
        headers = self._login_bearer("usuario.demo", "TurnoDemo#2026")
        r_me = self.client.get("/api/v1/auth/me", headers=headers)
        self.assertEqual(r_me.status_code, 200)
        self.assertEqual(r_me.json()["user"]["username"], "usuario.demo")

        r_out = self.client.post("/api/v1/auth/logout", headers=headers)
        self.assertEqual(r_out.status_code, 200)

        # El token revocado ya no debe ser aceptado
        r_after = self.client.get("/api/v1/auth/me", headers=headers)
        self.assertEqual(r_after.status_code, 401)

    def test_tf05_atomic_booking_and_double_booking_prevention(self) -> None:
        headers = self._login_bearer("usuario.demo", "TurnoDemo#2026")
        slots = self.client.get("/api/v1/slots?status=AVAILABLE", headers=headers).json()["slots"]
        self.assertGreater(len(slots), 0)
        slot_id = slots[0]["id"]

        r_book = self.client.post(
            "/api/v1/appointments",
            headers=headers,
            json={"slot_id": slot_id, "notes": "Consulta de certificado"},
        )
        self.assertEqual(r_book.status_code, 201)
        appt = r_book.json()["appointment"]
        self.assertTrue(appt["reference_code"].startswith("TS-"))
        self.assertEqual(appt["status"], "CONFIRMED")

        # Segundo intento sobre la misma franja debe retornar 409 Conflict
        r_dup = self.client.post(
            "/api/v1/appointments",
            headers=headers,
            json={"slot_id": slot_id, "notes": "Intento duplicado"},
        )
        self.assertEqual(r_dup.status_code, 409)

    def test_tf06_cancel_releases_slot_for_rebooking(self) -> None:
        headers = self._login_bearer("usuario.demo", "TurnoDemo#2026")
        slots = self.client.get("/api/v1/slots?status=AVAILABLE", headers=headers).json()["slots"]
        slot_id = slots[1]["id"]

        appt_id = self.client.post(
            "/api/v1/appointments",
            headers=headers,
            json={"slot_id": slot_id, "notes": "Reserva temporal"},
        ).json()["appointment"]["id"]

        r_cancel = self.client.delete(f"/api/v1/appointments/{appt_id}", headers=headers)
        self.assertEqual(r_cancel.status_code, 200)
        self.assertEqual(r_cancel.json()["appointment"]["status"], "CANCELLED")

        # La franja vuelve a estar disponible y puede reservarse de nuevo
        r_rebook = self.client.post(
            "/api/v1/appointments",
            headers=headers,
            json={"slot_id": slot_id, "notes": "Nueva reserva tras liberación"},
        )
        self.assertEqual(r_rebook.status_code, 201)

    def test_tf07_admin_creates_slot_and_rejects_duplicate(self) -> None:
        admin_h = self._login_bearer("admin", "AdminTurno#2026")
        payload = {
            "service_name": "Validación de Documentos",
            "slot_date": "2026-12-20",
            "start_time": "15:00",
            "end_time": "15:30",
            "location": "Módulo C - Piso 1",
        }
        r_create = self.client.post("/api/v1/slots", headers=admin_h, json=payload)
        self.assertEqual(r_create.status_code, 201)
        self.assertEqual(r_create.json()["slot"]["status"], "AVAILABLE")

        r_dup = self.client.post("/api/v1/slots", headers=admin_h, json=payload)
        self.assertEqual(r_dup.status_code, 409)

    def test_tf08_admin_metrics_and_appointments_view(self) -> None:
        admin_h = self._login_bearer("admin", "AdminTurno#2026")
        r_metrics = self.client.get("/api/v1/admin/metrics", headers=admin_h)
        self.assertEqual(r_metrics.status_code, 200)
        data = r_metrics.json()
        self.assertGreaterEqual(data["users_total"], 2)
        self.assertGreaterEqual(data["slots_available"], 12)
        self.assertTrue(data["audit_chain_valid"])
        self.assertEqual(data["audit_retention_days"], 90)


if __name__ == "__main__":
    unittest.main()
