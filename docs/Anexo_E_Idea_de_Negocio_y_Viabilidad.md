# Anexo E. Desarrollo de la Idea de Negocio, Modelo SaaS y Plan de Avances Comerciales — TurnoSeguro

**Programa:** Ingeniería de Software · **Nivel:** Profesional · **Modalidad:** Producto Mínimo Viable (PMV)  
**Producto:** **TurnoSeguro** — Plataforma SaaS de asignación segura de turnos con garantía cero colisiones y auditoría criptográfica verificable.  
**Fecha de elaboración:** 12 de diciembre de 2026

> **Nota de rigor metodológico y ética (Sección 9 del Manual):** En este anexo se distinguen estrictamente tres categorías de información:
> 1. **Capacidad demostrada en el PMV v1.0:** Funcionalidades, rendimiento (158,6 req/s, `p95 = 264,55 ms`, 0 sobreasignaciones), seguridad OWASP, privacidad por diseño e integridad SHA-256 ya verificadas técnicamente.
> 2. **Hipótesis de negocio por validar:** Disposición a pagar (*Willingness to Pay*), tasa de conversión piloto -> suscripción y adopción en usuarios reales (Fase B / pilotos B2B).
> 3. **Proyecciones financieras y de mercado:** Escenarios estimados a 12 meses construidos sobre supuestos explícitos y transparentes; no constituyen ventas ni ingresos históricos.

---

## E.1 Visión de negocio, problema de mercado y oportunidad

### 1. Concepto central de la idea de negocio
**TurnoSeguro** evoluciona el PMV técnico en un **servicio SaaS B2B (*Software as a Service*)** especializado en organizaciones de atención presencial o híbrida que necesitan asignar citas y turnos de manera **confiable, auditable, accesible y respetuosa de los datos personales**, sin asumir los altos costos de plataformas corporativas de gestión de filas ni los riesgos operativos y legales de operar con hojas de cálculo, formularios abiertos o agendas genéricas.

### 2. Dolor operativo y económico del mercado objetivo
En Colombia y América Latina, miles de oficinas universitarias, IPS pequeñas y medianas, consultorios, centros de atención ciudadana, notarías y PYMEs de servicios aún gestionan turnos mediante WhatsApp, hojas de cálculo compartidas o herramientas genéricas sin trazabilidad auditable. Esto genera cuatro costos concretos:
- **Costos por sobreasignación y reproceso:** Cuando dos personas reciben el mismo horario en horas pico, el personal administrativo pierde tiempo reprogramando citas manualmente y la organización deteriora su reputación.
- **Vulnerabilidad ante reclamos y auditorías:** Sin una bitácora íntegra que pruebe quién reservó, modificó o canceló un turno, las disputas se resuelven sin evidencia verificable.
- **Riesgo regulatorio en protección de datos personales:** Almacenar correos, teléfonos y datos de usuarios en archivos sin control de acceso ni consentimiento verificable expone a la entidad a incumplimientos de la **Ley 1581 de 2012** (Colombia) y normativas equivalentes en la región.
- **Exclusión digital:** Interfaces no accesibles dificultan la autogestión de adultos mayores o personas con discapacidad, trasladando la carga de vuelta a la ventanilla física o línea telefónica.

### 3. Oportunidad estratégica
Existe una brecha clara entre dos extremos del mercado:
- **Extremo informal/gratuito** (Google Forms, Excel, WhatsApp): bajo costo inicial, pero cero control de concurrencia, cero auditoría y alto riesgo de fuga de datos.
- **Extremo *enterprise*** (suites hospitalarias o sistemas globales de turnos físicos): completos, pero con costos de licenciamiento, hardware e implementación fuera del alcance de PYMEs, dependencias universitarias y entidades locales.

**TurnoSeguro** se posiciona en el espacio intermedio de alto valor: **agendamiento web liviano, despliegue rápido, precio mensual predecible y garantías de ingeniería de nivel profesional** (cero sobreasignaciones ACID, seguridad OWASP, privacidad por diseño, accesibilidad WCAG 2.1 AA y auditoría verificable SHA-256).

