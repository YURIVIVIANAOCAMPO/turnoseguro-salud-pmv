# Anexo A. Ficha Editable de Inicio, Fichas de Hipótesis y Matriz de Riesgos

> **Nota sobre marcadores editables:** Los campos entre corchetes (`[...]`) corresponden a datos personales e institucionales que el estudiante debe completar antes de la radicación oficial.

---

## A.1 Ficha editable para iniciar el proyecto (Sección 8 del Manual)

| Campo | Registro del estudiante |
|---|---|
| **Tema / título provisional** | TurnoSeguro Salud PMV: Módulo web de asignación segura de citas médicas en IPS y consultorios con autenticación, control atómico de concurrencia y auditoría criptográfica mínima |
| **Programa / Nivel / Modalidad** | Ingeniería de Software · Nivel Profesional · Producto Mínimo Viable (PMV) |
| **Autor(es)** | `[Nombre(s) y Apellido(s) del Estudiante]` — Código/ID: `[Número de identificación]` |
| **Institución / Facultad** | `[Nombre de la Institución Universitaria — Facultad / Escuela de Ingeniería]` |
| **Problema / usuario u organización** | Pacientes, auxiliares de agenda y directores de IPS ambulatorias, consultorios y laboratorios clínicos que enfrentan sobreasignación de citas en horas pico, pérdidas de cupo por *no-show*, riesgos de protección de datos en salud (Ley 1581 de 2012) y ausencia de trazabilidad verificable ante reclamos. |
| **Pregunta / hipótesis / objetivo** | **Objetivo:** Diseñar, construir y validar técnicamente un PMV de asignación segura de turnos que verifique uso del flujo extremo a extremo, rendimiento bajo concurrencia (0 sobreasignaciones, latencia p95 < 500 ms) y controles proporcionales de autenticación y auditoría íntegra SHA-256. |
| **Producto final concreto** | Artefacto web ejecutable (`pmv_turnos/`, FastAPI + SQLite WAL + UI accesible WCAG 2.1 AA), repositorio Git con historial de iteraciones, batería automatizada de pruebas (funcionales, seguridad OWASP, accesibilidad y carga/concurrencia), evidencias fechadas, documento final y anexos. |
| **Datos, fuentes y permisos necesarios** | Datos sintéticos de demostración local (sin PII real de terceros) para la Fase A técnica. Para la Fase B con participantes humanos se incluye formato de consentimiento informado y política de anonimización en el Anexo C. Fuentes técnicas normativas: OWASP, NIST SP 800-63B, W3C WCAG 2.1, ISO/IEC 25010 y literatura de Ingeniería de Software. |
| **Cómo verificaré el resultado** | Fase A (ejecutada): 22 pruebas automatizadas (`unittest`), medición de cobertura real (`trace` + AST), prueba de carga mixta L1 (25 usuarios, 250 req) y prueba de contención crítica L2 (100 intentos concurrentes sobre 5 turnos) + verificación criptográfica SHA-256. Fase B (protocolizada para piloto): prueba moderada con 8–12 usuarios, tasa de éxito sin apoyo y escala SUS. |
| **Docente / acompañante y acuerdos** | `[Nombre del Docente / Director de Opción de Grado]` — Acuerdos de revisión y cronograma: `[Completar según calendario institucional]`. |

---

## A.2 Fichas de hipótesis priorizadas y criterios de éxito

Cada indicador declara explícitamente **unidad, fuente, periodo y límites**, conforme al apartado 5 del manual del nivel Profesional.

### Hipótesis H1 — Usabilidad y eficacia del flujo extremo a extremo con autenticación
- **Enunciado comprobable:** Si los usuarios solicitantes acceden mediante autenticación segura (`scrypt` + sesión `HttpOnly`) a una interfaz web accesible (WCAG 2.1 AA) con catálogo filtrado de franjas y confirmación inmediata con código de referencia, entonces podrán completar el ciclo de registro/acceso, reserva y cancelación sin errores de flujo ni pérdida de integridad del estado del turno.
- **Riesgo principal asociado:** Fricción por política de contraseña robusta (mín. 10 caracteres + complejidad) o ambigüedad visual que incremente abandonos durante la adopción inicial.
- **Indicadores de éxito:**
  - **M1.1 (Técnico — Fase A):** Tasa de éxito en pruebas funcionales extremo a extremo y auditoría estática WCAG 2.1 AA ≥ **100 %** (unidad: `%` de casos aprobados; fuente: `evidencias/reporte_pruebas_funcionales_seguridad.json`; periodo: ejecución del 2026-12-13; límite: valida lógica de servidor y conformidad estructural HTML/ARIA, no sustituye percepción subjetiva de usuarios reales).
  - **M1.2 (Piloto humano — Fase B, pendiente de campo):** Tasa de finalización sin apoyo ≥ **85 %** y puntaje SUS ≥ **75/100** (unidad: `%` y puntos 0–100; fuente: registro de sesiones del Anexo C; periodo: piloto proyectado de 1 semana con 8–12 usuarios; límite: muestra acotada no generalizable estadísticamente a población nacional).

