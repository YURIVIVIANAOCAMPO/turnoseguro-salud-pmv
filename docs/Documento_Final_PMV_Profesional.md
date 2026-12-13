# PRODUCTO MÍNIMO VIABLE (PMV): MÓDULO DE ASIGNACIÓN SEGURA DE TURNOS (*TURNOSEGURO PMV*)

**Opción de Grado — Ingeniería de Software · Nivel Profesional**  
*Desarrollo integral basado en el Manual de Opción de Grado: Producto Mínimo Viable (PMV) — Nivel Profesional*

---

## Portada y ficha de identificación académica

| Campo | Información |
|---|---|
| **Título del trabajo** | Diseño, construcción y validación de un Producto Mínimo Viable (PMV) para la asignación segura de turnos con autenticación, control atómico de concurrencia y auditoría criptográfica (*TurnoSeguro PMV v1.0*) |
| **Programa académico** | Ingeniería de Software |
| **Nivel de formación** | **Profesional** |
| **Modalidad de opción de grado** | Producto Mínimo Viable (PMV) |
| **Autor(es)** | `[Nombre(s) y Apellido(s) del Estudiante]` — ID: `[Documento / Código estudiantil]` |
| **Institución / Facultad** | `[Nombre de la Institución Universitaria]` · `[Facultad / Escuela de Ingeniería]` |
| **Docente / Acompañante** | `[Nombre del Docente / Director de Opción de Grado]` |
| **Fecha de entrega** | 12 de diciembre de 2026 *(marcador ajustable según radicación)* |
| **Artefacto ejecutable** | `pmv_turnos/` (`TurnoSeguro PMV v1.0.0`, repositorio Git local con pruebas automatizadas y evidencias fechadas) |

---

## Resumen ejecutivo de hallazgos, limitaciones, conclusiones y recomendaciones

El presente documento presenta el desarrollo completo, la verificación técnica y el análisis estratégico del Producto Mínimo Viable **TurnoSeguro PMV v1.0**, concebido para validar una hipótesis prioritaria en el dominio de la Ingeniería de Software a nivel Profesional: **comprobar si un módulo web de asignación segura de turnos con autenticación robusta, control de concurrencia ACID y auditoría criptográfica mínima logra prevenir sobreasignaciones, mitigar vulnerabilidades web prioritarias y mantener latencias competitivas bajo carga concurrente**.

### Principales hallazgos verificados (Evidencia real ejecutada el 2026-12-13)
1. **Eficacia funcional y accesibilidad estructural:** El **100 % (22/22)** de las pruebas automatizadas (8 funcionales extremo a extremo, 11 de seguridad OWASP/auditoría y 3 de accesibilidad WCAG 2.1 AA / CSP / prevención DOM-XSS) fueron aprobadas con una **cobertura real medida de 90,25 % (472/523 sentencias ejecutables)** sobre el núcleo `app/` (ver `evidencias/reporte_pruebas_funcionales_seguridad.json` y `evidencias/reporte_cobertura.json`).
2. **Rendimiento y exactitud ACID bajo concurrencia:** En ejecución real contra un servidor Uvicorn ASGI en vivo, el escenario de carga mixta (**L1**: 25 usuarios concurrentes × 10 solicitudes = 250 solicitudes) alcanzó **158,6 req/s**, latencia **p50 = 136,12 ms**, **p95 = 264,55 ms** (muy por debajo del umbral de 500 ms), **p99 = 302,15 ms** y **0,0 % de errores HTTP 5xx**. En la prueba de contención crítica (**L2**: 5 rondas × 20 usuarios compitiendo simultáneamente por la misma franja = 100 intentos), se confirmaron exactamente **5 reservas (`HTTP 201`)**, **95 conflictos controlados (`HTTP 409`)**, **0 errores inesperados** y **0 sobreasignaciones** (`evidencias/reporte_pruebas_carga.json`).
3. **Seguridad básica y auditoría verificable:** Se demostró el bloqueo por fuerza bruta (`HTTP 423`), control RBAC (`HTTP 403`), prevención de IDOR (`HTTP 403` auditado), mitigación anti-CSRF en cookies, neutralización de inyección SQL, almacenamiento de contraseñas con `scrypt`, enmascaramiento de correo electrónico y **detección exacta de manipulación directa en base de datos** mediante la cadena criptográfica SHA-256 (`TS-09`), manteniéndose **100 % íntegra sobre 206 eventos** tras la carga concurrente.

### Limitaciones explícitas
- **Validación humana pendiente (Fase B):** A la fecha de este entregable se ha ejecutado rigurosamente la validación técnica automatizada (Fase A), pero **no se han realizado sesiones con usuarios humanos en campo**. En cumplimiento ético del manual, no se fabrican encuestas ni puntajes SUS; el protocolo, guion de tareas y formato de consentimiento informado se entregan listos en el `Anexo C`.
- **Alcance de despliegue de un solo nodo:** La lista de revocación de tokens y el limitador de tasa residen en memoria local (`INC-002`) y SQLite serializa escrituras en un solo archivo (`INC-003`), restringiendo v1.0 a un único proceso *worker*.
- **Entorno local sin TLS externo ni *pentesting* de terceros:** Las latencias medidas no incluyen red WAN ni terminación TLS externa, y las pruebas de seguridad son proporcionales al alcance del PMV.

### Conclusión y decisión estratégica
Las hipótesis **H2 (rendimiento/concurrencia)** y **H3 (seguridad/auditoría)** se consideran **validadas empíricamente en el entorno técnico definido**, mientras que **H1 (uso y adopción)** se encuentra **validada en su flujo técnico y condicionada a piloto humano en campo**. En consecuencia, la decisión sustentada de iteración es **CONTINUAR E ITERAR hacia la versión `v1.1`** (piloto controlado con 8–12 usuarios reales, despliegue HTTPS y exportación/retención de auditoría) antes de abordar la migración de escalabilidad `v2.0` (PostgreSQL + Redis).