---

## E.2 Segmentos de clientes, *Beachhead Market* y perfiles clave

### 1. Mercado playa de desembarco (*Beachhead Market* — primeros 6 meses)
En lugar de atacar todos los sectores simultáneamente, la estrategia prioriza **dos segmentos con alta sensibilidad a trazabilidad, picos de demanda y presupuesto acotado**:

| Prioridad | Segmento objetivo | Ejemplos concretos | Dolor dominante | Por qué es ideal como *Early Adopter* |
|---|---|---|---|---|
| **1 (Primario)** | **Instituciones de Educación Superior y Centros de Atención Local** | Oficinas de registro académico, bienestar universitario, consultorios jurídicos universitarios, centros de soporte TI, secretarías municipales pequeñas. | Picos extremos de demanda en matrículas/trámites, exigencia de accesibilidad y auditoría institucional. | Decisión ágil a nivel de dependencia/piloto, volumen ideal para v1.1 (200–3.000 turnos/mes por sede) y alta valoración de evidencia auditable. |
| **2 (Secundario)** | **IPS pequeñas, consultorios y firmas de servicios profesionales** | Clínicas odontológicas, laboratorios clínicos independientes, centros de terapia, despachos contables/legales. | Sobreasignación, pérdida de citas (*no-show*) y cumplimiento de protección de datos (Ley 1581). | Clara disposición a pagar suscripción mensual si reduce reprocesos administrativos y mejora puntualidad. |

### 2. Perfiles clave (*Buyer Persona* vs. *User Persona*)
- **Decisor de compra (*Buyer Persona*):** Coordinador Administrativo, Jefe de Atención al Usuario o Líder de TI en entidad mediana (20–250 colaboradores). Busca reducir quejas y tiempos muertos con una solución que no requiera un equipo grande de infraestructura ni comprometa la seguridad de datos.
- **Operador diario:** Auxiliar de agenda o administrador de sede que crea franjas, atiende cancelaciones y consulta respaldos cuando surge una reclamación.
- **Usuario final:** Ciudadano, estudiante o paciente que exige reservar en menos de 2 minutos desde computador o móvil, con confirmación inmediata y sin barreras de accesibilidad.

---

## E.3 Propuesta de valor y análisis competitivo

### 1. Declaración de propuesta de valor
> *Para oficinas institucionales, universidades y centros de servicios que sufren colisiones de citas, reprocesos y reclamos sin respaldo, **TurnoSeguro** es una plataforma SaaS de asignación segura de turnos que garantiza cero sobreasignaciones, privacidad por diseño y auditoría criptográfica verificable SHA-256 en minutos, a una fracción del costo de las suites corporativas.*

### 2. Matriz comparativa competitiva (Análisis disciplinar)
| Criterio de evaluación | Gestión manual (Excel / WhatsApp / Forms) | Agendas genéricas globales (p. ej., Calendly / Bookings) | Suites *Enterprise* de filas (p. ej., Qmatic / ACF) | **TurnoSeguro SaaS (Propuesta)** |
|---|---|---|---|---|
| **Control atómico anti-colisión en ráfagas** | Nulo / propenso a error humano | Bueno para calendarios individuales | Muy alto | **Alto (verificado: 0 colisiones en L2)** |
| **Auditoría criptográfica verificable (SHA-256)** | Inexistente | Logs básicos sin cadena de integridad | Disponible en planes corporativos altos | **Nativa desde el plan base (verificada en TS-09)** |
| **Privacidad por diseño (enmascaramiento + consentimiento)** | Bajo / alto riesgo legal | Estándar general (enfoque EE. UU./UE) | Configurable con consultoría | **Nativa y alineada a Ley 1581 / minimización PII** |
| **Accesibilidad WCAG 2.1 AA en español** | Baja / inconsistente | Media–Alta | Variable según personalización | **Estructural verificada (TA-01..TA-03)** |
| **Tiempo de puesta en marcha** | Inmediato (frágil) | Rápido (horas) | Semanas o meses + hardware | **Rápido (despliegue web ligero sin hardware)** |
| **Precio referencial mensual (por sede)** | \$0 (alto costo oculto en horas-hombre) | \$10–\$20 USD/usuario (escala caro por operadores) | \$300–\$1.500+ USD/mes + implementación | **\$0 piloto · \$49 USD Estándar · \$149 USD Institucional** |

