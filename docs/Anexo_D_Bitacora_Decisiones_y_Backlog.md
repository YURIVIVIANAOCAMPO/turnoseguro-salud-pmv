# Anexo D. Bitácora de Decisiones (ADRs), Decisión de Iteración y Backlog Priorizado

---

## D.1 Registro de Decisiones de Arquitectura (ADRs)

| ID | Fecha | Decisión | Alternativas descartadas | Justificación basada en criterio disciplinar | Impacto / Trade-off |
|---|---|---|---|---|---|
| **ADR-01** | 2026-12-12 | Usar **FastAPI + SQLite 3 (WAL)** para el PMV v1.0 | Django + PostgreSQL; Node + MongoDB | Permite entregar un artefacto 100 % ejecutable y reproducible sin servidores externos, con validación Pydantic v2 y transacciones ACID reales. | Requiere migrar la capa de persistencia a PostgreSQL antes de escalar a múltiples nodos (bajo acoplamiento gracias a `database.py`). |
| **ADR-02** | 2026-12-12 | Implementar reserva atómica combinando **`BEGIN IMMEDIATE` + control optimista `version` + índice único parcial `idx_unique_active_slot`** | Verificación solo en memoria de aplicación (`if available: insert`) | La verificación a nivel de aplicación es vulnerable a condiciones de carrera; la restricción en el motor ACID garantiza invariancia de cero sobreasignaciones. | Serializa las escrituras sobre turnos en SQLite; verificado aceptable en L2 (p95 = 226,33 ms, 0 errores). |
| **ADR-03** | 2026-12-12 | Autenticación con **`scrypt` + token HMAC-SHA256 en cookie `HttpOnly; SameSite=Lax` + encabezado anti-CSRF `X-Requested-With`** | Contraseñas SHA-256 simples; sesiones en servidor Redis desde v1.0 | `scrypt` resiste ataques offline con GPU/ASIC (estándar OWASP/NIST) y las cookies `HttpOnly` mitigan robo por XSS; el encabezado personalizado bloquea CSRF en mutaciones. | La lista de revocación en memoria (`_revoked_jtis`) limita v1.0 a 1 proceso (`INC-002`); migrable a Redis en v2.0. |
| **ADR-04** | 2026-12-12 | Bitácora de auditoría con **encadenamiento criptográfico SHA-256** dentro de la misma transacción de negocio | Logs en archivos `.log` planos | Evita desincronización entre negocio y auditoría y hace detectable cualquier alteración retroactiva de registros (`TS-09`). | Incrementa mínimamente el costo de escritura y exige orden secuencial; en entornos de altísima escala se deberá particionar por día/sede con anclaje externo. |
| **ADR-05** | 2026-12-13 | Instrumentar cobertura multihilo con **`threading.settrace`** (`INC-001`) | Mantener reporte incompleto de `trace` en hilo único (13,38 %) | `TestClient` ejecuta ASGI en hilos `anyio`; sin traza multihilo la métrica de cobertura subreportaba gravemente la ejecución real. | Permitió medir con transparencia una cobertura real de **90,25 % (472/523 sentencias)** sin dependencias externas. |

---

## D.2 Decisión formal de iteración (Continuar / Pivotar / Descartar)

- **Decisión adoptada:** **CONTINUAR E ITERAR hacia la versión `v1.1` (Piloto controlado con usuarios reales)**, manteniendo intacta la arquitectura de seguridad y concurrencia validada, y **condicionando la evolución productiva (`v2.0`)** a los hallazgos empíricos de adopción de la Fase B.
- **Sustento basado en evidencia:**
  1. **H2 (Rendimiento y concurrencia) — Validada técnicamente:** 158,6 req/s, p95 = 264,55 ms (< 500 ms), 0 % errores 5xx y 0 sobreasignaciones en 100 intentos de carrera crítica.
  2. **H3 (Seguridad y auditoría) — Validada técnicamente:** 11/11 pruebas OWASP/auditoría aprobadas, 90,25 % de cobertura real y 100 % de detección de manipulación SHA-256.
  3. **H1 (Uso y adopción) — Validada en flujo técnico y accesibilidad estructural, pero pendiente de validación humana:** No es ético ni riguroso declarar validación plena de adopción sin ejecutar la Fase B con 8–12 usuarios reales. Por ello la decisión correcta no es escalar prematuramente ni descartar, sino **iterar con un piloto de campo acotado**.

