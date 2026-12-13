# Desarrollo del Proyecto e Idea de Negocio: TurnoSeguro Salud (PMV — Nivel Profesional)

**Programa académico:** Ingeniería de Software · **Nivel:** Profesional · **Modalidad:** Producto Mínimo Viable (PMV)  
**Sector de aplicación:** Sector Salud (IPS ambulatorias, clínicas pequeñas y medianas, consultorios médicos/odontológicos y laboratorios clínicos)  
**Nombre del proyecto:** **TurnoSeguro Salud** — Plataforma web segura para la asignación de citas y turnos médicos con control anti-colisión, privacidad por diseño y auditoría criptográfica verificable.  
**Autor(es):** `[Nombre(s) y Apellido(s) del Estudiante]` · **Institución:** `[Nombre de la Institución Universitaria]` · **Fecha:** 12 de diciembre de 2026

> **Transparencia metodológica y ética (Sección 9 del Manual):** Este documento distingue explícitamente entre:
> - **Lo demostrado técnicamente en el PMV v1.0:** Flujo completo de autenticación, reserva/cancelación atómica, 0 sobreasignaciones en pruebas de carrera concurrente, 158,6 req/s (`p95 = 264,55 ms`), 22/22 pruebas automatizadas (90,25 % cobertura) e integridad criptográfica SHA-256, más el demo web interactivo para GitHub Pages.
> - **Lo planteado como hipótesis comercial/de uso por validar:** Adopción con pacientes y auxiliares reales (Fase B), entrevistas B2B a directores de IPS y tasa de conversión a planes pagos.
> - **Lo formulado como proyección financiera:** Precios SaaS, inversión inicial, escenarios a 12 meses y punto de equilibrio, construidos sobre supuestos explícitos (no representan ingresos reales actuales).

---

## 1. ¿Qué es el proyecto? Definición clara de TurnoSeguro Salud

**TurnoSeguro Salud** es una solución de software web diseñada específicamente para resolver uno de los cuellos de botella más críticos en la atención ambulatoria en salud: **la asignación, cancelación y trazabilidad segura de citas médicas en IPS pequeñas/medianas, consultorios y laboratorios clínicos**.

A diferencia de una agenda genérica o un formulario simple, el proyecto aborda el agendamiento en salud como un **sistema transaccional crítico con requisitos de seguridad, privacidad y accesibilidad**:

1. **Garantiza cero sobreasignaciones (exactitud ACID):** Impide que dos pacientes reserven simultáneamente el mismo consultorio, especialista y horario en picos de demanda (por ejemplo, al abrir agenda a las 7:00 a. m.).
2. **Aplica privacidad por diseño para datos en entorno de salud:** Minimiza los datos recolectados (nunca almacena diagnósticos ni historia clínica en el módulo de turnos), enmascara el correo del paciente, exige consentimiento explícito alineado con la **Ley Estatutaria 1581 de 2012** y protege las credenciales con algoritmos criptográficos robustos (`scrypt` + tokens firmados).
3. **Incorpora auditoría criptográfica verificable (SHA-256):** Cada acción relevante —registro de paciente, inicio de sesión, reserva de cita, intento fallido, cancelación, intento de cancelar la cita de otro paciente (IDOR) o creación de franjas por la IPS— queda encadenada mediante hashes SHA-256, permitiendo detectar de forma inmediata cualquier alteración retroactiva.
4. **Es accesible para todos los pacientes (WCAG 2.1 AA):** Diseñada con alto contraste, etiquetas semánticas, navegación por teclado y mensajes claros, pensando en adultos mayores y usuarios con baja alfabetización digital.

### Arquitectura dual del entregable (Demo GitHub Pages + Servidor Backend)
Para facilitar tanto la **demostración pública inmediata en la web** como la **evaluación técnica rigurosa de Ingeniería de Software**, el proyecto se entrega en dos modalidades completamente coherentes:

