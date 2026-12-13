# Anexo C. Protocolo de Validación, Casos de Prueba Fechados e Instrumentos de Campo

**Fecha del protocolo:** 2026-12-12  
**Versión del artefacto evaluado:** TurnoSeguro PMV v1.0.0  
**Principio metodológico y ético:** Este protocolo separa estrictamente la **Fase A (Validación técnica automatizada — ejecutada y verificada)** de la **Fase B (Validación con usuarios humanos — protocolizada y lista para aplicación en campo, sin resultados fabricados)**.

---

## C.1 Fase A — Matriz de casos de prueba técnicos fechados (Ejecutados el 2026-12-13)

### 1. Pruebas funcionales extremo a extremo (`pmv_turnos/tests/test_functional.py`)
| Caso | Fecha ejecución | Objetivo verificable | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|---|---|
| **TF-01** | 2026-12-13 | Disponibilidad de `/api/v1/health` e interfaz `/` | HTTP 200 y carga del documento HTML de TurnoSeguro | HTTP 200 en ambos endpoints (656,16 ms) | **PASS** |
| **TF-02** | 2026-12-13 | Registro válido con minimización de PII y rechazo de duplicado | HTTP 201, correo enmascarado (`*`), HTTP 409 en duplicado | Cumplido exactamente (787,10 ms) | **PASS** |
| **TF-03** | 2026-12-13 | Rechazo de registro sin consentimiento y contraseña débil | HTTP 400 (sin consentimiento) y HTTP 422 (clave débil) | Cumplido exactamente (491,21 ms) | **PASS** |
| **TF-04** | 2026-12-13 | Login, perfil `/me`, logout y revocación inmediata de token | HTTP 200 en flujo y HTTP 401 al reusar token revocado | Cumplido exactamente (1003,72 ms) | **PASS** |
| **TF-05** | 2026-12-13 | Reserva atómica de franja y bloqueo de doble reserva | HTTP 201 con código `TS-*` y HTTP 409 en segundo intento | Cumplido exactamente (974,34 ms) | **PASS** |
| **TF-06** | 2026-12-13 | Cancelación de reserva y reapertura inmediata de la franja | HTTP 200 (`CANCELLED`) y nueva reserva exitosa HTTP 201 | Cumplido exactamente (2243,13 ms) | **PASS** |
| **TF-07** | 2026-12-13 | Creación de franja por administrador y rechazo de duplicado | HTTP 201 y HTTP 409 ante franja idéntica | Cumplido exactamente (999,01 ms) | **PASS** |
| **TF-08** | 2026-12-13 | Consulta administrativa de métricas e integridad de auditoría | HTTP 200 con conteos coherentes y `audit_chain_valid=true` | Cumplido exactamente (776,11 ms) | **PASS** |

### 2. Pruebas proporcionales de seguridad OWASP y auditoría (`pmv_turnos/tests/test_security_audit.py`)
| Caso | Fecha ejecución | Amenaza / Control OWASP evaluado | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|---|---|
| **TS-01** | 2026-12-13 | Acceso anónimo a rutas protegidas (A01 Broken Access Control) | HTTP 401 en todas las rutas protegidas | HTTP 401 en 4/4 rutas (802,02 ms) | **PASS** |
| **TS-02** | 2026-12-13 | Ataque de fuerza bruta en login (A07 Auth Failures) | Bloqueo temporal HTTP 423 al 5.º intento fallido | HTTP 423 activado e inmune a login mientras bloqueado (1400,45 ms) | **PASS** |
| **TS-03** | 2026-12-13 | Escalamiento horizontal/vertical de privilegios (RBAC) | HTTP 403 a usuario estándar en 5 rutas admin + log `DENIED` | 5/5 bloqueados con registro de auditoría (1265,54 ms) | **PASS** |
| **TS-04** | 2026-12-13 | IDOR: cancelación de turno ajeno (A01) | HTTP 403 + evento `idor_ownership_violation` en auditoría | Bloqueado HTTP 403 y auditado (1612,12 ms) | **PASS** |
| **TS-05** | 2026-12-13 | Mutación por cookie sin encabezado anti-CSRF | HTTP 403 sin `X-Requested-With`; HTTP 201 con encabezado | Cumplido exactamente (920,99 ms) | **PASS** |
| **TS-06** | 2026-12-13 | SQL Injection en login y filtro de servicio (A03 Injection) | Login rechazado (401), tabla `slots` intacta (consultas parametrizadas) | Neutralizado sin pérdida de datos (743,88 ms) | **PASS** |
| **TS-07** | 2026-12-13 | Encabezados OWASP y almacenamiento `scrypt` (A02/A05) | CSP, `X-Frame-Options: DENY`, `nosniff`, `no-store` y hash `scrypt$` | Todos los encabezados y hashes verificados (428,69 ms) | **PASS** |
| **TS-08** | 2026-12-13 | Abuso por ráfaga de peticiones (*Rate Limiting*) | HTTP 429 al exceder umbral configurado | HTTP 429 desde la solicitud 6 con límite 5 rpm (1283,71 ms) | **PASS** |
| **TS-09** | 2026-12-13 | Integridad SHA-256 y detección de alteración directa en SQLite | `valid=True` normal; `valid=False` y `broken_at_id=1` tras `UPDATE` directo | Alteración detectada exactamente en registro #1 (1176,55 ms) | **PASS** |
| **TS-10** | 2026-12-13 | Privacidad por diseño en metadatos de auditoría | Redacción `[REDACTED]` en claves sensibles (`password`, `token`, `email`) | 100 % redactado sin afectar metadatos operativos (428,91 ms) | **PASS** |
| **TS-11** | 2026-12-13 | Tokens expirados, firma manipulada y malformados | Rechazo (`None`) en todos los casos | 100 % rechazados (383,03 ms) | **PASS** |