---

## 1. Problema, usuario y contexto

### 1.1 Delimitación del problema en Ingeniería de Software
Las organizaciones de servicios institucionales, universitarios y de atención ciudadana enfrentan de manera recurrente fallos operativos y de calidad de software en la asignación de turnos presenciales o remotos. En implementaciones informales (hojas de cálculo compartidas, formularios sin autenticación o aplicaciones básicas sin control transaccional), convergen cuatro deficiencias críticas propias de la disciplina de Ingeniería de Software:

1. **Condiciones de carrera y sobreasignación (Arquitectura y Desarrollo):** En ventanas de alta demanda (apertura de agenda diaria o semanal), dos o más solicitudes simultáneas leen una franja como disponible y confirman reservas duplicadas sobre el mismo recurso temporal, degradando la confiabilidad del servicio (ISO/IEC 25010, característica de *Confiabilidad* e *Integridad*).
2. **Deficiencias de autenticación, autorización y seguridad básica (Seguridad y Pruebas):** El uso de formularios abiertos o controles débiles permite suplantación, reservas automatizadas abusivas, cancelación indebida de citas ajenas (vulnerabilidad IDOR — *Broken Object Level Authorization*, OWASP Top 10 A01) y exposición de datos personales en texto plano.
3. **Ausencia de trazabilidad verificable (Gobierno de Datos):** Ante reclamos de usuarios o auditorías internas sobre quién reservó, modificó o canceló un turno, los registros planos sin integridad criptográfica pueden omitirse o alterarse sin dejar rastro verificable.
4. **Barreras de experiencia de usuario y accesibilidad (UX):** Interfaces con bajo contraste, ausencia de etiquetas semánticas, navegación deficiente por teclado o mensajes de error ambiguos excluyen a usuarios con discapacidades o con baja alfabetización digital, incrementando la deserción.

### 1.2 Usuarios afectados y cuándo ocurre el problema
| Perfil de usuario | Necesidad principal | Cuándo ocurre el problema | Impacto observable |
|---|---|---|---|
| **Usuario solicitante** (ciudadano, estudiante, paciente o cliente interno) | Reservar o cancelar un turno de forma rápida, segura y comprensible, recibiendo comprobante inequívoco. | En horarios pico de apertura de cupos o cuando necesita liberar una cita con poca antelación. | Frustración por turnos duplicados, pérdida de tiempo presencial y desconfianza en el canal digital. |
| **Operador / Administrador de agenda** | Publicar franjas, supervisar ocupación y responder reclamos con respaldo verificable. | Al gestionar picos de demanda, atender disputas por citas perdidas o revisar intentos anómalos. | Sobrecarga operativa manual, reprogramaciones de emergencia y ausencia de evidencia ante quejas. |
| **Auditor / Responsable de TI y datos** | Confirmar que el sistema cumple controles mínimos de seguridad, minimización de PII e integridad de bitácora. | En revisiones de calidad, incidentes de seguridad o auditorías de cumplimiento normativo. | Incapacidad técnica para demostrar que los registros históricos no fueron alterados. |

### 1.3 Contexto y sustento conceptual
De acuerdo con el enfoque *Lean Startup* aplicado a Ingeniería de Software (Ries, 2011), construir un sistema empresarial completo antes de verificar el comportamiento del núcleo crítico genera desperdicio técnico y riesgo de adopción. En el nivel **Profesional**, el PMV no consiste en una maqueta visual ni en una descripción teórica, sino en un **artefacto ejecutable de alcance acotado** que somete a prueba empírica las hipótesis de mayor riesgo técnico y organizacional: **adopción del flujo, calidad/rendimiento bajo concurrencia, seguridad/gobierno de datos y escalabilidad inicial**.

*(Evidencia asociada: [Anexo A — Ficha de inicio y matriz de riesgos](Anexo_A_Ficha_Inicio_y_Hipotesis.md) y [Anexo C — Instrumentos de observación](Anexo_C_Protocolo_Validacion_y_Casos_Prueba.md)).*

---

## 2. Hipótesis y criterios de éxito

### 2.1 Hipótesis priorizadas
Para acotar rigurosamente el aprendizaje verificable del PMV, se formularon tres hipótesis priorizadas alineadas con el ejemplo orientador del manual profesional:

- **H1 (Uso y flujo extremo a extremo):** *Si los usuarios solicitantes acceden mediante autenticación segura a una interfaz web accesible (WCAG 2.1 AA) con catálogo filtrado de franjas y confirmación inmediata, entonces completarán el registro, reserva y cancelación sin inconsistencias de estado ni barreras estructurales de accesibilidad.*
- **H2 (Rendimiento y control de concurrencia):** *Si la asignación de turnos implementa transacciones atómicas (`BEGIN IMMEDIATE`), control optimista por versión e índice único parcial sobre reservas confirmadas en SQLite WAL, entonces el PMV sostendrá 25 usuarios concurrentes con latencia `p95 < 500 ms`, `0 %` de errores HTTP 5xx y `0` sobreasignaciones en carreras críticas.*
- **H3 (Seguridad proporcional y auditoría íntegra):** *Si el sistema incorpora controles básicos OWASP (`scrypt`, bloqueo por fuerza bruta, RBAC, anti-IDOR, anti-CSRF, consultas parametrizadas y encabezados de seguridad), minimización de PII y encadenamiento SHA-256 en bitácora, entonces bloqueará intentos indebidos y detectará el `100 %` de manipulaciones directas en la auditoría.*