| Modalidad | Ubicación en el repositorio | Tecnología | Propósito principal |
|---|---|---|---|
| **1. Demo Web Interactivo (GitHub Pages)** | `site/` (publicado automáticamente vía `.github/workflows/deploy-pages.yml`) | HTML5 semántico, CSS3 WCAG 2.1 AA, JavaScript modular, `localStorage` y **Web Crypto API (`SHA-256` real en navegador)** | Permitir que docentes, jurados y potenciales clientes de IPS prueben el sistema **en vivo desde cualquier navegador** sin instalar nada: login de paciente/IPS, reserva/cancelación de citas, simulador de carrera concurrente anti-colisión, verificador SHA-256 con prueba de alteración y vista ejecutiva del negocio. |
| **2. Backend Profesional Completo (PMV Servidor)** | `pmv_turnos/` | Python 3.12, FastAPI, Uvicorn ASGI, SQLite 3 (modo WAL + índice único parcial ACID), `scrypt`, HMAC-SHA256 | Demostrar la ingeniería real de servidor: API REST `/api/v1/`, control de concurrencia en base de datos, protección OWASP, pruebas automatizadas (22/22, cobertura 90,25 %) y pruebas reales de carga en vivo (L1/L2). |

---

## 2. El problema real en el sector Salud

En Colombia y América Latina, miles de **IPS ambulatorias de primer nivel, consultorios médicos y odontológicos, centros de fisioterapia y laboratorios clínicos independientes** gestionan sus agendas de citas con herramientas informales (chats de WhatsApp, hojas de cálculo en Excel, libretas o formularios web sin autenticación). Esta práctica genera cinco impactos severos:

1. **Sobreasignación y congestión en salas de espera:** Cuando dos recepcionistas o dos canales (WhatsApp + formulario) asignan la misma franja médica, dos pacientes llegan al mismo consultorio. Esto genera retrasos en cascada durante toda la jornada, estrés en el personal de salud y reclamos formales (PQRSD).
2. **Pérdida de cupos por cancelaciones tardías (*No-Show*):** Si cancelar o liberar una cita exige llamar en horario restringido o esperar respuesta manual por chat, el paciente simplemente no asiste. El consultorio pierde capacidad instalada facturable y otros pacientes que necesitaban atención pierden el cupo.
3. **Exposición legal de datos personales en entorno de salud:** En Colombia, los datos relativos a la salud tienen naturaleza de **datos sensibles** bajo la **Ley 1581 de 2012** y el **Decreto 1377 de 2013**. Guardar listados de pacientes, correos o motivos de consulta en hojas compartidas sin control de acceso ni autorización verificable expone a la IPS a sanciones regulatorias y filtraciones.
4. **Ausencia de trazabilidad ante disputas y auditorías:** Ante una queja de un paciente (*«yo sí tenía cita confirmada»* o *«alguien canceló mi cita sin permiso»*) o una revisión interna de calidad/habilitación, las agendas informales carecen de una bitácora verificable e inalterable.
5. **Barreras de acceso para pacientes vulnerables:** Muchas plataformas genéricas están pensadas para reuniones corporativas en inglés o tienen bajo contraste y flujos complejos que excluyen a adultos mayores o personas con discapacidad visual/motora.

---

## 3. Usuarios objetivo y propuesta de valor en Salud

| Perfil de usuario | Dolor actual (*Pain*) | Qué resuelve TurnoSeguro Salud (*Gain*) |
|---|---|---|
| **Paciente / Usuario de salud** (adulto, cuidador, adulto mayor) | Llamadas sin respuesta, filas para pedir cita, temor a llegar y que el turno esté duplicado, dificultad para cancelar a tiempo. | Reserva autónoma en menos de 2 minutos desde computador o celular, comprobante único (`TS-XXXXXXXX`), cancelación en 1 clic y diseño accesible de alto contraste. |
| **Auxiliar de citas / Recepcionista de IPS** | Reprogramaciones manuales por citas chocadas, saturación de WhatsApp y reclamos en ventanilla sin evidencia. | Catálogo centralizado con bloqueo automático contra doble reserva, liberación instantánea de cupos cancelados y menor carga telefónica. |
| **Director Clínico / Coordinador de Calidad y TI** | Riesgo de sanciones por manejo informal de datos, pérdida de productividad por *no-show* y falta de indicadores confiables. | Cumplimiento por diseño de minimización de datos (sin diagnósticos en la agenda), métricas en tiempo real y bitácora auditable con verificación criptográfica SHA-256. |

### Declaración de propuesta de valor
> *Para IPS ambulatorias, clínicas pequeñas, consultorios y laboratorios que pierden pacientes, dinero y tranquilidad por sobreasignaciones, desorden en WhatsApp y falta de trazabilidad, **TurnoSeguro Salud** es una plataforma SaaS de agendamiento seguro que garantiza cero colisiones, privacidad por diseño (Ley 1581), accesibilidad WCAG 2.1 AA y auditoría criptográfica SHA-256, lista para operar en un día sin inversiones costosas en software hospitalario.*

---

## 4. Alcance funcional del PMV y delimitación explícita