### Hipótesis H2 — Rendimiento y exactitud ACID bajo carga concurrente
- **Enunciado comprobable:** Si la reserva de turnos utiliza transacciones serializadas (`BEGIN IMMEDIATE`), control optimista por versión e índice único parcial sobre reservas activas (`idx_unique_active_slot`) sobre SQLite en modo WAL, entonces el PMV soportará ráfagas de hasta 25 usuarios concurrentes con latencia p95 < **500 ms**, tasa de errores HTTP 5xx = **0 %** y **0 sobreasignaciones** bajo contención directa.
- **Riesgo principal asociado:** Contención de bloqueo de escritura (*database is locked*) o degradación severa de latencia al combinar escritura transaccional con encadenamiento secuencial de auditoría SHA-256.
- **Indicadores de éxito:**
  - **M2.1:** Latencia percentil 95 (`p95`) < **500 ms** en carga mixta L1 y contención L2 (unidad: milisegundos `ms`; fuente: `evidencias/reporte_pruebas_carga.json`; periodo: ejecución en vivo del 2026-12-13; límite: medición en entorno local de 1 nodo Uvicorn sin latencia WAN/TLS externa).
  - **M2.2:** Tasa de errores internos HTTP 5xx = **0 %** y sobreasignaciones = **0** en 5 rondas × 20 competidores simultáneos (unidad: `%` y conteo entero de reservas duplicadas; fuente: `evidencias/reporte_pruebas_carga.json`; periodo: 2026-12-13; límite: válido hasta carga moderada de un solo proceso; escalamiento multinodo requiere PostgreSQL).

### Hipótesis H3 — Seguridad proporcional, gobierno de datos y auditoría íntegra
- **Enunciado comprobable:** Si el módulo aplica controles básicos OWASP (hash `scrypt`, bloqueo por fuerza bruta, RBAC, validación anti-IDOR, protección anti-CSRF, consultas parametrizadas, encabezados CSP/seguridad) junto con minimización de PII y bitácora encadenada SHA-256, entonces bloqueará intentos de acceso indebido e inyección y detectará el **100 %** de alteraciones no autorizadas sobre los registros de auditoría.
- **Riesgo principal asociado:** Exposición accidental de datos sensibles (contraseñas, correos, tokens) en logs o ruptura de la cadena de auditoría bajo escrituras concurrentes.
- **Indicadores de éxito:**
  - **M3.1:** Aprobación del **100 %** de pruebas proporcionales de seguridad OWASP y privacidad (TS-01 a TS-11) y cobertura de sentencias ejecutables ≥ **80 %** sobre `app/` (unidad: `%`; fuente: `evidencias/reporte_pruebas_funcionales_seguridad.json` y `reporte_cobertura.json`; periodo: 2026-12-13; límite: no reemplaza una prueba de penetración externa por terceros ni certificación formal ISO 27001).
  - **M3.2:** Integridad de la cadena SHA-256 = **100 % válida** tras carga concurrente y **detección exacta** (`valid = False`, `broken_at_id` identificado) ante alteración directa en base de datos (unidad: booleano + ID detectado; fuente: `TS-09` y `reporte_pruebas_carga.json`; periodo: 2026-12-13; límite: requiere respaldo externo *off-site* o firma asimétrica en v2.0 para evitar reemplazo completo de la tabla por un atacante con acceso root al servidor).

---

## A.3 Matriz de riesgos priorizados (Adopción, Calidad, Gobierno de Datos y Escalabilidad)

| ID | Dimensión | Riesgo identificado | Probabilidad | Impacto | Severidad | Estrategia de mitigación en PMV v1.0 | Verificación / Estado |
|---|---|---|---|---|---|---|---|
| **R-01** | **Calidad / Integridad** | Doble asignación (sobreasignación) de un mismo turno por condiciones de carrera en horas pico. | Alta | Crítico | **Crítica** | Transacción `BEGIN IMMEDIATE` + control de versión optimista + índice único parcial SQL `idx_unique_active_slot WHERE status='CONFIRMED'`. | **Mitigado y probado** (0 sobreasignaciones en L2). |
| **R-02** | **Seguridad** | Suplantación de identidad, fuerza bruta, IDOR (cancelar turno ajeno) o escalamiento de privilegios. | Alta | Alto | **Crítica** | Hash `scrypt` con sal aleatoria, bloqueo temporal tras 5 fallos (HTTP 423), RBAC estricto, verificación de titularidad en cancelación y rate limiting. | **Mitigado y probado** (TS-01 a TS-08, TS-11). |
| **R-03** | **Gobierno de datos** | Exposición de PII (correos/contraseñas) en tablas o logs, o alteración retroactiva de auditoría. | Media | Alto | **Alta** | Enmascaramiento de correo + huella HMAC-SHA256, consentimiento explícito, redacción `[REDACTED]` en logs, retención de 90 días y cadena SHA-256 verificable. | **Mitigado y probado** (TF-02, TS-09, TS-10). |
| **R-04** | **Adopción / UX** | Abandono de usuarios por requisitos estrictos de contraseña o barreras de accesibilidad. | Media | Medio | **Media** | Mensajes de ayuda claros (`aria-describedby`), contraste WCAG AA, navegación por teclado, flujo en 2 pasos (filtrar -> reservar) y código de confirmación inmediato. | **Validado técnicamente** (TA-01..TA-03); **pendiente validación humana** (Fase B). |
| **R-05** | **Escalabilidad inicial** | Cuello de botella por escritor único en SQLite y revocación/rate-limit en memoria al pasar a múltiples instancias. | Media (en crecimiento) | Alto (en producción) | **Media** | Modo WAL + `busy_timeout=10s` para el PMV de 1 nodo; separación limpia en capas (`database.py`, `security.py`) para migrar a PostgreSQL y Redis en v2.0. | **Límite documentado** (`INC-002`, `INC-003`; backlog v2.0). |