---

## E.4 Lienzo de Modelo de Negocio (*Business Model Canvas*)

| Bloque del Canvas | Definición concreta para TurnoSeguro |
|---|---|
| **1. Segmentos de clientes** | (1) Dependencias universitarias y oficinas de trámites locales (*beachhead*); (2) IPS pequeñas, consultorios y firmas de servicios profesionales B2B en Colombia/LATAM. |
| **2. Propuesta de valor** | Asignación web de turnos **cero colisiones** (control ACID), **auditoría verificable SHA-256**, **privacidad por diseño** (Ley 1581), **accesibilidad WCAG 2.1 AA** y puesta en marcha rápida a costo SaaS predecible. |
| **3. Canales** | Pilotos directos B2B en universidades y entidades locales, demostración interactiva web, alianzas con consultores TI/calidad, posicionamiento orgánico (SEO/LinkedIn) y referidos institucionales. |
| **4. Relación con clientes** | *Onboarding* asistido en piloto gratuito (30 días), autoservicio guiado con manual breve y soporte técnico por correo/ticket con SLA según plan. |
| **5. Fuentes de ingresos** | Suscripción mensual/anual recurrente por sede (*SaaS tiered pricing*): Plan Piloto (\$0), Plan Estándar (\$49 USD/mes), Plan Institucional (\$149 USD/mes) + servicio opcional de configuración/integración inicial (*setup fee* puntual en plan institucional). |
| **6. Recursos clave** | Código propietario/base del PMV (FastAPI + motor ACID + auditoría SHA-256 + UI WCAG 2.1 AA), suite automatizada de calidad/seguridad, documentación de cumplimiento de datos y equipo fundador de Ingeniería de Software. |
| **7. Actividades clave** | Evolución del producto (v1.1 piloto HTTPS -> v2.0 PostgreSQL/Redis multi-tenant), validación con usuarios reales (Fase B), gestión comercial de pilotos, monitoreo de seguridad/SLOs y soporte al cliente. |
| **8. Socios clave** | Proveedores de infraestructura *cloud* gestionada (VPS/PaaS con TLS y PostgreSQL), pasarela transaccional de correo/notificaciones (*opt-in*), oficinas de emprendimiento universitario y consultores de protección de datos/calidad. |
| **9. Estructura de costos** | Costos fijos bajos al inicio: servidor *cloud* + BD gestionada + respaldos, dominio y certificados TLS, correo transaccional, horas de desarrollo/mantenimiento y gastos de adquisición comercial (demostraciones y marketing digital acotado). |

---

## E.5 Modelo de ingresos, estructura de precios y proyección financiera (12 meses)

> **Advertencia metodológica:** Las cifras de esta sección son **estimaciones y proyecciones financieras** construidas con tasa de cambio referencial de **\$4.000 COP / USD** para evaluar la viabilidad económica inicial del modelo SaaS. No representan ingresos reales ni compromisos contractuales vigentes.

