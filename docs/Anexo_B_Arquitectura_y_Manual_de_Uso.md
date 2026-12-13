# Anexo B. Arquitectura, Contraste de Alternativas, Gobierno de Datos y Manual Breve de Uso

---

## B.1 Contraste de alternativas tecnológicas y arquitectónicas

Con el fin de sustentar las decisiones de ingeniería del nivel Profesional (contraste de alternativas, criterio disciplinar y proyección de sostenibilidad), se evaluaron tres dimensiones clave antes de construir el PMV:

### 1. Stack de backend y API
| Criterio | FastAPI + Uvicorn (Python 3.12) — **Elegida** | Express.js (Node.js) | Django + DRF (Python) |
|---|---|---|---|
| **Validación tipada y contratos** | Nativa con Pydantic v2 + OpenAPI automático (`/docs`). | Requiere librerías externas (Zod/Joi) y configuración manual de Swagger. | Robusta con serializers, pero mayor sobrecarga de *boilerplate* para un PMV acotado. |
| **Rendimiento ASGI y pruebas** | Alta concurrencia ASGI, pruebas integradas con `TestClient`/`httpx` y biblioteca estándar criptográfica (`hashlib.scrypt`, `hmac`, `sqlite3`). | Alto rendimiento I/O; ecosistema fragmentado para SQLite nativo en Windows (compilación C++). | Sólido pero orientado a monolitos grandes; innecesario para validar 1 flujo central. |
| **Mantenibilidad y curva de auditoría** | Código conciso, modular y altamente auditable (< 900 líneas de lógica de negocio). | Alta flexibilidad, menor estandarización estructural por defecto. | Excelente estructura, pero exceso de componentes fuera de alcance del PMV. |

### 2. Motor de persistencia y control de concurrencia
| Criterio | SQLite 3 (WAL + índice único parcial) — **Elegida para PMV v1.0** | PostgreSQL 16 — **Proyectada para v2.0** | MongoDB (NoSQL) |
|---|---|---|---|
| **Atomicidad ACID anti-colisión** | Completa en un solo nodo (`BEGIN IMMEDIATE` + índice único parcial). | Completa y escalable multinodo (`SELECT ... FOR UPDATE`, MVCC sin bloqueo global). | Requiere *replica set* para transacciones multidocumento; complejidad innecesaria. |
| **Reproducibilidad de entrega académica** | Cero instalación externa; funciona inmediatamente en Windows/Linux/macOS. | Requiere servidor de BD o Docker configurado por el evaluador. | Requiere servicio externo y gestión adicional de esquemas. |
| **Techo de escalabilidad** | Óptimo para pilotos y hasta decenas de escrituras concurrentes (~150+ req/s mixtos). | Escala a miles de usuarios concurrentes y alta disponibilidad. | Fuerte en documentos no estructurados; menos idóneo para integridad referencial estricta. |

### 3. Mecanismo de autenticación y auditoría
- **Autenticación elegida:** Contraseñas con `scrypt` (N=16384, r=8, p=1, sal de 16 bytes por usuario) y tokens compactos firmados con HMAC-SHA256 transmitidos mediante cookie `HttpOnly; SameSite=Lax` (más defensa en profundidad con encabezado `X-Requested-With: TurnoSeguroUI` para mutaciones) y soporte `Bearer` para clientes API/pruebas.
- **Auditoría elegida:** Tabla append-only `audit_logs` con encadenamiento criptográfico `entry_hash = SHA-256(timestamp | actor | action | resource | outcome | ip | metadata_json | prev_hash)` dentro de la misma transacción ACID de negocio. Frente a archivos de texto planos (`.log`), este diseño impide alteraciones silenciosas y permite verificación automática determinística (`/api/v1/audit/verify`).

---

## B.2 Arquitectura de capas y componentes del PMV

```mermaid
flowchart LR
    U["Navegador Web (UI WCAG 2.1 AA)"] -->|"HTTPS/HTTP + Cookie HttpOnly + X-Requested-With"| MW["FastAPI + Security Middleware (CSP, Rate Limit, Headers, Latencia)"]
    API["Clientes API / Pruebas (Bearer Token)"] --> MW
    MW --> R["Capa REST (/api/v1/*) + Validacion Pydantic"]
    R --> S["Capa de Servicios (TurnoSeguroService: Auth, Slots, Reservas, RBAC)"]
    S --> SEC["Modulo de Seguridad (scrypt, HMAC-SHA256, Sanitizacion, PII Mask)"]
    S --> AUD["Modulo de Auditoria (Hash-Chain SHA-256 + Verificador)"]
    S --> DB[("SQLite 3 WAL: users, slots, appointments, audit_logs")]
    AUD --> DB
```

### Mapa de módulos fuente (`pmv_turnos/app/`)
| Archivo | Responsabilidad principal |
|---|---|
| `app/config.py` | Carga segura de parámetros mediante variables de entorno (`TURNOSEGURO_*`), generación CSPRNG de clave efímera local. |
| `app/database.py` | Inicialización de esquema relacional, activación de `WAL`, `foreign_keys`, `busy_timeout`, índice único parcial `idx_unique_active_slot` y datos semilla de demostración. |
| `app/security.py` | Validación de entradas y política de contraseña, hashing `scrypt`, enmascaramiento/huella HMAC de correo, gestor de tokens HMAC-SHA256 con revocación y limitador de tasa por ventana deslizante. |
| `app/audit.py` | Depuración de metadatos sensibles (`[REDACTED]`), registro encadenado SHA-256 y rutina de verificación integral `verify_audit_chain()`. |
| `app/services.py` | Lógica de dominio: registro con consentimiento, login con bloqueo por fuerza bruta, reserva atómica anti-colisión, cancelación anti-IDOR, gestión de franjas y métricas operativas. |
| `app/main.py` | Aplicación FastAPI, dependencias de autenticación/RBAC/anti-CSRF, middleware de encabezados OWASP y servicio de interfaz estática. |
| `app/static/` | Interfaz `index.html`, `styles.css` y `app.js` con cumplimiento estructural WCAG 2.1 AA, cero scripts/estilos inline (CSP estricta) y renderizado seguro sin `innerHTML`. |