### 2.2 Matriz de criterios de éxito (Unidad, Fuente, Periodo y Límites)
| Hipótesis | Métrica | Criterio de éxito | Unidad | Fuente verificable | Periodo de medición | Límites declarados |
|---|---|---|---|---|---|---|
| **H1** | Éxito de pruebas funcionales y accesibilidad estática (Fase A) | `= 100 %` (11/11 casos TF y TA) | Porcentaje (`%`) | `evidencias/reporte_pruebas_funcionales_seguridad.json` | 2026-12-13 (UTC) | Verifica comportamiento de API y conformidad HTML/ARIA/CSP; no mide percepción subjetiva humana. |
| **H1** | Éxito sin apoyo y satisfacción SUS con usuarios reales (Fase B) | `≥ 85 %` éxito tareas y `SUS ≥ 75` | `%` y puntos (0–100) | Plantilla Fase B (`Anexo C`) | Proyectado: piloto 1 semana (v1.1) | **Pendiente de ejecución en campo**; muestra piloto (n = 8–12) no generalizable a toda población. |
| **H2** | Latencia percentil 95 (`p95`) bajo carga L1 y contención L2 | `< 500 ms` | Milisegundos (`ms`) | `evidencias/reporte_pruebas_carga.json` | 2026-12-13 (UTC) | Medición en servidor local Uvicorn (1 *worker*) sin latencia WAN/TLS ni balanceador externo. |
| **H2** | Tasa de fallos HTTP 5xx y sobreasignaciones en carrera L2 | `0 %` errores 5xx y `0` sobreasignaciones | `%` y conteo entero | `evidencias/reporte_pruebas_carga.json` | 2026-12-13 (UTC) | Aplica hasta carga moderada de un solo nodo SQLite WAL. |
| **H3** | Aprobación de pruebas OWASP/auditoría y cobertura real de código | `100 %` pruebas (11/11 TS) y cobertura `≥ 80 %` | Porcentaje (`%`) | `evidencias/reporte_pruebas_funcionales_seguridad.json` y `reporte_cobertura.json` | 2026-12-13 (UTC) | Cobertura de sentencias ejecutables (`trace` + AST sobre `app/`); no equivale a auditoría *pentest* externa. |
| **H3** | Integridad de cadena SHA-256 y detección de manipulación | `valid = True` post-carga; `valid = False` tras `UPDATE` malicioso | Booleano + ID de registro | `TS-09` y `reporte_pruebas_carga.json` | 2026-12-13 (UTC) | Sin anclaje externo (*WORM*), un atacante con acceso root total podría reescribir toda la tabla desde génesis. |

### 2.3 Síntesis de riesgos principales evaluados
Se identificaron y gestionaron cinco riesgos priorizados en cuatro dimensiones del nivel Profesional: **calidad/integridad** (`R-01`: doble asignación por condición de carrera), **seguridad** (`R-02`: fuerza bruta, IDOR y escalamiento RBAC), **gobierno de datos** (`R-03`: filtración de PII y alteración de bitácora), **adopción/UX** (`R-04`: fricción por política de contraseñas y accesibilidad) y **escalabilidad inicial** (`R-05`: bloqueo de escritor único en SQLite y revocación en memoria). El detalle completo figura en el [Anexo A](Anexo_A_Ficha_Inicio_y_Hipotesis.md).

---

## 3. Propuesta de valor y alcance mínimo

### 3.1 Propuesta de valor y núcleo mínimo indispensable
**TurnoSeguro PMV** ofrece un único flujo vertical completamente funcional, verificable y seguro: **autenticación de usuarios -> consulta filtrada de franjas -> reserva atómica con garantía cero colisiones -> cancelación controlada con liberación de cupo -> auditoría criptográfica verificable para administración**.

### 3.2 Delimitación estricta: In-Scope vs. Out-of-Scope
| Incluido en el PMV v1.0 (*In-Scope*) | Excluido explícitamente (*Out-of-Scope*) |
|---|---|
| Registro con consentimiento explícito, política de contraseña segura y minimización de correo electrónico. | Envío real de correos electrónicos o mensajes SMS mediante pasarelas externas. |
| Inicio/cierre de sesión con tokens HMAC-SHA256 revocables, cookie `HttpOnly; SameSite=Lax`, bloqueo por fuerza bruta y rate limiting. | Integración con proveedores externos de identidad federada (SSO, OAuth2/OIDC, LDAP/Active Directory). |
| Reserva atómica anti-colisión (1 cupo por franja) con código único de confirmación `TS-*` y cancelación anti-IDOR. | Gestión multi-sede distribuida, agendas recurrentes masivas, listas de espera automáticas o pagos en línea. |
| Panel administrativo (RBAC) para publicar franjas, ver indicadores y verificar integridad criptográfica SHA-256 de la bitácora. | Aplicación móvil nativa (iOS/Android), biometría, notificaciones *push* y analítica predictiva con IA. |
| Interfaz web responsiva accesible (WCAG 2.1 AA) sin scripts/estilos inline (CSP estricta). | Despliegue en clúster Kubernetes o alta disponibilidad multirregión (proyectado a v2.0). |

### 3.3 Contraste disciplinar de alternativas arquitectónicas
Para fundamentar técnicamente el diseño se contrastaron tres decisiones clave (desarrolladas en detalle en el [Anexo B](Anexo_B_Arquitectura_y_Manual_de_Uso.md)):
1. **Backend (`FastAPI + Uvicorn` vs. `Express.js` vs. `Django + DRF`):** Se seleccionó **FastAPI sobre Python 3.12** por su validación estricta con Pydantic v2, documentación OpenAPI automática (`/docs`), soporte ASGI nativo para concurrencia y disponibilidad de primitivas criptográficas estándar (`hashlib.scrypt`, `hmac`, `secrets`) sin dependencias nativas frágiles en Windows.
2. **Persistencia (`SQLite 3 WAL` vs. `PostgreSQL` vs. `MongoDB`):** Se eligió **SQLite 3 en modo WAL** con índice único parcial (`idx_unique_active_slot`) por ofrecer transacciones ACID reales y reproducibilidad inmediata (cero servidores externos para el evaluador), dejando aislada la capa `database.py` para migrar a **PostgreSQL** en `v2.0` cuando la concurrencia de escritura supere el umbral de un solo nodo.
3. **Auditoría (`Hash-Chain SHA-256 transaccional` vs. `logs planos`):** Frente a archivos `.log` susceptibles de edición silenciosa, el encadenamiento criptográfico en la misma transacción ACID garantiza acoplamiento atómico negocio-auditoría y detección determinística de alteraciones.

