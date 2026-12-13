"""Aplicación FastAPI principal del PMV TurnoSeguro."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.audit import append_audit_event
from app.config import Settings, load_settings
from app.database import db_session, init_db, seed_demo_records
from app.security import (
    SlidingWindowRateLimiter,
    TokenManager,
    hash_email,
    hash_password,
    mask_email,
)
from app.services import DomainError, TurnoSeguroService

STATIC_DIR = Path(__file__).resolve().parent / "static"
COOKIE_NAME = "turnoseguro_session"


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=4, max_length=32)
    display_name: str = Field(..., min_length=3, max_length=80)
    email: str = Field(..., min_length=5, max_length=120)
    password: str = Field(..., min_length=10, max_length=128)
    consent_accepted: bool = Field(default=False)


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class BookSlotRequest(BaseModel):
    slot_id: int = Field(..., ge=1)
    notes: str = Field(default="", max_length=240)


class CreateSlotRequest(BaseModel):
    service_name: str = Field(..., min_length=3, max_length=100)
    slot_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    start_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    end_time: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    location: str = Field(..., min_length=3, max_length=100)


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    settings = custom_settings or load_settings()
    init_db(settings.db_path)
    if settings.seed_demo_data:
        seed_demo_records(settings.db_path, hash_password, mask_email, hash_email)

    token_manager = TokenManager(settings.secret_key, settings.token_ttl_seconds)
    rate_limiter = SlidingWindowRateLimiter(settings.rate_limit_rpm)
    service = TurnoSeguroService(settings, token_manager)

    app = FastAPI(
        title="TurnoSeguro PMV - API de Asignación Segura de Turnos",
        version=settings.version,
        description=(
            "Producto Mínimo Viable (Nivel Profesional - Ingeniería de Software): "
            "asignación atómica de turnos con autenticación segura, control de acceso "
            "por roles (RBAC) y bitácora de auditoría con integridad SHA-256."
        ),
    )

    app.state.settings = settings
    app.state.service = service
    app.state.token_manager = token_manager
    app.state.rate_limiter = rate_limiter

    def _client_ip(request: Request) -> str:
        return request.client.host if request.client else "127.0.0.1"

    def _extract_token(request: Request) -> str | None:
        auth_header = request.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            return auth_header[7:].strip()
        cookie_token = request.cookies.get(COOKIE_NAME)
        return cookie_token.strip() if cookie_token else None

    def get_current_actor(request: Request) -> dict[str, Any]:
        token = _extract_token(request)
        if not token:
            raise HTTPException(status_code=401, detail="Autenticación requerida.")
        payload = token_manager.verify_token(token)
        if not payload:
            raise HTTPException(status_code=401, detail="Sesión inválida o expirada.")
        # Mitigación CSRF para solicitudes mutadoras autenticadas por cookie
        if (
            request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and not request.headers.get("authorization")
            and request.headers.get("x-requested-with") != "TurnoSeguroUI"
        ):
            raise HTTPException(
                status_code=403,
                detail="Encabezado de verificación anti-CSRF requerido.",
            )
        return payload

    def require_admin(request: Request, actor: dict[str, Any] = Depends(get_current_actor)) -> dict[str, Any]:
        if actor.get("role") != "admin":
            with db_session(settings.db_path) as conn:
                append_audit_event(
                    conn,
                    actor_user_id=int(actor["sub"]),
                    actor_username=str(actor["username"]),
                    action="ADMIN_ACCESS_ATTEMPT",
                    resource_type="endpoint",
                    resource_id=request.url.path,
                    outcome="DENIED",
                    ip_address=_client_ip(request),
                    metadata={"role": actor.get("role")},
                )
            raise HTTPException(status_code=403, detail="Acceso restringido a administradores.")
        return actor

    @app.middleware("http")
    async def security_and_metrics_middleware(request: Request, call_next):
        start = time.perf_counter()
        client_ip = _client_ip(request)
        if request.url.path.startswith("/api/") and not rate_limiter.allow(client_ip):
            return JSONResponse(
                status_code=429,
                content={
                    "error": "RATE_LIMIT_EXCEEDED",
                    "detail": "Demasiadas solicitudes. Intente nuevamente en un minuto.",
                },
            )

        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000.0

        # Encabezados de seguridad alineados con OWASP Secure Headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'self'"
        )
        response.headers["X-Response-Time-Ms"] = f"{elapsed_ms:.2f}"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(DomainError)
    async def domain_error_handler(_request: Request, exc: DomainError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": exc.code, "detail": exc.message},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, _exc: Exception):
        return JSONResponse(
            status_code=500,
            content={
                "error": "INTERNAL_ERROR",
                "detail": "Error interno controlado. Consulte el registro del servidor.",
            },
        )

    # --- Endpoints públicos ---
    @app.get("/api/v1/health")
    def health():
        return {"status": "ok", "service": settings.app_name, "version": settings.version}

    @app.post("/api/v1/auth/register", status_code=201)
    def register(body: RegisterRequest, request: Request):
        user = service.register_user(
            username=body.username,
            display_name=body.display_name,
            email=body.email,
            password=body.password,
            consent_accepted=body.consent_accepted,
            ip_address=_client_ip(request),
        )
        return {"message": "Usuario registrado correctamente.", "user": user}

    @app.post("/api/v1/auth/login")
    def login(body: LoginRequest, request: Request, response: Response):
        user, token = service.authenticate_user(
            username=body.username,
            password=body.password,
            ip_address=_client_ip(request),
        )
        response.set_cookie(
            key=COOKIE_NAME,
            value=token,
            httponly=True,
            samesite="lax",
            secure=settings.cookie_secure,
            max_age=settings.token_ttl_seconds,
            path="/",
        )
        return {"message": "Autenticación exitosa.", "user": user, "access_token": token}

    @app.post("/api/v1/auth/logout")
    def logout(request: Request, response: Response, actor: dict[str, Any] = Depends(get_current_actor)):
        token = _extract_token(request) or ""
        service.record_logout(actor=actor, token=token, ip_address=_client_ip(request))
        response.delete_cookie(key=COOKIE_NAME, path="/")
        return {"message": "Sesión cerrada correctamente."}

    @app.get("/api/v1/auth/me")
    def me(actor: dict[str, Any] = Depends(get_current_actor)):
        return {"user": service.get_user_profile(int(actor["sub"]))}

    # --- Endpoints de turnos y reservas ---
    @app.get("/api/v1/slots")
    def list_slots(
        status: str | None = None,
        service_name: str | None = None,
        _actor: dict[str, Any] = Depends(get_current_actor),
    ):
        slots = service.list_slots(status=status, service_name=service_name)
        return {"slots": slots, "count": len(slots)}

    @app.post("/api/v1/slots", status_code=201)
    def create_slot(
        body: CreateSlotRequest,
        request: Request,
        actor: dict[str, Any] = Depends(require_admin),
    ):
        slot = service.create_slot(
            actor=actor,
            service_name=body.service_name,
            slot_date=body.slot_date,
            start_time=body.start_time,
            end_time=body.end_time,
            location=body.location,
            ip_address=_client_ip(request),
        )
        return {"message": "Franja creada correctamente.", "slot": slot}

    @app.post("/api/v1/appointments", status_code=201)
    def book_appointment(
        body: BookSlotRequest,
        request: Request,
        actor: dict[str, Any] = Depends(get_current_actor),
    ):
        appt = service.book_slot_atomic(
            actor=actor,
            slot_id=body.slot_id,
            notes=body.notes,
            ip_address=_client_ip(request),
        )
        return {"message": "Turno asignado correctamente.", "appointment": appt}

    @app.get("/api/v1/appointments")
    def list_appointments(
        all_records: bool = False,
        actor: dict[str, Any] = Depends(get_current_actor),
    ):
        if all_records and actor.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Solo administradores pueden ver todas las reservas.")
        appts = service.list_appointments(actor=actor, all_records=all_records)
        return {"appointments": appts, "count": len(appts)}

    @app.delete("/api/v1/appointments/{appointment_id}")
    def cancel_appointment(
        appointment_id: int,
        request: Request,
        actor: dict[str, Any] = Depends(get_current_actor),
    ):
        result = service.cancel_appointment(
            actor=actor,
            appointment_id=appointment_id,
            ip_address=_client_ip(request),
        )
        return {"message": "Reserva cancelada y turno liberado.", "appointment": result}

    # --- Endpoints administrativos de auditoría y métricas ---
    @app.get("/api/v1/audit/logs")
    def audit_logs(limit: int = 100, _actor: dict[str, Any] = Depends(require_admin)):
        logs = service.list_audit_logs(limit=limit)
        return {"logs": logs, "count": len(logs)}

    @app.get("/api/v1/audit/verify")
    def audit_verify(_actor: dict[str, Any] = Depends(require_admin)):
        return service.verify_audit_integrity()

    @app.get("/api/v1/admin/metrics")
    def admin_metrics(_actor: dict[str, Any] = Depends(require_admin)):
        return service.get_summary_metrics()

    # --- Interfaz Web accesible ---
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    def root_index():
        return FileResponse(str(STATIC_DIR / "index.html"))

    return app


app = create_app()