### 1. Estructura de planes SaaS propuesta
| Plan | Precio mensual (USD) | Referencia mensual (COP) | Alcance funcional incluido | Segmento objetivo |
|---|---:|---:|---|---|
| **Piloto / Académico** | \$0 | \$0 | 1 sede, hasta 200 turnos/mes, autenticación segura, auditoría SHA-256 (30 días), 1 administrador. | Validación inicial, pilotos de 30 días y dependencias académicas de prueba. |
| **Estándar PYME** | \$49 | \$196.000 | 1 sede, hasta 3.000 turnos/mes, 5 operadores, auditoría SHA-256 (90 días), exportación CSV/JSON, notificaciones correo *opt-in* (v1.1), HTTPS dedicado. | Consultorios, oficinas universitarias, notarías y PYMEs de servicios. |
| **Institucional Pro** | \$149 | \$596.000 | Hasta 5 sedes, turnos ilimitados (uso justo), auditoría con retención 365 días y anclaje externo *WORM* (v2.0), PostgreSQL/Redis dedicado, soporte prioritario SLA. | Instituciones educativas multicampus, IPS medianas y entidades municipales. |

### 2. Supuestos de estructura de costos mensuales proyectados (Año 1 — operación esbelta *bootstrapped*)
| Rubro de costo | Meses 1–4 (Piloto v1.1) | Meses 5–12 (Operación comercial v1.1–v2.0) | Detalle técnico |
|---|---:|---:|---|
| Infraestructura *cloud* (servidor + BD + respaldos + TLS) | \$35 USD | \$110 USD | Instancia gestionada + PostgreSQL/Redis + almacenamiento de respaldos cifrados. |
| Servicios de terceros (correo transaccional + dominio + monitoreo) | \$15 USD | \$45 USD | Envío de confirmaciones *opt-in*, alertas de disponibilidad y dominio. |
| Mantenimiento técnico, soporte y operación (dedicación parcial inicial) | \$250 USD | \$450 USD | Asignación operativa mínima para soporte, parches de seguridad y evolución. |
| Adquisición comercial / marketing B2B acotado | \$50 USD | \$145 USD | Material de demos, campañas segmentadas y visitas a clientes piloto. |
| **Costo operativo mensual total estimado (OPEX)** | **\$350 USD** | **\$750 USD** | Equivalente aproximado: \$1,4M COP (M1–M4) a \$3,0M COP (M5–M12). |

### 3. Proyección de escenarios a 12 meses y punto de equilibrio (*Break-Even*)
- **ARPU ponderado supuesto (mezcla 75 % Plan Estándar \$49 + 25 % Plan Institucional \$149):** **\$74 USD / cliente-mes**.
- **Margen bruto SaaS estimado:** ~**85 %** (costo variable incremental por cliente en nube y notificaciones ≈ \$11 USD/mes).
- **Punto de equilibrio operativo (*Break-Even*) en fase comercial (OPEX \$750 USD/mes):**
  $$\text{Clientes en equilibrio} = \frac{\$750}{\$74 - \$11} \approx 11,9 \rightarrow \mathbf{12\text{ clientes pagos activos}}$$
  *(En fase piloto inicial con OPEX de \$350 USD/mes, el punto de equilibrio se alcanza con **6 clientes pagos**).*

| Escenario proyectado (Mes 12) | Clientes pagos activos (M12) | MRR proyectado (M12) | Ingreso acumulado Año 1 | OPEX acumulado Año 1 | Resultado neto acumulado (Ingresos − OPEX) | Mes estimado de equilibrio operativo mensual |
|---|---:|---:|---:|---:|---:|---|
| **Conservador** | 10 clientes (8 Estándar + 2 Pro) | \$690 USD | \$3.830 USD | \$7.400 USD | -\$3.570 USD | Mes 13–14 |
| **Base (Objetivo)** | 18 clientes (14 Estándar + 4 Pro) | \$1.282 USD | \$7.526 USD | \$7.400 USD | **+\$126 USD** | **Mes 9** (12 clientes · MRR \$888) |
| **Optimista** | 28 clientes (20 Estándar + 8 Pro) | \$2.172 USD | \$12.715 USD | \$8.200 USD | **+\$4.515 USD** | **Mes 6** (12 clientes · MRR \$888) |