### 3.4 Historias de usuario priorizadas (MoSCoW) y flujo de servicio
| ID | Prioridad | Historia de usuario | Criterio de aceptación principal |
|---|---|---|---|
| **HU-01** | Must | Como usuario solicitante, quiero registrarme aceptando el aviso de datos y con contraseña robusta para acceder de forma segura. | Correo almacenado enmascarado + hash HMAC; contraseña en `scrypt`; rechazo si falta consentimiento o la clave es débil. |
| **HU-02** | Must | Como usuario autenticado, quiero consultar franjas disponibles y reservar una sin riesgo de doble asignación. | Confirmación atómica (`HTTP 201`) con código `TS-*`; cualquier intento simultáneo adicional recibe `HTTP 409`. |
| **HU-03** | Must | Como usuario autenticado, quiero cancelar únicamente mis propias reservas y liberar el cupo automáticamente. | Solo el titular o `admin` puede cancelar (`HTTP 403` ante intento IDOR); la franja vuelve a `AVAILABLE`. |
| **HU-04** | Must | Como administrador, quiero publicar franjas, consultar la bitácora y verificar su integridad criptográfica SHA-256. | Acceso restringido por RBAC (`role=admin`); el verificador detecta cualquier modificación directa en `audit_logs`. |
| **HU-05** | Should | Como usuario con lector de pantalla o teclado, quiero operar la aplicación sin ratón y con mensajes claros. | Landmarks semánticos, skip-link, 100 % `<label for>`, `:focus-visible` y anuncios `aria-live`. |

```mermaid
sequenceDiagram
    actor U as Usuario Autenticado
    participant UI as Interfaz WCAG 2.1 AA
    participant API as FastAPI + Security Middleware
    participant DB as SQLite 3 WAL (ACID)

    U->>UI: Selecciona franja disponible y pulsa "Reservar"
    UI->>API: POST /api/v1/appointments (Cookie HttpOnly + X-Requested-With)
    API->>API: Verifica Rate Limit + Token HMAC-SHA256 + Anti-CSRF
    API->>DB: BEGIN IMMEDIATE
    DB->>DB: Valida slot.status='AVAILABLE' y version
    alt Franja disponible
        DB->>DB: UPDATE slots (BOOKED, version+1) + INSERT appointments (UNIQUE active slot)
        DB->>DB: INSERT audit_logs (entry_hash = SHA256(...prev_hash))
        DB-->>API: COMMIT exitoso
        API-->>UI: 201 Created (codigo TS-XXXXXXXX)
    else Franja ya asignada / colision concurrente
        DB->>DB: INSERT audit_logs (outcome='DENIED', slot_unavailable)
        DB-->>API: COMMIT evento denegado
        API-->>UI: 409 Conflict (mensaje claro al usuario)
    end
```

---

## 4. Diseño y construcción del PMV

### 4.1 Arquitectura del artefacto ejecutable
El PMV se construyó bajo una arquitectura modular en capas dentro de `pmv_turnos/`:
- **Capa de presentación (`app/static/`):** Aplicación web ligera en HTML5 semántico, CSS3 de alto contraste y JavaScript estricto (`"use strict"`) sin dependencias CDN externas. Implementa renderizado seguro mediante creación de nodos DOM y `textContent` (eliminando vectores DOM-XSS asociados a `innerHTML`).
- **Capa HTTP y seguridad transversal (`app/main.py` y `app/security.py`):** Expone 12 endpoints REST versionados bajo `/api/v1/`, aplica middleware de encabezados de seguridad OWASP (`Content-Security-Policy`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, `Cache-Control: no-store`), mide latencia por solicitud (`X-Response-Time-Ms`) y aplica limitación de tasa en ventana deslizante.
- **Capa de dominio y auditoría (`app/services.py` y `app/audit.py`):** Centraliza las reglas de negocio, control RBAC, verificación de titularidad anti-IDOR, bloqueo de cuenta tras 5 intentos fallidos (`HTTP 423`) y escritura encadenada en `audit_logs`.
- **Capa de persistencia (`app/database.py`):** Gestiona SQLite 3 con `journal_mode=WAL`, `foreign_keys=ON`, `busy_timeout=10000` y cuatro tablas normalizadas (`users`, `slots`, `appointments`, `audit_logs`), respaldadas por el índice único parcial `idx_unique_active_slot ON appointments(slot_id) WHERE status = 'CONFIRMED'`.

### 4.2 Gobierno de datos, seguridad básica y accesibilidad
- **Privacidad por diseño y gobierno de datos:** No se almacena el correo electrónico en texto plano en `users` (solo `email_masked` y `email_hash` HMAC-SHA256); se registra consentimiento explícito; la función `scrub_metadata()` enmascara automáticamente claves sensibles (`[REDACTED]`) antes de serializar metadatos en auditoría; y la política de retención de bitácora (`90 días`) está parametrizada en `config.py`.
- **Seguridad básica (OWASP Top 10 / ASVS proporcional):** Hashing adaptativo `scrypt` (N=16384, r=8, p=1, sal aleatoria de 16 bytes), comparación en tiempo constante (`hmac.compare_digest`), revocación de tokens en logout, consultas 100 % parametrizadas (prevención SQLi) y ausencia total de credenciales productivas codificadas en fuente.
- **Accesibilidad (WCAG 2.1 AA):** Atributo `lang="es"`, enlace *Saltar al contenido principal*, landmarks (`header`, `nav`, `main`, `footer`), contraste ≥ 4,5:1 en botones y estados, contorno `:focus-visible`, asociación completa de `<label for>` en formularios y regiones `aria-live="polite"`.