### 3. Pruebas automatizadas de accesibilidad WCAG 2.1 AA y seguridad frontend (`pmv_turnos/tests/test_accessibility.py`)
| Caso | Fecha ejecución | Criterio verificado | Resultado obtenido | Estado |
|---|---|---|---|---|
| **TA-01** | 2026-12-13 | `lang="es"`, landmarks (`header/nav/main/footer`), skip-link, `aria-live`, `tablist` y 100 % `<label for>` | Todos los controles y landmarks conformes (44,36 ms) | **PASS** |
| **TA-02** | 2026-12-13 | Ausencia de scripts/eventos/estilos inline (compatibilidad CSP estricta) | 0 manejadores inline y 0 estilos inline (37,01 ms) | **PASS** |
| **TA-03** | 2026-12-13 | Prevención de DOM-XSS (`textContent` sin `innerHTML`/`eval`) y `:focus-visible` en CSS | Cumplido al 100 % (6,29 ms) | **PASS** |

### 4. Pruebas de carga y concurrencia en vivo (`pmv_turnos/tests/load_test.py`)
| Escenario | Fecha ejecución | Carga aplicada | Criterio de éxito | Resultado real medido | Estado |
|---|---|---|---|---|---|
| **L1 (Carga mixta)** | 2026-12-13 | 25 usuarios concurrentes × 10 solicitudes (250 req) contra Uvicorn en vivo | Latencia p95 < 500 ms y errores 5xx = 0 % | **158,6 req/s**, p50 = 136,12 ms, **p95 = 264,55 ms**, p99 = 302,15 ms, **0 errores 5xx** | **PASS** |
| **L2 (Contención crítica)** | 2026-12-13 | 5 rondas × 20 usuarios simultáneos compitiendo por 1 franja (100 intentos) | Exactamente 5 reservas (201), 95 conflictos (409), 0 sobreasignaciones, auditoría íntegra | **5 HTTP 201**, **95 HTTP 409**, **0 errores**, **0 sobreasignaciones**, p95 = 226,33 ms, **206/206 eventos SHA-256 íntegros** | **PASS** |

---

## C.2 Fase B — Protocolo de validación con usuarios humanos (Listo para ejecución en campo)

> **Estado actual:** **Pendiente de ejecución con participantes reales.** Se presenta el protocolo completo para garantizar rigor metodológico y cumplimiento ético (sin inventar sesiones ni resultados).

### 1. Muestra y condiciones de la sesión
- **Participantes objetivo:** 8 a 12 usuarios voluntarios mayores de edad (6–9 en perfil usuario solicitante y 2–3 en perfil operador/administrador).
- **Modalidad:** Prueba moderada individual de 15–20 minutos en entorno local controlado (protocolo *think-aloud* sin intervención del moderador salvo bloqueo > 3 minutos).
- **Protección de información:** A cada participante se le asigna un código seudonimizado (`P01`..`P12`), se utiliza una base de datos de prueba aislada sin correos personales reales y se elimina la base temporal al finalizar el piloto.

### 2. Guion de tareas observables
| Código | Rol | Tarea solicitada al participante | Criterio de éxito objetivo |
|---|---|---|---|
| **U-01** | Solicitante | Crear una cuenta nueva cumpliendo la política de contraseña y consentimiento, e iniciar sesión. | Completa registro + login sin asistencia en ≤ 120 s. |
| **U-02** | Solicitante | Filtrar franjas disponibles, agregar una observación y reservar un turno, identificando su código de confirmación `TS-*`. | Reserva confirmada y código leído en voz alta en ≤ 60 s. |
| **U-03** | Solicitante | Cancelar el turno recién reservado y verificar que la franja vuelve a aparecer disponible. | Cancelación exitosa sin asistencia en ≤ 45 s. |
| **U-04** | Administrador | Crear una nueva franja, consultar la bitácora de auditoría y ejecutar la verificación criptográfica SHA-256. | Franja creada e integridad verificada en ≤ 90 s. |

### 3. Plantilla de registro de sesiones humanas (vacía — lista para diligenciar en campo)
| Código participante | Fecha | Rol | U-01 (Éxito/s) | U-02 (Éxito/s) | U-03 (Éxito/s) | U-04 (Éxito/s) | Fricciones / Errores observados | Puntaje SUS (0–100) |
|---|---|---|---|---|---|---|---|---|
| `P01` | `[AAAA-MM-DD]` | `[Usuario/Admin]` | `[S/N · __s]` | `[S/N · __s]` | `[S/N · __s]` | `[N/A o S/N]` | `[Registrar textualmente]` | `[0-100]` |
| `P02` | `[AAAA-MM-DD]` | `[Usuario/Admin]` | `[S/N · __s]` | `[S/N · __s]` | `[S/N · __s]` | `[N/A o S/N]` | `[Registrar textualmente]` | `[0-100]` |

### 4. Modelo de consentimiento informado simplificado (Fase B)
> *«Participo voluntariamente en la prueba de validación académica del prototipo **TurnoSeguro PMV** (Opción de Grado en Ingeniería de Software). Entiendo que mi participación consiste en ejecutar tareas de reserva y consulta de turnos en un entorno de prueba con datos ficticios, que no se recolectarán datos sensibles ni se divulgará mi identidad (los registros usarán el código anónimo `PXX`), y que puedo retirarme en cualquier momento sin consecuencia alguna.»*  
> **Firma / Aceptación digital:** `______________________` · **Fecha:** `____/____/2026`