### 4. Indicadores objetivo de economía unitaria (*Unit Economics* — Hipótesis a validar en v1.1)
- **ARPU objetivo:** \$74 USD/mes.
- **CAC objetivo (venta consultiva ligera + pilotos universitarios/referidos):** ≤ \$220 USD por cliente pago.
- **Período de recuperación del CAC (*CAC Payback*):** ~3,5 meses (sobre margen bruto de \$63 USD/mes).
- **Retención proyectada (*churn* mensual ≤ 4 % -> vida media 25 meses):** **LTV estimado ≈ \$1.575 USD**, con relación **LTV / CAC ≈ 7,1x** (umbral saludable SaaS B2B ≥ 3,0x).

---

## E.6 Estrategia *Go-To-Market* (GTM) y plan de validación comercial

Para evitar construir funcionalidades sin demanda real, el despliegue comercial sigue un proceso de validación en tres pasos acoplado a las versiones del software:

1. **Etapa 1 — Validación de Problema y Usabilidad (Días 1–30 · PMV v1.0 -> v1.1):**
   - Ejecutar la **Fase B** (`Anexo C`) con 8–12 usuarios finales para validar adopción y puntaje SUS (meta ≥ 75).
   - Realizar **10 entrevistas estructuradas de descubrimiento B2B** con coordinadores de agenda en universidades, consultorios e IPS locales (guion en sección E.7) para confirmar disposición a pagar (*Willingness to Pay*) en el rango \$49–\$149 USD/mes.
2. **Etapa 2 — Pilotos Controlados con Clientes Ancla (Días 31–60 · v1.1 con HTTPS y exportación):**
   - Desplegar **2 a 3 pilotos gratuitos de 30 días** en dependencias reales con tráfico acotado (< 500 turnos/mes), midiendo: tasa de finalización autónoma, reducción de incidencias de doble asignación, tiempo ahorrado al operador y NPS.
   - Criterio de éxito comercial para avanzar a `v2.0`: al menos **2 clientes piloto firman carta de intención o convierten a plan pago** (conversión ≥ 50 % sobre pilotos activos).
3. **Etapa 3 — Lanzamiento Comercial Acotado y Escalamiento (Días 61–90+ · v2.0):**
   - Activar migración a **PostgreSQL + Redis** (`BL-05`) y multi-tenancy por organización solo tras confirmar tracción comercial en la Etapa 2.
   - Escalar captación mediante casos de éxito documentados de los clientes ancla, demostración interactiva en línea y alianzas con consultores de transformación digital y calidad.

### Métricas clave de tracción comercial (KPIs)
| KPI comercial | Definición | Meta Etapa Piloto (90 días) | Fuente |
|---|---|---|---|
| **Entrevistas B2B completadas** | Número de decisores entrevistados con guion estandarizado | ≥ 10 decisores | Registro CRM/entrevistas |
| **Pilotos activos en producción controlada** | Organizaciones operando ≥ 50 turnos reales/mes | 2–3 entidades | Métricas `/admin/metrics` |
| **Tasa de conversión piloto -> pago / LOI** | Pilotos que aceptan suscripción o firman carta de intención | ≥ 50 % | Contratos / cartas de intención |
| **Net Promoter Score (NPS) operativo** | Disposición de administradores a recomendar TurnoSeguro | ≥ +40 | Encuesta cierre de piloto |

---

## E.7 Guion de entrevista de validación comercial B2B (Listo para campo)

> *Uso ético: Este instrumento se entrega listo para aplicación con decisores reales; no contiene respuestas fabricadas.*