### Funcionalidades incluidas (*In-Scope*)
- **Autenticación y control de acceso por roles (RBAC):** Perfiles diferenciados para **Paciente** y **Administrador IPS**, con política de contraseña robusta, bloqueo temporal tras intentos fallidos y protección contra cancelación de citas ajenas (anti-IDOR).
- **Consentimiento y minimización de datos de salud:** Aceptación explícita de política de tratamiento mínimo de datos en el registro; almacenamiento enmascarado del correo y prohibición explícita de registrar diagnósticos clínicos en notas de agenda.
- **Agenda por especialidades médicas:** Filtrado por estado (disponibles/asignadas) y especialidad (*Medicina General*, *Odontología General*, *Laboratorio Clínico*, *Pediatría*, *Psicología Clínica*).
- **Reserva atómica anti-colisión y comprobante:** Asignación protegida contra condiciones de carrera con código único de cita (`TS-*`) y cambio inmediato de estado de la franja.
- **Cancelación y recuperación automática de cupo:** El paciente puede liberar su cita con un clic, devolviendo inmediatamente la franja al estado `Disponible` para otro paciente.
- **Panel administrativo IPS y auditoría SHA-256:** Publicación de nuevas franjas médicas, tablero de indicadores operativos (ocupación, citas activas, intentos bloqueados) y botón de **verificación criptográfica de cadena SHA-256**.

### Exclusiones deliberadas del PMV (*Out-of-Scope*)
Para mantener el foco en la validación de hipótesis críticas sin sobredimensionar la versión inicial, el PMV **no incluye**: Historia Clínica Electrónica (HCE), generación de RIPS, facturación electrónica a EPS, interoperabilidad HL7/FHIR, telemedicina por video ni pasarela de copagos en línea. Estas integraciones se evalúan únicamente como módulos conectables en futuras fases si los clientes piloto lo demandan.

---

## 5. Idea de negocio: Modelo SaaS B2B para el sector Salud

### 5.1 Segmentación y mercado inicial (*Beachhead Market*)
El mercado objetivo se divide en dos oleadas progresivas para lograr tracción con bajo capital:

1. **Oleada 1 — *Beachhead Market* (Meses 1–6):**
   - **Consultorios odontológicos y médicos independientes (2 a 8 profesionales).**
   - **Laboratorios clínicos de barrio/regionales y centros de toma de muestras.**
   - **Servicios de salud y bienestar universitario (enfermería, psicología, medicina general en campus).**
   - *Por qué empezar aquí:* Ciclo de decisión corto (1–2 semanas con el propietario o coordinador), dolor agudo por agendas en WhatsApp/Excel y alta valoración de una herramienta en español, accesible y de bajo costo mensual.
2. **Oleada 2 — Expansión (Meses 6–12):**
   - **IPS ambulatorias pequeñas y medianas (1 a 5 sedes)**, centros de rehabilitación/fisioterapia y clínicas de optometría.

### 5.2 Análisis competitivo en el sector Salud
| Criterio | WhatsApp / Excel / Libreta | Agendas genéricas (Calendly / Google Calendar) | Directorios médicos (Doctoralia / portales) | Software HIS / ERP hospitalario | **TurnoSeguro Salud (Propuesta)** |
|---|---|---|---|---|---|
| **Cero colisiones en horas pico** | Muy bajo | Medio–Alto | Alto | Alto | **Alto (ACID verificado)** |
| **Propiedad de la relación con el paciente** | Propia (desordenada) | Propia | Compartida (marketplace con competidores) | Propia | **100 % propia de la IPS (marca limpia)** |
| **Auditoría criptográfica SHA-256** | No | No | No | Costosa / solo módulos enterprise | **Nativa desde el plan base** |
| **Privacidad por diseño (Ley 1581)** | Alto riesgo legal | Enfoque genérico | Términos de tercero | Alta (con consultoría) | **Nativa y especializada en minimización** |
| **Accesibilidad adultos mayores (WCAG AA)** | Baja | Media | Media | Baja en portales paciente | **Prioritaria y verificada** |
| **Costo mensual estimado por sede** | \$0 (alto costo en reproceso) | \$12–\$20 USD por médico | \$60–\$150+ USD por médico + comisiones | \$400–\$2.000+ USD + implementación | **\$0 piloto · \$49 Esencial · \$149 IPS Pro** |

