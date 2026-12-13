"""Prueba real de carga y concurrencia contra servidor Uvicorn en vivo (L1 y L2)."""

from __future__ import annotations

import asyncio
import json
import os
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ROOT_PMV = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = ROOT_PMV.parent
EVIDENCIAS_DIR = WORKSPACE_ROOT / "evidencias"


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = (len(ordered) - 1) * (pct / 100.0)
    f = int(k)
    c = min(f + 1, len(ordered) - 1)
    if f == c:
        return round(ordered[f], 2)
    return round(ordered[f] + (ordered[c] - ordered[f]) * (k - f), 2)


async def wait_server_ready(base_url: str, timeout_s: float = 15.0) -> None:
    deadline = time.monotonic() + timeout_s
    async with httpx.AsyncClient(timeout=2.0) as client:
        while time.monotonic() < deadline:
            try:
                r = await client.get(f"{base_url}/api/v1/health")
                if r.status_code == 200:
                    return
            except Exception:
                pass
            await asyncio.sleep(0.2)
    raise RuntimeError("El servidor Uvicorn no respondió dentro del tiempo esperado.")


async def run_load_scenarios(base_url: str) -> dict:
    async with httpx.AsyncClient(base_url=base_url, timeout=15.0) as client:
        # 1. Autenticar administrador y preparar entorno de prueba
        r_admin = await client.post(
            "/api/v1/auth/login", json={"username": "admin", "password": "AdminTurno#2026"}
        )
        assert r_admin.status_code == 200
        admin_h = {"Authorization": f"Bearer {r_admin.json()['access_token']}"}

        # Crear 25 usuarios de carga + 30 franjas adicionales
        user_tokens: list[dict[str, str]] = []
        for idx in range(1, 26):
            uname = f"carga.user{idx:02d}"
            pw = f"CargaSegura#{idx:02d}26"
            r_reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "username": uname,
                    "display_name": f"Usuario Carga {idx:02d}",
                    "email": f"carga{idx:02d}@pruebas.edu",
                    "password": pw,
                    "consent_accepted": True,
                },
            )
            assert r_reg.status_code == 201, r_reg.text
            r_log = await client.post("/api/v1/auth/login", json={"username": uname, "password": pw})
            assert r_log.status_code == 200, r_log.text
            user_tokens.append({"Authorization": f"Bearer {r_log.json()['access_token']}"})

        extra_slot_ids: list[int] = []
        for i in range(30):
            hour = 8 + (i // 2)
            minute = "00" if i % 2 == 0 else "30"
            end_h = hour if i % 2 == 0 else hour + 1
            end_m = "30" if i % 2 == 0 else "00"
            r_slot = await client.post(
                "/api/v1/slots",
                headers=admin_h,
                json={
                    "service_name": "Atención Carga",
                    "slot_date": f"2026-12-{20 + (i // 16):02d}",
                    "start_time": f"{hour:02d}:{minute}",
                    "end_time": f"{end_h:02d}:{end_m}",
                    "location": f"Módulo {(i % 3) + 1}",
                },
            )
            assert r_slot.status_code == 201, r_slot.text
            extra_slot_ids.append(int(r_slot.json()["slot"]["id"]))

        # --- ESCENARIO L1: Carga sostenida mixta (25 usuarios concurrentes x 10 solicitudes = 250 req) ---
        l1_latencies_ms: list[float] = []
        l1_status_counts: dict[str, int] = {}

        async def worker_l1(worker_idx: int) -> None:
            headers = user_tokens[worker_idx]
            target_slot = extra_slot_ids[worker_idx]
            endpoints = [
                ("GET", "/api/v1/slots?status=AVAILABLE", None),
                ("GET", "/api/v1/auth/me", None),
                ("GET", "/api/v1/appointments", None),
                ("POST", "/api/v1/appointments", {"slot_id": target_slot, "notes": f"Carga L1 u{worker_idx}"}),
                ("GET", "/api/v1/slots", None),
                ("GET", "/api/v1/appointments", None),
                ("GET", "/api/v1/slots?status=BOOKED", None),
                ("GET", "/api/v1/auth/me", None),
                ("GET", "/api/v1/slots?status=AVAILABLE", None),
                ("GET", "/api/v1/appointments", None),
            ]
            for method, path, payload in endpoints:
                t0 = time.perf_counter()
                if method == "GET":
                    resp = await client.get(path, headers=headers)
                else:
                    resp = await client.post(path, headers=headers, json=payload)
                dt = (time.perf_counter() - t0) * 1000.0
                l1_latencies_ms.append(dt)
                code_s = str(resp.status_code)
                l1_status_counts[code_s] = l1_status_counts.get(code_s, 0) + 1

        t_l1_start = time.perf_counter()
        await asyncio.gather(*(worker_l1(i) for i in range(25)))
        t_l1_total = time.perf_counter() - t_l1_start

        l1_errors_5xx = sum(v for k, v in l1_status_counts.items() if k.startswith("5"))
        l1_summary = {
            "scenario": "L1 - Carga mixta sostenida (25 usuarios concurrentes x 10 solicitudes)",
            "total_requests": len(l1_latencies_ms),
            "concurrent_users": 25,
            "duration_seconds": round(t_l1_total, 3),
            "throughput_req_per_sec": round(len(l1_latencies_ms) / t_l1_total, 2),
            "status_distribution": l1_status_counts,
            "http_5xx_errors": l1_errors_5xx,
            "error_rate_5xx_percent": round((l1_errors_5xx / len(l1_latencies_ms)) * 100.0, 2),
            "latency_ms": {
                "min": round(min(l1_latencies_ms), 2),
                "mean": round(statistics.mean(l1_latencies_ms), 2),
                "p50": percentile(l1_latencies_ms, 50),
                "p95": percentile(l1_latencies_ms, 95),
                "p99": percentile(l1_latencies_ms, 99),
                "max": round(max(l1_latencies_ms), 2),
            },
        }

        # --- ESCENARIO L2: Contención crítica anti-colisión (5 rondas x 20 usuarios compitiendo por 1 turno) ---
        contention_slots = extra_slot_ids[25:30]
        l2_latencies_ms: list[float] = []
        rounds_detail = []
        total_201 = 0
        total_409 = 0
        total_other = 0

        for round_idx, slot_id in enumerate(contention_slots, start=1):
            async def contend_book(user_idx: int) -> tuple[int, float]:
                t0 = time.perf_counter()
                resp = await client.post(
                    "/api/v1/appointments",
                    headers=user_tokens[user_idx],
                    json={"slot_id": slot_id, "notes": f"Carrera R{round_idx} U{user_idx}"},
                )
                return resp.status_code, (time.perf_counter() - t0) * 1000.0

            results = await asyncio.gather(*(contend_book(i) for i in range(20)))
            codes = [c for c, _ in results]
            lats = [lat for _, lat in results]
            l2_latencies_ms.extend(lats)

            c201 = codes.count(201)
            c409 = codes.count(409)
            c_other = len(codes) - c201 - c409
            total_201 += c201
            total_409 += c409
            total_other += c_other
            rounds_detail.append(
                {
                    "round": round_idx,
                    "slot_id": slot_id,
                    "concurrent_competitors": 20,
                    "booked_201": c201,
                    "conflict_409": c409,
                    "other_status": c_other,
                    "overbooking_detected": c201 != 1,
                    "p95_ms": percentile(lats, 95),
                }
            )

        # Verificar integridad final de la cadena SHA-256 tras toda la carga concurrente
        audit_verify = (await client.get("/api/v1/audit/verify", headers=admin_h)).json()
        metrics_final = (await client.get("/api/v1/admin/metrics", headers=admin_h)).json()

        l2_summary = {
            "scenario": "L2 - Carrera crítica anti-colisión (5 rondas x 20 usuarios simultáneos por 1 franja)",
            "total_attempts": len(l2_latencies_ms),
            "rounds": len(contention_slots),
            "expected_bookings": len(contention_slots),
            "actual_bookings_201": total_201,
            "controlled_conflicts_409": total_409,
            "unexpected_errors": total_other,
            "overbookings": max(0, total_201 - len(contention_slots)),
            "acid_collision_control_passed": (
                total_201 == len(contention_slots) and total_other == 0
            ),
            "latency_ms": {
                "min": round(min(l2_latencies_ms), 2),
                "mean": round(statistics.mean(l2_latencies_ms), 2),
                "p50": percentile(l2_latencies_ms, 50),
                "p95": percentile(l2_latencies_ms, 95),
                "p99": percentile(l2_latencies_ms, 99),
                "max": round(max(l2_latencies_ms), 2),
            },
            "rounds_detail": rounds_detail,
        }

        return {
            "executed_at_utc": datetime.now(timezone.utc).isoformat(),
            "environment": {
                "server": "Uvicorn ASGI (1 worker, localhost)",
                "database": "SQLite 3 (WAL mode, busy_timeout=10000ms, partial unique index)",
                "python_version": sys.version.split()[0],
            },
            "scenario_l1_mixed_load": l1_summary,
            "scenario_l2_race_contention": l2_summary,
            "post_load_audit_integrity": audit_verify,
            "post_load_metrics": metrics_final,
        }


def main() -> int:
    EVIDENCIAS_DIR.mkdir(parents=True, exist_ok=True)
    port = find_free_port()
    base_url = f"http://127.0.0.1:{port}"

    with tempfile.TemporaryDirectory() as tmp_dir:
        db_file = Path(tmp_dir) / "load_test.db"
        env = os.environ.copy()
        env["TURNOSEGURO_DB_PATH"] = str(db_file)
        env["TURNOSEGURO_RATE_LIMIT_RPM"] = "10000"
        env["TURNOSEGURO_SECRET_KEY"] = "load-test-secret-key-with-sufficient-length-32-chars-ok"

        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--log-level",
                "warning",
            ],
            cwd=str(ROOT_PMV),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            asyncio.run(wait_server_ready(base_url))
            report = asyncio.run(run_load_scenarios(base_url))
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()

    (EVIDENCIAS_DIR / "reporte_pruebas_carga.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    l1 = report["scenario_l1_mixed_load"]
    l2 = report["scenario_l2_race_contention"]
    aud = report["post_load_audit_integrity"]
    summary_lines = [
        "=== REPORTE DE PRUEBAS DE CARGA Y CONCURRENCIA (EJECUCIÓN REAL) ===",
        f"Fecha ejecución (UTC): {report['executed_at_utc']}",
        f"Entorno: {report['environment']['server']} | {report['environment']['database']}",
        "",
        f"[L1] {l1['scenario']}",
        f"  Solicitudes totales: {l1['total_requests']} en {l1['duration_seconds']} s ({l1['throughput_req_per_sec']} req/s)",
        f"  Distribución HTTP: {l1['status_distribution']} | Errores 5xx: {l1['http_5xx_errors']} ({l1['error_rate_5xx_percent']}%)",
        f"  Latencia (ms): min={l1['latency_ms']['min']} | media={l1['latency_ms']['mean']} | p50={l1['latency_ms']['p50']} | p95={l1['latency_ms']['p95']} | p99={l1['latency_ms']['p99']} | max={l1['latency_ms']['max']}",
        "",
        f"[L2] {l2['scenario']}",
        f"  Intentos concurrentes: {l2['total_attempts']} ({l2['rounds']} rondas x 20 usuarios)",
        f"  Reservas confirmadas (201): {l2['actual_bookings_201']} (esperadas: {l2['expected_bookings']})",
        f"  Conflictos controlados (409): {l2['controlled_conflicts_409']} | Errores inesperados: {l2['unexpected_errors']} | Sobreasignaciones: {l2['overbookings']}",
        f"  Control ACID anti-colisión: {'APROBADO' if l2['acid_collision_control_passed'] else 'FALLIDO'}",
        f"  Latencia contención (ms): p50={l2['latency_ms']['p50']} | p95={l2['latency_ms']['p95']} | p99={l2['latency_ms']['p99']} | max={l2['latency_ms']['max']}",
        "",
        f"[AUDITORÍA POST-CARGA] Cadena SHA-256 íntegra: {aud['valid']} | Total eventos auditados: {aud['total_entries']}",
    ]
    txt = "\n".join(summary_lines) + "\n"
    (EVIDENCIAS_DIR / "reporte_pruebas_carga.txt").write_text(txt, encoding="utf-8")
    print(txt)
    return 0 if (l1["http_5xx_errors"] == 0 and l2["acid_collision_control_passed"] and aud["valid"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