### 4.3 Control de versiones, instalación y operación
El proyecto cuenta con repositorio Git local con historial trazable de iteraciones (commit inicial del PMV, commit de suite de pruebas/evidencias con resolución de `INC-001` y commit de documentación/entrega; ver `evidencias/historial_git.txt`). Las instrucciones detalladas de instalación, ejecución (`python pmv_turnos\run.py`), credenciales de demostración local, supuestos y restricciones se encuentran documentadas en el [Anexo B](Anexo_B_Arquitectura_y_Manual_de_Uso.md) y en el archivo [README.md](../README.md).

---

## 5. Plan de validación

El diseño metodológico de validación responde a la exigencia de rigor y transparencia del nivel Profesional, estructurándose en **dos fases claramente diferenciadas**:

1. **Fase A — Validación técnica automatizada reproducible (Ejecutada el 2026-12-13):**
   - **Pruebas funcionales (`test_functional.py`, TF-01 a TF-08):** Verifican el ciclo de vida completo (salud, registro con consentimiento y privacidad, autenticación y revocación, reserva atómica, rechazo de doble reserva, cancelación con liberación de franja, administración de franjas y métricas).
   - **Pruebas proporcionales de seguridad y auditoría (`test_security_audit.py`, TS-01 a TS-11):** Evalúan acceso sin sesión, bloqueo por fuerza bruta, RBAC, prevención de IDOR, protección anti-CSRF, SQLi, encabezados OWASP y `scrypt`, rate limiting (`HTTP 429`), integridad SHA-256 con simulación de alteración directa en SQLite, redacción de metadatos sensibles y rechazo de tokens expirados/alterados.
   - **Pruebas de accesibilidad y seguridad frontend (`test_accessibility.py`, TA-01 a TA-03):** Inspeccionan el AST/DOM de `index.html`, `styles.css` y `app.js` para verificar cumplimiento estructural WCAG 2.1 AA, compatibilidad con CSP estricta y ausencia de `innerHTML`/`eval`.
   - **Medición de cobertura real (`run_all_tests.py`):** Instrumenta la ejecución multihilo con `trace.Trace` + `threading.settrace` y mapeo AST de sentencias ejecutables sobre `pmv_turnos/app/`.
   - **Pruebas de carga y concurrencia en vivo (`load_test.py`, L1 y L2):** Levanta un servidor Uvicorn real en puerto local y ejecuta 25 usuarios concurrentes en carga mixta (250 req) y 5 rondas de carrera crítica con 20 competidores simultáneos sobre el mismo turno (100 intentos), verificando al cierre la integridad de la cadena SHA-256.
2. **Fase B — Protocolo de validación con usuarios humanos (Documentada en [Anexo C](Anexo_C_Protocolo_Validacion_y_Casos_Prueba.md), pendiente de campo):**
   - Define muestra objetivo (8–12 usuarios), 4 tareas cronometradas sin asistencia (`U-01` a `U-04`), formato de observación de fricciones, cuestionario estandarizado SUS y consentimiento informado con seudonimización (`P01`..`P12`) y base de datos temporal desechable.

---

## 6. Resultados de la prueba

Todos los datos cuantitativos reportados en esta sección provienen directamente de las ejecuciones reales realizadas el **13 de diciembre de 2026 (UTC)** y respaldadas en la carpeta `evidencias/`.

### 6.1 Consolidado frente a los criterios de éxito
| Criterio / Indicador | Meta definida | Resultado real medido | Fuente de evidencia | Cumplimiento |
|---|---|---|---|---|
| Pruebas funcionales (`TF-01` a `TF-08`) | `100 %` aprobadas | **100,0 % (8/8 aprobadas)** | `evidencias/reporte_pruebas_funcionales_seguridad.json` | **Cumplido** |
| Pruebas de seguridad y auditoría (`TS-01` a `TS-11`) | `100 %` aprobadas | **100,0 % (11/11 aprobadas)** | `evidencias/reporte_pruebas_funcionales_seguridad.json` | **Cumplido** |
| Pruebas de accesibilidad / CSP / DOM-XSS (`TA-01` a `TA-03`) | `100 %` aprobadas | **100,0 % (3/3 aprobadas)** | `evidencias/reporte_pruebas_funcionales_seguridad.json` | **Cumplido** |
| Cobertura real de sentencias ejecutables (`app/`) | `≥ 80 %` | **90,25 % (472/523 sentencias)** | `evidencias/reporte_cobertura.json` | **Cumplido** |
| Carga mixta L1: latencia `p95` y tasa de errores 5xx | `p95 < 500 ms` y `0 %` errores 5xx | **`p95 = 264,55 ms`**, `p50 = 136,12 ms`, `p99 = 302,15 ms`, **`158,6 req/s`**, **`0 %` (0/250) errores 5xx** | `evidencias/reporte_pruebas_carga.json` | **Cumplido** |
| Carrera crítica L2: exactitud ACID anti-colisión | `5` confirmadas, `95` conflictos 409, `0` sobreasignaciones | **`5` HTTP 201, `95` HTTP 409, `0` errores, `0` sobreasignaciones**, `p95 = 226,33 ms` | `evidencias/reporte_pruebas_carga.json` | **Cumplido** |
| Integridad de bitácora SHA-256 post-carga y detección de fraude | `100 %` íntegra + detección en `TS-09` | **`valid = True` sobre 206/206 eventos**; alteración detectada en `id = 1` (`TS-09`) | `reporte_pruebas_carga.json` y `TS-09` | **Cumplido** |
| Validación con usuarios humanos (Fase B: éxito tareas y SUS) | `≥ 85 %` éxito y `SUS ≥ 75` | **No ejecutada aún en campo** *(protocolo listo en Anexo C)* | `Anexo C` / `INC-004` | **Pendiente (Fase B)** |