### 5.3 Lienzo de Modelo de Negocio (*Business Model Canvas* — Sector Salud)
| Bloque | Definición para TurnoSeguro Salud |
|---|---|
| **1. Segmentos de clientes** | Consultorios médicos/odontológicos, laboratorios clínicos independientes, centros de salud universitarios e IPS ambulatorias pequeñas/medianas en Colombia y LATAM. |
| **2. Propuesta de valor** | Agendamiento médico web sin sobreasignaciones, accesible para adultos mayores, alineado con privacidad Ley 1581 y respaldado por auditoría criptográfica SHA-256 a precio SaaS asequible. |
| **3. Canales** | Demo interactivo público en GitHub Pages, pilotos gratuitos de 30 días, ventas consultivas locales a IPS/consultorios, alianzas con asociaciones odontológicas/médicas y consultores de habilitación en salud (Resolución 3100). |
| **4. Relación con clientes** | Configuración asistida inicial (*onboarding* de franjas y especialidades en < 2 horas), manual breve en español y soporte técnico por ticket/correo con SLA. |
| **5. Fuentes de ingresos** | Suscripciones SaaS recurrentes mensuales/anuales por sede (2 meses gratis en pago anual) + tarifa opcional de migración/capacitación inicial para IPS multi-sede. |
| **6. Recursos clave** | Núcleo de software verificado (FastAPI + SQLite WAL/PostgreSQL + auditoría SHA-256 + UI WCAG 2.1 AA), demo pública en GitHub Pages, suite automatizada de calidad y equipo de Ingeniería de Software. |
| **7. Actividades clave** | Validación con pacientes y auxiliares (Fase B), endurecimiento HTTPS/Docker (`v1.1`), notificaciones de recordatorio *opt-in* para reducir *no-show*, migración multi-tenant (`v2.0`) y captación B2B. |
| **8. Socios clave** | Proveedores cloud con cifrado en reposo/tránsito, servicios de correo/WhatsApp Business transaccional oficial (para recordatorios *opt-in* en v1.1), consultores de calidad en salud y centros de emprendimiento. |
| **9. Estructura de costos** | Infraestructura cloud gestionada, certificados TLS y respaldos cifrados, mensajería transaccional, mantenimiento de software/soporte y captación comercial focalizada. |

---

## 6. Estructura de precios, inversión inicial y viabilidad financiera (Proyección)

> **Recordatorio metodológico:** Todas las cifras monetarias de esta sección constituyen **proyecciones financieras de viabilidad** (tasa de referencia: **\$4.000 COP / USD**) sujetas a validación empírica en entrevistas B2B y pilotos reales.

### 6.1 Planes de suscripción SaaS para el sector Salud
| Plan | Precio mensual (USD) | Referencia mensual (COP) | Qué incluye para la IPS / Consultorio |
|---|---:|---:|---|
| **Consultorio Piloto** | **\$0** | **\$0** | 1 consultorio/profesional, hasta 150 citas/mes, auditoría SHA-256 (30 días), 1 usuario administrador. Diseñado para pruebas reales de 30 días. |
| **Clínica Esencial** | **\$49** | **\$196.000** | 1 sede, hasta 5 especialidades/consultorios, hasta 2.500 citas/mes, 5 auxiliares/operadores, auditoría SHA-256 (90 días), exportación CSV/JSON, consentimiento Ley 1581 y recordatorios correo *opt-in* (`v1.1`). |
| **IPS Multi-Sede Pro** | **\$149** | **\$596.000** | Hasta 5 sedes, citas ilimitadas (uso justo), retención de auditoría 365 días con anclaje externo *WORM* (`v2.0`), PostgreSQL + Redis dedicados, panel gerencial de ausentismo y soporte prioritario SLA. |

### 6.2 Inversión inicial estimada (Arranque esbelto — CAPEX Año 0)
El desarrollo del PMV v1.0 reduce drásticamente el capital requerido para iniciar operaciones comerciales:

| Concepto de inversión inicial (antes de lanzar v1.1 comercial) | Estimación USD | Estimación COP |
|---|---:|---:|
| Dominio corporativo (`turnosegurosalud.co/.com`), correo corporativo y configuración DNS/TLS | \$60 | \$240.000 |
| Revisión legal de Términos de Servicio, Política de Datos (Ley 1581) y plantilla DPA para IPS | \$300 | \$1.200.000 |
| Identidad visual ligera, material comercial para demostraciones y pauta piloto local | \$240 | \$960.000 |
| Reserva de contingencia de infraestructura cloud (3 primeros meses de operación piloto) | \$150 | \$600.000 |
| **Total inversión inicial estimada (sin contar horas fundadoras ya invertidas en el PMV)** | **\$750 USD** | **\$3.000.000 COP** |