1. **Contexto actual:** ¿Cómo gestionan hoy la asignación y cancelación de turnos en su dependencia o consultorio, y cuántos turnos atienden semanalmente?
2. **Frecuencia de dolor:** ¿Con qué frecuencia ocurren citas duplicadas, confusiones de horario o reclamos donde no es claro quién canceló o reservó el turno?
3. **Costo del problema:** ¿Cuántas horas semanales dedica su equipo a reprogramar, confirmar manualmente o responder quejas derivadas de la agenda?
4. **Seguridad y cumplimiento:** ¿Qué controles aplican hoy para proteger los datos personales de los solicitantes (Ley 1581) y conservar un historial auditable?
5. **Validación de valor y precio (tras demostración en vivo de TurnoSeguro):** Si el sistema elimina sobreasignaciones y entrega auditoría verificable en menos de un día de implementación, ¿qué tan útil sería para su operación (1–5) y qué rango mensual (\$49 USD Estándar / \$149 USD Institucional) considera viable frente al presupuesto actual?
6. **Compromiso de siguiente paso:** ¿Estaría dispuesto a realizar un piloto gratuito controlado de 30 días en una de sus ventanillas o servicios?

---

## E.8 Aspectos legales, regulatorios y propiedad intelectual

1. **Protección de datos personales (Colombia / LATAM):** El diseño técnico ya implementa minimización de PII (`email_masked` + `email_hash`), consentimiento explícito en registro y política de retención configurable (`90 días`), facilitando el cumplimiento de la **Ley Estatutaria 1581 de 2012** y el **Decreto 1377 de 2013** (principios de finalidad, libertad/autorización previa, seguridad y veracidad). En operación comercial SaaS, cada cliente actuará como *Responsable del Tratamiento* y TurnoSeguro como *Encargado del Tratamiento*, formalizado mediante un Anexo de Procesamiento de Datos (DPA).
2. **Propiedad intelectual y estrategia de licenciamiento:** El núcleo académico del PMV v1.0 se publica bajo licencia **MIT** (`LICENSE`) para transparencia evaluativa. Para la oferta comercial SaaS (`v1.1`/`v2.0`), los módulos diferenciales multi-tenant, conectores de notificaciones, paneles corporativos y SLA se gestionarán bajo modelo *open-core* o licencia comercial propietaria, respetando las licencias permisivas de sus dependencias (`FastAPI` MIT, `Uvicorn` BSD-3, `Pydantic` MIT, `SQLite` dominio público).
3. **Acuerdo de Nivel de Servicio (SLA) y gestión de riesgos:** Para clientes pagos se definirá un SLA proporcional inicial del **99,0 %** de disponibilidad en horario hábil (v1.1) escalable a **99,5 %+** en v2.0 con respaldos automáticos diarios y procedimiento de respuesta a incidentes de seguridad.

---

## E.9 Plan de avances integrados a 90 días (Producto + Negocio)

| Horizonte | Avances Técnicos (Producto) | Avances de Negocio (Mercado y Validación) | Entregable / Hito de control |
|---|---|---|---|
| **Mes 1 (Días 1–30)** | Ejecutar piloto UX Fase B (`BL-01`), afinar mensajes de error/contraseña y empaquetar despliegue Docker + proxy TLS HTTPS (`BL-04`). | Realizar 10 entrevistas B2B con guion E.7, validar empaquetado de precios (\$49/\$149 USD) y reclutar 2–3 entidades para piloto. | Reporte de Fase B (SUS real) + Informe de entrevistas B2B + 2 acuerdos de piloto. |
| **Mes 2 (Días 31–60)** | Implementar exportación firmada de auditoría y purga a 90 días (`BL-02`) + notificaciones por correo *opt-in* (`BL-03`). | Operar pilotos reales de 30 días en 2–3 sedes midiendo adopción, ahorro de horas administrativas, incidencias y NPS. | Versión `v1.1` en piloto controlado + reporte de métricas reales de uso en campo. |
| **Mes 3 (Días 61–90)** | Iniciar arquitectura multi-tenant **PostgreSQL + Redis** (`BL-05`) y monitoreo (`BL-06`) *solo si se cumple la meta de conversión*. | Cerrar primeros clientes pagos o cartas de intención (meta ≥ 50 % de pilotos), formalizar DPA/Términos de Servicio y abrir captación B2B. | Decisión Go/No-Go comercial a `v2.0` + primeros contratos recurrentes (MRR inicial). |