### 6.2 Cobertura real detallada por módulo (`pmv_turnos/app/`)
| Módulo | Sentencias ejecutables | Sentencias ejecutadas | Cobertura real (%) |
|---|---:|---:|---:|
| `app/__init__.py` | 1 | 1 | **100,00 %** |
| `app/config.py` | 24 | 24 | **100,00 %** |
| `app/database.py` | 38 | 38 | **100,00 %** |
| `app/main.py` | 109 | 105 | **96,33 %** |
| `app/audit.py` | 46 | 41 | **89,13 %** |
| `app/security.py` | 113 | 100 | **88,50 %** |
| `app/services.py` | 192 | 163 | **84,90 %** |
| **Total núcleo `app/`** | **523** | **472** | **90,25 %** |

*Nota sobre el 9,75 % no cubierto:* Corresponde principalmente a ramas defensivas de excepción inesperada (`except Exception: ROLLBACK`), manejador genérico HTTP 500 y ramas auxiliares de limpieza interna que no deben dispararse bajo operación nominal.

### 6.3 Resultados detallados de carga y contención concurrente (`load_test.py`)
- **Escenario L1 (25 usuarios concurrentes × 10 solicitudes mixtas = 250 req en 1,576 s):**
  - Distribución de respuestas: `225` HTTP 200 + `25` HTTP 201 (`0` errores 4xx/5xx).
  - Latencia observada: `min = 7,55 ms` · `media = 142,67 ms` · `p50 = 136,12 ms` · `p95 = 264,55 ms` · `p99 = 302,15 ms` · `max = 332,55 ms`.
- **Escenario L2 (5 rondas × 20 usuarios compitiendo simultáneamente por 1 turno = 100 intentos):**
  - Rondas 1 a 5: en cada una de las 5 rondas el sistema otorgó **exactamente 1 reserva (`HTTP 201`)** y rechazó limpiamente **19 intentos concurrentes (`HTTP 409`)**, sin ningún bloqueo fallido (`SQLITE_BUSY`) ni sobreasignación.
  - Latencia bajo contención crítica: `min = 50,52 ms` · `media = 135,34 ms` · `p50 = 134,53 ms` · `p95 = 226,33 ms` · `p99 = 254,39 ms` · `max = 267,47 ms`.
  - Al finalizar L1 + L2 se ejecutó `/api/v1/audit/verify`: **206 eventos registrados, cadena criptográfica 100 % íntegra (`valid = True`)**.

### 6.4 Incidencias y fricciones registradas
Durante la ejecución técnica se documentaron 4 incidencias verificables en [evidencias/registro_incidencias.md](../evidencias/registro_incidencias.md):
- **`INC-001` (Cerrada y verificada):** En la primera corrida de pruebas, `trace.Trace` reportó erróneamente `13,38 %` de cobertura porque `TestClient` ejecuta ASGI en hilos secundarios `anyio`. Al instrumentar `threading.settrace` y envolver el descubrimiento de módulos, la cobertura real medida se corrigió a **90,25 %**.
- **`INC-002` y `INC-003` (Restricciones abiertas aceptadas para v1.0):** Revocación de tokens/rate-limit en memoria local y serialización de escrituras en SQLite WAL; ambos límites están acotados para v1.0 y priorizados en el backlog hacia PostgreSQL + Redis en `v2.0`.
- **`INC-004` (Pendiente de campo):** Ausencia de sesiones humanas ejecutadas en Fase B, manejada con transparencia ética mediante entrega del protocolo completo sin fabricar datos.

---

## 7. Aprendizajes, análisis estratégico y siguiente iteración

### 7.1 Conclusión rigurosa por hipótesis
| Hipótesis | Dictamen | Argumentación basada en evidencia |
|---|---|---|
| **H1 (Uso y adopción)** | **Parcialmente validada (técnica sí; humana pendiente)** | El flujo completo de usuario/administrador funciona al 100 % y cumple criterios estructurales WCAG 2.1 AA, pero la adopción real y satisfacción percibida (SUS) requieren ejecutar la Fase B con usuarios humanos. |
| **H2 (Rendimiento y concurrencia)** | **Validada en entorno de alcance PMV** | Las pruebas reales L1 y L2 confirman holgadamente la meta (`p95 = 264,55 ms` < 500 ms, `158,6 req/s`, `0 %` errores 5xx y `0` sobreasignaciones). |
| **H3 (Seguridad y auditoría)** | **Validada proporcionalmente** | Los 11 casos OWASP/auditoría pasaron al 100 %, la cobertura alcanzó 90,25 % y la detección de alteración SHA-256 operó con precisión exacta bajo carga y ante manipulación directa. |

### 7.2 Análisis estratégico del nivel Profesional: adopción, calidad, gobierno de datos y escalabilidad
1. **Adopción:** El principal factor de riesgo para usuarios finales no es la latencia sino la fricción inicial al crear contraseñas complejas (mín. 10 caracteres + 4 clases) y la claridad en el manejo de conflictos `HTTP 409`. Validar este punto en la Fase B (`BL-01`) evitará inversiones prematuras en funciones no prioritarias.
2. **Calidad:** La combinación de pruebas funcionales, seguridad proporcional, accesibilidad estática y carga concurrente demostró que incorporar seguridad y auditoría desde la arquitectura base (*security & quality by design*) es viable en un PMV sin sacrificar rendimiento (`p95 < 265 ms`).
3. **Gobierno de datos:** El patrón de minimización (correo enmascarado + huella HMAC-SHA256) y redacción automática en bitácora reduce drásticamente el impacto de una eventual exposición de base de datos, alineándose con principios de protección de datos personales (p. ej., Ley 1581 de 2012 en Colombia y principios del RGPD). El paso siguiente (`BL-02`) es automatizar el archivado y purga al cumplirse los 90 días.
4. **Escalabilidad inicial y sostenibilidad:** El PMV soporta cómodamente el tráfico esperado de una sede mediana o piloto institucional (~150 req/s en lecturas/reservas mixtas). No obstante, el techo de un solo proceso (`INC-002`, `INC-003`) define con precisión el punto de inflexión arquitectónico: al superar ~50–100 usuarios concurrentes sostenidos o requerir alta disponibilidad multi-nodo, la arquitectura desacoplada permite sustituir `database.py` por **PostgreSQL** (`SELECT ... FOR UPDATE`) y el estado de `security.py` por **Redis** sin reescribir las reglas de negocio ni el contrato REST `/api/v1/`.