### 6.3 Costos operativos mensuales (OPEX) y escenarios financieros a 12 meses
- **OPEX mensual estimado:** **\$350 USD/mes** en Meses 1–4 (fase piloto v1.1: nube \$35 + servicios \$15 + operación/soporte parcial \$250 + marketing \$50) y **\$750 USD/mes** en Meses 5–12 (operación comercial v1.1–v2.0: nube/BD \$110 + correo/monitoreo \$45 + operación/soporte \$450 + adquisición \$145).
- **ARPU ponderado proyectado (75 % Plan Esencial \$49 + 25 % Plan IPS Pro \$149):** **\$74 USD/cliente-mes**.
- **Margen bruto estimado (~85 %):** **\$63 USD/cliente-mes** (costo variable estimado en nube y notificaciones ≈ \$11 USD/cliente-mes).
- **Punto de equilibrio operativo mensual (*Break-Even*):** **12 consultorios/IPS pagos activos** en fase comercial (`$750 / $63 = 11,9 ≈ 12`).

| Escenario proyectado (Año 1) | IPS / Consultorios pagos (M12) | MRR proyectado (M12) | Ingreso acumulado Año 1 | OPEX acumulado Año 1 | Resultado operativo acumulado (Ingresos − OPEX) | Mes estimado de equilibrio mensual |
|---|---:|---:|---:|---:|---:|---|
| **Conservador** | 10 (8 Esencial + 2 Pro) | \$690 USD | \$3.830 USD | \$7.400 USD | -\$3.570 USD | Mes 13–14 |
| **Base (Objetivo)** | 18 (14 Esencial + 4 Pro) | \$1.282 USD | \$7.526 USD | \$7.400 USD | **+\$126 USD** | **Mes 9** (12 clientes · MRR \$888) |
| **Optimista** | 28 (20 Esencial + 8 Pro) | \$2.172 USD | \$12.715 USD | \$8.200 USD | **+\$4.515 USD** | **Mes 6** (12 clientes · MRR \$888) |

- **Economía unitaria objetivo (Hipótesis a validar):** CAC ≤ **\$220 USD** (*payback* ≈ 3,5 meses), *churn* mensual ≤ **4 %** (vida media 25 meses), LTV estimado **\$1.575 USD**, relación **LTV/CAC ≈ 7,1x**.

---

## 7. Marco normativo en Salud, riesgos específicos y estrategia de validación (90 días)

### 7.1 Salvaguardas regulatorias para el sector Salud (Colombia)
1. **Ley Estatutaria 1581 de 2012 y Decreto 1377 de 2013 (Datos sensibles):** TurnoSeguro Salud adopta una regla estricta de arquitectura: **el módulo de turnos jamás solicita ni almacena diagnósticos, síntomas ni historia clínica**, reduciendo el alcance a identificación mínima enmascarada, especialidad médica y fecha/hora. Cada IPS firma un Anexo de Procesamiento de Datos (DPA) como *Responsable* y TurnoSeguro actúa como *Encargado*.
2. **Separación respecto a Historia Clínica (Resolución 1995 de 1999):** El software se posiciona explícitamente como módulo de **gestión administrativa de citas**, evitando cargas regulatorias innecesarias de HCE mientras ofrece interoperabilidad futura vía API REST `/api/v1/`.
3. **Aporte a calidad y habilitación:** La bitácora SHA-256 y la accesibilidad WCAG 2.1 AA respaldan indicadores de oportunidad de citas, trazabilidad de cancelaciones y atención incluyente en auditorías internas de calidad.

