"""Controles de seguridad básica: scrypt, tokens HMAC-SHA256, rate limiting y privacidad."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from typing import Any

USERNAME_RE = re.compile(r"^[a-zA-Z0-9._-]{4,32}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32


def sanitize_text(value: str, max_len: int = 240) -> str:
    """Elimina caracteres de control y recorta espacios excesivos."""
    cleaned = CONTROL_CHARS_RE.sub("", value or "").strip()
    return cleaned[:max_len]


def validate_username(username: str) -> str:
    cleaned = (username or "").strip().lower()
    if not USERNAME_RE.match(cleaned):
        raise ValueError(
            "El usuario debe tener entre 4 y 32 caracteres alfanuméricos (., _, - permitidos)."
        )
    return cleaned


def validate_email(email: str) -> str:
    cleaned = (email or "").strip().lower()
    if len(cleaned) > 120 or not EMAIL_RE.match(cleaned):
        raise ValueError("El correo electrónico no tiene un formato válido.")
    return cleaned


def validate_password_strength(password: str) -> None:
    """Política alineada con OWASP ASVS / NIST SP 800-63B (mínimo 10 caracteres + complejidad)."""
    if not password or len(password) < 10 or len(password) > 128:
        raise ValueError("La contraseña debe tener entre 10 y 128 caracteres.")
    checks = [
        any(c.islower() for c in password),
        any(c.isupper() for c in password),
        any(c.isdigit() for c in password),
        any(not c.isalnum() for c in password),
    ]
    if not all(checks):
        raise ValueError(
            "La contraseña debe incluir mayúscula, minúscula, número y carácter especial."
        )


def hash_password(password: str) -> str:
    """Genera hash scrypt con sal criptográfica de 16 bytes."""
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=SCRYPT_DKLEN,
    )
    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verifica contraseña en tiempo constante evitando ataques de temporización."""
    try:
        algo, n_s, r_s, p_s, salt_hex, hash_hex = stored_hash.split("$")
        if algo != "scrypt":
            return False
        derived = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=int(n_s),
            r=int(r_s),
            p=int(p_s),
            dklen=len(bytes.fromhex(hash_hex)),
        )
        return hmac.compare_digest(derived.hex(), hash_hex)
    except Exception:
        return False


def mask_email(email: str) -> str:
    """Minimización de PII para almacenamiento visible en interfaz (privacidad por diseño)."""
    local, _, domain = email.strip().lower().partition("@")
    if len(local) <= 2:
        masked_local = local[0] + "*"
    else:
        masked_local = local[:2] + ("*" * max(2, len(local) - 2))
    return f"{masked_local}@{domain}"


def hash_email(email: str, pepper: str = "turnoseguro-email-v1") -> str:
    """Huella determinística SHA-256 para unicidad sin almacenar el correo en texto plano."""
    normalized = email.strip().lower().encode("utf-8")
    return hmac.new(pepper.encode("utf-8"), normalized, hashlib.sha256).hexdigest()


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


class TokenManager:
    """Emisión, validación y revocación de tokens de sesión firmados con HMAC-SHA256."""

    def __init__(self, secret_key: str, ttl_seconds: int = 3600) -> None:
        self._secret = secret_key.encode("utf-8")
        self._ttl = ttl_seconds
        self._revoked_jtis: dict[str, float] = {}
        self._lock = threading.Lock()

    def create_token(self, user_id: int, username: str, role: str) -> str:
        now = int(time.time())
        header = {"alg": "HS256", "typ": "JWT"}
        payload = {
            "sub": user_id,
            "username": username,
            "role": role,
            "iat": now,
            "exp": now + self._ttl,
            "jti": secrets.token_hex(12),
        }
        h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
        p_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        signing_input = f"{h_b64}.{p_b64}".encode("ascii")
        sig = hmac.new(self._secret, signing_input, hashlib.sha256).digest()
        return f"{h_b64}.{p_b64}.{_b64url_encode(sig)}"

    def verify_token(self, token: str) -> dict[str, Any] | None:
        try:
            parts = token.split(".")
            if len(parts) != 3:
                return None
            h_b64, p_b64, s_b64 = parts
            signing_input = f"{h_b64}.{p_b64}".encode("ascii")
            expected_sig = hmac.new(self._secret, signing_input, hashlib.sha256).digest()
            provided_sig = _b64url_decode(s_b64)
            if not hmac.compare_digest(expected_sig, provided_sig):
                return None
            payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
            now = int(time.time())
            if int(payload.get("exp", 0)) < now:
                return None
            jti = str(payload.get("jti", ""))
            with self._lock:
                self._purge_expired_revocations(now)
                if jti in self._revoked_jtis:
                    return None
            return payload
        except Exception:
            return None

    def revoke_token(self, token: str) -> None:
        payload = self.verify_token(token)
        if not payload:
            return
        jti = str(payload.get("jti", ""))
        exp = float(payload.get("exp", time.time() + self._ttl))
        with self._lock:
            self._revoked_jtis[jti] = exp

    def _purge_expired_revocations(self, now: int) -> None:
        expired = [k for k, exp in self._revoked_jtis.items() if exp < now]
        for k in expired:
            self._revoked_jtis.pop(k, None)


class SlidingWindowRateLimiter:
    """Limitador de tasa por IP en ventana deslizante de 60 segundos."""

    def __init__(self, max_requests_per_minute: int = 300) -> None:
        self.max_rpm = max_requests_per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        if self.max_rpm <= 0:
            return True
        now = time.monotonic()
        cutoff = now - 60.0
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_rpm:
                return False
            bucket.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