### 7.3 Decisión de iteración y backlog priorizado (Valor vs. Esfuerzo)
**Decisión oficial:** **CONTINUAR E ITERAR hacia `v1.1` (Piloto controlado con usuarios reales)**.

| Prioridad | ID | Iniciativa | Versión | Valor (1-5) | Esfuerzo (1-5) | Razón V/E |
|---|---|---|---|---:|---:|---:|
| 1 | `BL-01` | Ejecutar piloto de usabilidad Fase B (8–12 usuarios, tareas U-01..U-04, SUS) y refinar UX | v1.1 | 5 | 2 | **2,50** |
| 2 | `BL-02` | Exportación firmada de auditoría (CSV/JSON) y purga/archivado automático a 90 días | v1.1 | 4 | 2 | **2,00** |
| 3 | `BL-03` | Notificaciones transaccionales opcionales de confirmación/recordatorio (*opt-in*) | v1.1 | 4 | 2 | **2,00** |
| 4 | `BL-04` | Despliegue con proxy inverso TLS (HTTPS, HSTS, `cookie_secure=true`) y gestión de secretos | v1.1 | 5 | 3 | **1,67** |
| 5 | `BL-05` | Migración a PostgreSQL + Redis para escalamiento horizontal multi-worker | v2.0 | 5 | 4 | **1,25** |
| 6 | `BL-06` | Observabilidad (OpenTelemetry/Prometheus) y anclaje externo inmutable (*WORM*) de auditoría | v2.0 | 4 | 4 | **1,00** |

*(El registro completo de ADRs y hoja de ruta técnica se encuentra en el [Anexo D](Anexo_D_Bitacora_Decisiones_y_Backlog.md)).*

### 7.4 Desarrollo de la idea de negocio en Salud (Mercado colombiano — COP) y plan de avances (90 días)
Para proyectar la sostenibilidad económica y organizacional exigida en el nivel Profesional, la solución técnica **TurnoSeguro Salud** se estructura como una oferta **SaaS B2B enfocada 100 % al mercado colombiano de salud** (IPS ambulatorias pequeñas y medianas, consultorios médicos/odontológicos y laboratorios clínicos particulares) que requieren asignación cero colisiones, cumplimiento por diseño de la **Ley 1581 de 2012** y el **Decreto 1377 de 2013** (sin almacenar diagnósticos clínicos en la agenda) y auditoría verificable SHA-256 a tarifas claras en **pesos colombianos (COP)**.

- **Estructura comercial propuesta (Proyección en pesos colombianos):** Plan Consultorio Piloto (**\$0 COP/mes**, 1 consultorio, hasta 150 citas/mes), Plan Clínica Esencial (**\$199.000 COP/mes** por sede, hasta 5 especialidades y 2.500 citas/mes, auditoría 90 días y exportación) y Plan IPS Multi-Sede Pro (**\$599.000 COP/mes**, hasta 5 sedes, retención 365 días, respaldo externo inmutable y PostgreSQL/Redis en `v2.0`).
- **Economía unitaria y punto de equilibrio (*Proyección sujeta a validación comercial*):** Con inversión inicial esbelta estimada en **\$3.000.000 COP**, ingreso promedio ponderado por cliente (ARPU) de **\$299.000 COP/mes**, margen bruto estimado del **85 %** (\$254.000 COP/cliente-mes) y gastos operativos mensuales de \$1.400.000 COP (Meses 1–4) a \$3.000.000 COP (Meses 5–12), el punto de equilibrio operativo se alcanza con **12 IPS o consultorios pagos activos** (proyectado en el **Mes 9** en escenario Base: 18 clientes en Mes 12, ingreso mensual recurrente de \$5.182.000 COP, ingresos acumulados Año 1 de \$30.476.000 COP frente a gastos operativos de \$29.600.000 COP).
- **Estrategia de avances a 90 días (Producto + Negocio en Colombia):**
  1. **Mes 1 (Días 1–30):** Demo responsive en GitHub Pages (`site/`), piloto de usabilidad Fase B con 8–12 pacientes y auxiliares (SUS), 10 entrevistas comerciales a directores de IPS/consultorios en Colombia y despliegue seguro HTTPS (`BL-04`).
  2. **Mes 2 (Días 31–60):** Operar 2–3 pilotos gratuitos de 30 días con versión `v1.1` (exportación/retención de auditoría y recordatorios por correo con autorización previa para reducir inasistencias) midiendo ahorro operativo y recomendación (NPS).
  3. **Mes 3 (Días 61–90):** Condicionar la inversión en escalamiento `v2.0` (PostgreSQL + Redis multi-sede) a lograr una conversión de pilotos a suscripción paga en COP o carta de intención ≥ **50 %**.

*(El desarrollo integral del proyecto y modelo de negocio Salud en pesos colombianos —Lienzo de Modelo de Negocio, análisis competitivo en Colombia, inversión inicial, escenarios financieros en COP, guion de entrevistas a IPS y guía de la demo en GitHub Pages— se encuentra en [Desarrollo_Proyecto_e_Idea_de_Negocio_Salud.md](Desarrollo_Proyecto_e_Idea_de_Negocio_Salud.md)).*

---

## 8. Lista de verificación antes de presentar (Sección 7 del Manual)