---

## D.3 Backlog priorizado por Valor vs. Esfuerzo para la siguiente versión

Escala: **Valor** (1–5, donde 5 = máximo impacto en adopción, seguridad o sostenibilidad) y **Esfuerzo** (1–5, donde 1 = bajo esfuerzo y 5 = alto esfuerzo). **Índice de prioridad = Valor / Esfuerzo**.

| Prioridad | ID | Cambio propuesto | Versión destino | Dimensión | Valor (1-5) | Esfuerzo (1-5) | Razón V/E | Justificación |
|---|---|---|---|---|---|---|---|---|
| **1** | **BL-01** | Ejecutar piloto de usabilidad Fase B (8–12 usuarios, tareas U-01..U-04 y cuestionario SUS) y ajustar micro-copys/flujo según fricciones reales. | **v1.1** | Adopción / UX | 5 | 2 | **2,50** | Cierra la brecha empírica de H1 antes de invertir en infraestructura de escalamiento. |
| **2** | **BL-02** | Exportación firmada de reportes de auditoría (CSV/JSON) y tarea programada de archivado/purga según retención de 90 días. | **v1.1** | Gobierno de datos | 4 | 2 | **2,00** | Materializa operativamente la política de retención definida en `config.py`. |
| **3** | **BL-03** | Notificación desacoplada de confirmación y recordatorio de turno (correo transaccional opcional con *opt-in* explícito). | **v1.1** | Adopción | 4 | 2 | **2,00** | Reduce inasistencias (*no-show*) sin almacenar PII adicional innecesaria si se usa cola efímera. |
| **4** | **BL-04** | Despliegue con proxy inverso TLS (HTTPS obligatorio, HSTS, `TURNOSEGURO_COOKIE_SECURE=true`) y gestión externa de secretos. | **v1.1** | Seguridad | 5 | 3 | **1,67** | Requisito indispensable para salir de entorno local a piloto en red institucional. |
| **5** | **BL-05** | Migrar persistencia a **PostgreSQL** (`SELECT ... FOR UPDATE`) y estado efímero (revocación + rate limit) a **Redis** (`INC-002`, `INC-003`). | **v2.0** | Escalabilidad | 5 | 4 | **1,25** | Elimina los límites de un solo nodo y habilita escalamiento horizontal multi-worker. |
| **6** | **BL-06** | Integración con observabilidad (Prometheus/OpenTelemetry) y anclaje periódico del hash raíz de auditoría en almacenamiento externo inmutable (*WORM*). | **v2.0** | Calidad / Auditoría | 4 | 4 | **1,00** | Fortalece detección ante compromiso total del servidor y monitoreo continuo de SLOs. |

---

## D.4 Propuesta de hoja de ruta de evolución

- **v1.0 (Entregada y verificada técnicamente):** PMV funcional completo, seguridad OWASP básica, auditoría SHA-256, accesibilidad WCAG 2.1 AA, 22 pruebas automatizadas (90,25 % cobertura) y carga/concurrencia L1/L2 en entorno local.
- **v1.1 (Siguiente iteración — 3 a 4 semanas):** Ejecución del piloto humano Fase B (`BL-01`), HTTPS + endurecimiento de despliegue (`BL-04`), archivado/exportación de auditoría (`BL-02`) y mejoras UX derivadas de las sesiones reales.
- **v2.0 (Escalamiento organizacional — condicionado a éxito de v1.1):** Migración PostgreSQL + Redis (`BL-05`), soporte multi-sede/capacidad configurable, observabilidad y anclaje externo de auditoría (`BL-06`).