---

## B.3 Gobierno de datos y privacidad por diseño

1. **Minimización de datos personales (PII):** El sistema solicita únicamente nombre de usuario, nombre visible y correo electrónico. En la tabla `users` no se persiste el correo en texto plano: se almacena una representación enmascarada (`us****@dominio`) para visualización y una huella determinística HMAC-SHA256 (`email_hash`) para garantizar unicidad.
2. **Base de legitimación / consentimiento:** El registro exige aceptación explícita (`consent_accepted = true`) antes de crear la cuenta; sin consentimiento el servidor rechaza la solicitud (HTTP 400).
3. **Control de retención:** La configuración define una política de retención de registros de auditoría (`TURNOSEGURO_AUDIT_RETENTION_DAYS=90`), visible en el panel de métricas administrativas y preparada para purga/archivado programado en v1.1.
4. **Higiene de logs:** La función `scrub_metadata()` sustituye automáticamente por `[REDACTED]` cualquier campo denominado `password`, `password_hash`, `token`, `secret`, `email` o `authorization`.
5. **Trazabilidad e integridad:** Cada operación relevante (registro, login exitoso/fallido, bloqueo, reserva, conflicto, cancelación, intento IDOR o acceso admin denegado) queda vinculada criptográficamente en `audit_logs`.

---

## B.4 Instrucciones de instalación, ejecución y manual breve de uso

### Requisitos previos
- Python **3.10 o superior** (verificado en Python 3.12.5 sobre Windows).
- Dependencias listadas en `pmv_turnos/requirements.txt` (`fastapi`, `uvicorn`, `pydantic`, `httpx`).

### Instalación y arranque local
Desde la raíz del repositorio (`c:\Users\viviana\Desktop\proyectofinal`):

```powershell
# 1. (Opcional si aún no están instaladas) Instalar dependencias
pip install -r pmv_turnos\requirements.txt

# 2. Iniciar el servidor web en http://127.0.0.1:8000
python pmv_turnos\run.py --host 127.0.0.1 --port 8000
```

- **Interfaz Web accesible:** `http://127.0.0.1:8000/`
- **Documentación interactiva OpenAPI (Swagger):** `http://127.0.0.1:8000/docs`
- **Verificación de salud:** `http://127.0.0.1:8000/api/v1/health`

### Credenciales de demostración local (creadas automáticamente solo en BD nueva)
> **Advertencia de seguridad:** Estas credenciales aplican únicamente al modo local de demostración (`TURNOSEGURO_SEED_DEMO=true`). En despliegues productivos debe desactivarse el *seed* (`TURNOSEGURO_SEED_DEMO=false`), inyectar `TURNOSEGURO_SECRET_KEY` desde un gestor de secretos y habilitar HTTPS con `TURNOSEGURO_COOKIE_SECURE=true`.

- **Usuario estándar:** `usuario.demo` / `TurnoDemo#2026`
- **Administrador:** `admin` / `AdminTurno#2026`

### Flujo de uso paso a paso (Manual breve)
1. **Acceso o registro:** En la pantalla inicial, inicie sesión con una cuenta de demostración o abra la pestaña **Crear cuenta** (aceptando el aviso de tratamiento mínimo de datos y definiendo una contraseña segura de al menos 10 caracteres con mayúscula, minúscula, dígito y símbolo).
2. **Consulta y reserva de turno:** En **Franjas de atención**, filtre por estado (`Disponibles`), ingrese una observación opcional y haga clic en **Reservar**. El sistema ejecuta una reserva atómica y muestra un código de confirmación único (`TS-XXXXXXXX`).
3. **Consulta y cancelación:** En **Mis turnos asignados**, revise sus citas confirmadas. Al hacer clic en **Cancelar**, el estado cambia a `Cancelado` y la franja queda inmediatamente `Disponible` para otros usuarios.
4. **Administración y auditoría (rol `admin`):** Ingresando con `admin`, el panel inferior permite crear nuevas franjas, consultar indicadores operativos, revisar los últimos eventos de auditoría y pulsar **Verificar cadena SHA-256** para confirmar criptográficamente que ningún registro fue manipulado.

### Ejecución de pruebas automatizadas y de carga
```powershell
# Batería funcional, seguridad OWASP, accesibilidad y cobertura real
python pmv_turnos\tests\run_all_tests.py

# Prueba real de carga sostenida (L1) y contención crítica anti-colisión (L2)
python pmv_turnos\tests\load_test.py
```

---

## B.5 Supuestos y restricciones explícitas del PMV v1.0

- **Supuesto 1:** Cada franja (`slot`) tiene capacidad de 1 turno individual por horario y ubicación.
- **Supuesto 2:** En entorno local de demostración la comunicación corre sobre `http://127.0.0.1`; en producción el terminador TLS (Nginx/Caddy/ALB) garantiza HTTPS obligatorio y HSTS.
- **Restricción 1:** El despligue v1.0 opera en un solo proceso/nodo (`1 worker`), ya que la revocación de tokens y el limitador de tasa residen en memoria local (`INC-002`).
- **Restricción 2:** El PMV no envía correos ni SMS externos y no integra proveedores corporativos SSO/OAuth2 (excluidos explícitamente del alcance mínimo).