### 7.2 Plan de avances integrados a 90 días (Producto + Negocio Salud)
| Fase | Avances de Producto (Ingeniería) | Avances de Negocio (Sector Salud) | Criterio de paso (*Gate*) |
|---|---|---|---|
| **Mes 1 (Días 1–30)** | Publicar Demo en GitHub Pages (`site/`), ejecutar Fase B de usabilidad con 8–12 usuarios (incluyendo adultos mayores/auxiliares) y empaquetar `v1.1` en Docker + HTTPS (`BL-04`). | Realizar **10 entrevistas de validación comercial** con administradores de consultorios, laboratorios e IPS usando el guion 7.3 y validar sensibilidad al precio (\$49/\$149 USD). | SUS real ≥ 75 + ≥ 6/10 entrevistados confirman dolor agudo + 2 acuerdos de piloto. |
| **Mes 2 (Días 31–60)** | Liberar `v1.1` con exportación firmada de auditoría, purga automática a 90 días (`BL-02`) y recordatorio por correo *opt-in* (`BL-03`) para reducir *no-show*. | Operar **2 a 3 pilotos gratuitos de 30 días** en consultorios/centros reales midiendo reducción de citas chocadas, tiempo ahorrado al auxiliar y NPS. | 0 incidentes de seguridad/colisiones en piloto + NPS operativo ≥ +40. |
| **Mes 3 (Días 61–90)** | Iniciar migración a **PostgreSQL + Redis multi-tenant** (`BL-05`) y monitoreo (`BL-06`) **únicamente si se valida conversión comercial**. | Convertir al menos **50 % de los pilotos** a plan pago o carta de intención (LOI) y formalizar contrato SaaS + DPA Ley 1581. | Primeros clientes pagos (MRR inicial) y decisión formal *Go/No-Go* hacia `v2.0`. |

### 7.3 Guion de entrevista de descubrimiento para directores de IPS y consultorios
1. ¿Cuántas citas ambulatorias atienden semanalmente y qué herramientas usan hoy para agendarlas y cancelarlas?
2. ¿Cuántas veces al mes ocurren cruces de citas, confusiones de consultorio o reclamos de pacientes por cambios no registrados?
3. ¿Qué porcentaje aproximado de pacientes no asiste (*no-show*) por dificultad para cancelar o reprogramar a tiempo?
4. ¿Cómo garantizan hoy el cumplimiento de protección de datos personales (Ley 1581) en las listas de agendamiento y el respaldo ante quejas?
5. *(Tras probar el demo en vivo en GitHub Pages)*: Si su IPS pudiera implementar este portal en menos de un día con garantía cero colisiones y auditoría verificable, ¿qué tanto valor le aporta (1–5) y cómo percibe los planes de \$196.000 COP/mes (Clínica Esencial) o \$596.000 COP/mes (IPS Multi-Sede)?
6. ¿Le interesaría participar en un piloto gratuito y controlado de 30 días con una de sus especialidades?

---

## 8. Qué incluye el Demo Interactivo en GitHub Pages (`site/`)

El sitio estático listo para desplegar en **GitHub Pages** integra en una sola experiencia limpia, rápida y accesible (WCAG 2.1 AA) cuatro módulos interactivos que permiten demostrar tanto el **PMV técnico** como la **idea de negocio en Salud**:

1. **Pestaña «Portal de Citas (Demo en Vivo)»:**
   - Acceso con un clic o credenciales para **Paciente** (`paciente.demo` / `SaludDemo#2026`) y **Administrador IPS** (`admin.ips` / `AdminSalud#2026`), además de registro real de nuevos pacientes con validación de contraseña robusta y consentimiento Ley 1581.
   - Catálogo de especialidades médicas (*Medicina General*, *Odontología General*, *Laboratorio Clínico*, *Pediatría*, *Psicología Clínica*), filtrado por especialidad/estado, reserva atómica con comprobante `TS-SALUD-*` y cancelación con liberación inmediata del cupo.
2. **Pestaña «Simulador de Concurrencia y Auditoría SHA-256»:**
   - **Prueba interactiva de carrera crítica:** Permite disparar 20 solicitudes simultáneas sobre la misma franja médica y observar cómo solo 1 paciente obtiene el turno y las 19 restantes reciben conflicto controlado (`409 Conflict`, 0 sobreasignaciones).
   - **Bitácora criptográfica real con `window.crypto.subtle.digest('SHA-256')`:** Muestra cada evento encadenado con `prev_hash -> entry_hash`, permite pulsar **«Verificar integridad SHA-256»** e incluye un botón educativo **«Simular alteración maliciosa»** para comprobar en vivo cómo el verificador detecta exactamente el registro alterado.
3. **Pestaña «Qué es el Proyecto y Negocio Salud»:**
   - Presentación visual ejecutiva del problema en salud, propuesta de valor, matriz competitiva, *Business Model Canvas*, planes SaaS (\$0 / \$49 / \$149 USD), calculadora interactiva de punto de equilibrio y plan de avances a 90 días.
4. **Pestaña «Evidencias del PMV Profesional»:**
   - Tablero resumido con los resultados reales verificados del backend FastAPI (`22/22` pruebas, `90,25 %` cobertura, `158,6 req/s`, `p95 = 264,55 ms`, `0` sobreasignaciones en L2) y enlace al código y documentación del repositorio.