| Ítem de verificación del manual | Estado | Sustento verificable en esta entrega |
|---|---|---|
| El problema, los objetivos y el resultado final están alineados. | `[x] Cumplido` | Trazabilidad directa entre Apartados 1, 2, 4 y 6 sobre asignación segura de turnos. |
| Todos los apartados de la estructura están desarrollados y tienen evidencia. | `[x] Cumplido` | 7 apartados + 4 anexos (`docs/`) + 7 archivos de evidencia (`evidencias/`) + código (`pmv_turnos/`). |
| El producto responde al alcance realista del nivel Profesional. | `[x] Cumplido` | Incluye artefacto ejecutable, contraste de alternativas, pruebas de carga y seguridad proporcionales, gobierno de datos y decisión estratégica. |
| Las afirmaciones se apoyan en datos o fuentes identificables. | `[x] Cumplido` | Cada métrica remite a JSON/TXT fechado real y las citas conceptuales siguen normas APA 7.ª ed. |
| Las evidencias respetan derechos de uso, confidencialidad y autorizaciones. | `[x] Cumplido` | Uso exclusivo de datos sintéticos en Fase A, licencia MIT y consentimiento informado preparado para Fase B. |
| Se identifican límites del trabajo y aspectos que aún deben validarse. | `[x] Cumplido` | Límites de SQLite/memoria (`INC-002`, `INC-003`) y Fase B con usuarios humanos (`INC-004`) declarados abiertamente. |
| El documento es legible y contiene anexos localizables. | `[x] Cumplido` | Entregado en Markdown (`docs/`) y Word profesional (`entrega/Documento_Final_PMV_TurnoSeguro_Profesional.docx`). |
| Puedo explicar qué hice, qué hallé, qué no demostré y cuál es la siguiente decisión. | `[x] Cumplido` | Sintetizado en el Resumen Ejecutivo y en el Apartado 7. |

---

## 9. Consideraciones éticas, validación académica y transparencia

1. **Privacidad por diseño, credenciales y licencias:** El código fuente se publica bajo licencia **MIT** (`LICENSE`), no contiene secretos productivos codificados y aplica minimización de PII (`email_masked` + `email_hash`) y redacción en auditoría. Las credenciales de demostración se aíslan a modo local y se documenta explícitamente su desactivación antes de despliegue.
2. **Accesibilidad y seguridad básica antes de escalar:** Se verificaron controles OWASP fundamentales y accesibilidad estructural WCAG 2.1 AA previo a evaluar cualquier estrategia de escalamiento horizontal.
3. **Distinción rigurosa entre demostración, hipótesis y proyección:**
   - **Demostrado empíricamente:** Funcionamiento de la API/UI, 22/22 pruebas aprobadas, 90,25 % de cobertura real, rendimiento L1 (158,6 req/s, p95 = 264,55 ms), 0 sobreasignaciones en L2 y 100 % integridad/detección SHA-256.
   - **Hipótesis pendiente de validación humana:** Tasa de éxito sin apoyo y satisfacción SUS con usuarios reales en campo (Fase B).
   - **Proyección estratégica y financiera:** Estimación de comportamiento tras migrar a PostgreSQL + Redis (`v2.0`), beneficios de recordatorios *opt-in* (`BL-03`) y escenarios financieros SaaS Salud a 12 meses, punto de equilibrio (12 IPS/consultorios) y LTV/CAC de [Desarrollo_Proyecto_e_Idea_de_Negocio_Salud.md](Desarrollo_Proyecto_e_Idea_de_Negocio_Salud.md).
4. **Declaración de transparencia sobre uso asistido de IA:** En cumplimiento de la sección 9 del manual, se declara que se utilizaron herramientas de asistencia basadas en Inteligencia Artificial como apoyo en el diseño estructurado, generación de código base, automatización de pruebas y maquetación documental. Todo código fue ejecutado, depurado (incluyendo la corrección real de `INC-001`), validado mediante pruebas reproducibles en entorno local y revisado críticamente sin inventar fuentes bibliográficas ni fabricar resultados de sesiones con usuarios.

---

## 10. Referencias bibliográficas (Normas APA 7.ª edición)

- Bass, L., Clements, P., & Kazman, R. (2021). *Software architecture in practice* (4th ed.). Addison-Wesley Professional.
- Blank, S., & Dorf, B. (2012). *The startup owner's manual: The step-by-step guide for building a great company*. K&S Ranch.
- Congreso de la República de Colombia. (2012). *Ley Estatutaria 1581 de 2012, por la cual se dictan disposiciones generales para la protección de datos personales*. Diario Oficial No. 48.587.
- Grassi, P. A., Fenton, J. L., Newton, E. M., Perlner, R. A., Regenscheid, A. R., Burr, W. E., Richer, J. P., Lefkovitz, N. B., Danker, J. M., Choong, Y.-Y., Greene, K. K., & Theofanos, M. F. (2017). *Digital identity guidelines: Authentication and lifecycle management* (NIST Special Publication 800-63B). National Institute of Standards and Technology. https://doi.org/10.6028/NIST.SP.800-63b
- International Organization for Standardization. (2023). *Systems and software engineering — Systems and software Quality Requirements and Evaluation (SQuaRE) — Product quality model* (ISO/IEC 25010:2023).
- Osterwalder, A., & Pigneur, Y. (2010). *Business model generation: A handbook for visionaries, game changers, and challengers*. John Wiley & Sons.
- OWASP Foundation. (2021). *OWASP Top 10:2021 — The ten most critical web application security risks*. https://owasp.org/Top10/
- OWASP Foundation. (2021). *OWASP Application Security Verification Standard (ASVS) 4.0.3*. https://owasp.org/www-project-application-security-verification-standard/
- Presidencia de la República de Colombia. (2013). *Decreto 1377 de 2013, por el cual se reglamenta parcialmente la Ley 1581 de 2012*. Diario Oficial No. 48.834.
- Ries, E. (2011). *The lean startup: How today's entrepreneurs use continuous innovation to create radically successful businesses*. Crown Business.
- Sommerville, I. (2016). *Software engineering* (10th ed.). Pearson Education.
- World Wide Web Consortium (W3C). (2018). *Web Content Accessibility Guidelines (WCAG) 2.1*. https://www.w3.org/TR/WCAG21/
