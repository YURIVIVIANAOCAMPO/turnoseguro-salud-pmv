# Desarrollo del Proyecto e Idea de Negocio: TurnoSeguro Salud (Mercado Colombiano — COP)

**Programa académico:** Ingeniería de Software · **Nivel:** Profesional · **Modalidad:** Producto Mínimo Viable (PMV)  
**Sector y mercado objetivo:** Sector Salud en Colombia (IPS ambulatorias, clínicas pequeñas y medianas, consultorios médicos/odontológicos y laboratorios clínicos)  
**Moneda oficial de evaluación financiera:** Pesos Colombianos (**COP**)  
**Nombre del proyecto:** **TurnoSeguro Salud** — Plataforma web segura para la asignación de citas médicas en Colombia con control anti-colisión, privacidad por diseño y auditoría criptográfica verificable.  
**Autor(es):** `[Nombre(s) y Apellido(s) del Estudiante]` · **Institución:** `[Nombre de la Institución Universitaria]` · **Fecha:** 12 de diciembre de 2026

> **Transparencia metodológica y ética (Sección 9 del Manual):** Este documento distingue explícitamente entre:
> - **Lo demostrado técnicamente en el PMV v1.0:** Flujo completo de autenticación, reserva/cancelación atómica, 0 sobreasignaciones en carreras concurrentes, 158,6 solicitudes/s (`p95 = 264,55 ms`), 22/22 pruebas automatizadas (90,25 % de cobertura real) e integridad criptográfica SHA-256, además de la demo web interactiva en GitHub Pages.
> - **Lo planteado como hipótesis comercial y de uso por validar:** Adopción con pacientes y auxiliares reales en Colombia (Fase B), entrevistas comerciales a directores de IPS y tasa de conversión a planes pagos.
> - **Lo formulado como proyección financiera en COP:** Tarifas mensuales, inversión inicial, escenarios a 12 meses y punto de equilibrio, construidos sobre supuestos explícitos (no representan ventas ni ingresos históricos actuales).

---

## 1. ¿Qué es el proyecto? Definición clara de TurnoSeguro Salud

**TurnoSeguro Salud** es una plataforma web desarrollada para resolver uno de los principales problemas operativos de la atención ambulatoria en Colombia: **la asignación, cancelación y trazabilidad segura de citas médicas en IPS de primer nivel, consultorios particulares y laboratorios clínicos**.

A diferencia de una agenda genérica o un formulario en línea sin controles, el proyecto trata el agendamiento en salud como un **sistema transaccional crítico con estándares de seguridad, protección de datos y accesibilidad**:

1. **Garantiza cero sobreasignaciones (control atómico ACID):** Impide que dos pacientes reciban simultáneamente el mismo consultorio, profesional y horario en horas pico (por ejemplo, al abrir agenda de citas a las 7:00 a. m.).
2. **Aplica privacidad por diseño para datos de salud en Colombia:** Minimiza la información recolectada (**nunca solicita ni almacena diagnósticos clínicos ni historia clínica** en el módulo de turnos), enmascara el correo del paciente, exige autorización previa y expresa conforme a la **Ley Estatutaria 1581 de 2012** y el **Decreto 1377 de 2013**, y protege las credenciales mediante algoritmos criptográficos robustos (`scrypt` + sesiones firmadas).
3. **Integra auditoría criptográfica verificable (SHA-256):** Cada acción crítica —registro del paciente, ingreso, reserva, intento fallido, cancelación, intento de cancelar la cita de otro paciente o publicación de franjas por la IPS— queda encadenada mediante huellas SHA-256, permitiendo demostrar integridad y detectar al instante cualquier alteración retroactiva.
4. **Es accesible para toda la población colombiana (WCAG 2.1 AA):** Diseñada en español claro, con alto contraste visual, navegación por teclado y lectura amigable para adultos mayores y cuidadores desde celular o computador.

### Arquitectura dual del entregable (Demo GitHub Pages + Servidor Backend)
| Modalidad | Ubicación en el repositorio | Tecnología | Propósito principal |
|---|---|---|---|
| **1. Demo Web Interactivo (GitHub Pages)** | `site/` (publicado en la rama `gh-pages`) | HTML5 semántico, CSS3 adaptable a celular/tableta/escritorio (WCAG 2.1 AA), JavaScript modular, almacenamiento local y **Web Crypto API (`SHA-256` real en navegador)** | Permitir que docentes, jurados y administradores de IPS prueben el sistema **en vivo desde cualquier navegador** sin instalar software: ingreso rápido Paciente/IPS, reserva/cancelación de citas, simulador de 20 pacientes simultáneos, verificador SHA-256 con simulación de alteración y calculadora financiera en **pesos colombianos (COP)**. |
| **2. Backend Profesional Completo (PMV Servidor)** | `pmv_turnos/` | Python 3.12, FastAPI, Uvicorn, SQLite 3 (modo WAL + índice único parcial ACID), `scrypt`, HMAC-SHA256 | Demostrar la arquitectura real de servidor: API REST `/api/v1/`, control de concurrencia en base de datos, controles OWASP, 22 pruebas automatizadas (90,25 % cobertura) y pruebas reales de carga en vivo (L1 y L2). |

---

## 2. El problema real en el sector Salud colombiano

En Colombia, miles de **IPS ambulatorias pequeñas y medianas, consultorios médicos y odontológicos, centros de fisioterapia y laboratorios clínicos independientes** administran sus citas por WhatsApp, hojas de cálculo de Excel, llamadas telefónicas o formularios sin autenticación. Esta operación informal provoca cinco problemas medibles:

1. **Sobreasignación y congestión en salas de espera:** Cuando dos auxiliares o dos canales (WhatsApp y teléfono) asignan el mismo horario, llegan dos pacientes al mismo consultorio, generando retrasos en toda la jornada y quejas formales (**PQRSD**).
2. **Pérdida de cupos por inasistencia de pacientes:** Cuando cancelar una cita exige llamar en horarios restringidos o esperar respuesta en un chat saturado, muchos pacientes no asisten sin avisar. La IPS pierde horas médicas facturables y otros usuarios pierden oportunidad de atención.
3. **Riesgo sancionatorio en protección de datos personales:** En Colombia, los datos relativos a la salud son **datos sensibles** regulados por la **Ley 1581 de 2012** y supervisados por la **Superintendencia de Industria y Comercio (SIC)**. Compartir listados de pacientes en hojas de cálculo sin control de acceso ni autorización verificable expone a la entidad a incidentes de fuga de datos y multas.
4. **Falta de trazabilidad ante reclamos y auditorías de habilitación:** Frente a reclamos de pacientes (*«yo confirmé mi cita»* o *«me la cancelaron sin permiso»*) o revisiones de calidad bajo el **Sistema Único de Habilitación (Resolución 3100 de 2019)**, las agendas informales no ofrecen una bitácora íntegra ni auditable.
5. **Barreras de acceso digital:** Muchas herramientas extranjeras están en inglés, cobran en dólares con tarjeta internacional o tienen interfaces poco claras para adultos mayores y pacientes con baja alfabetización digital.

---

## 3. Usuarios objetivo y propuesta de valor en Colombia

| Perfil de usuario | Problema actual | Beneficio directo con TurnoSeguro Salud |
|---|---|---|
| **Paciente o cuidador** (incluyendo adultos mayores) | Líneas telefónicas ocupadas, temor a citas duplicadas, dificultad para cancelar a tiempo y portales confusos. | Reserva autónoma en menos de 2 minutos desde celular o computador, comprobante único (`TS-SALUD-*`), cancelación en un clic y diseño accesible de alto contraste en español. |
| **Auxiliar de citas / Recepción de IPS** | Saturación de WhatsApp, reprogramaciones manuales por cruces de agenda y reclamos en ventanilla sin evidencia. | Catálogo unificado con bloqueo automático contra doble reserva, liberación inmediata de cupos cancelados y menor carga operativa. |
| **Director Clínico / Coordinador de Calidad** | Riesgo legal por manejo informal de datos (Ley 1581), pérdida de ingresos por inasistencias y ausencia de indicadores confiables. | Minimización de datos (sin diagnósticos en la agenda), tablero operativo en tiempo real y bitácora verificable criptográficamente (SHA-256). |

### Declaración de propuesta de valor
> *Para IPS ambulatorias, clínicas pequeñas, consultorios y laboratorios clínicos en Colombia que pierden pacientes, ingresos y control por cruces de citas en WhatsApp y falta de trazabilidad, **TurnoSeguro Salud** es una plataforma web por suscripción en pesos colombianos que garantiza cero sobreasignaciones, cumplimiento por diseño de la Ley 1581, accesibilidad WCAG 2.1 AA y auditoría criptográfica SHA-256, lista para operar en un día sin inversiones costosas en software hospitalario.*

---

## 4. Alcance funcional del PMV y exclusiones explícitas

### Incluido en el PMV v1.0
- **Autenticación y control de acceso por roles (RBAC):** Perfiles de **Paciente** y **Administrador IPS**, con política de contraseña robusta, bloqueo temporal tras 5 intentos fallidos y prevención de cancelación de citas ajenas (anti-IDOR).
- **Autorización previa y minimización de datos (Ley 1581):** Aceptación explícita del aviso de privacidad al registrarse, almacenamiento enmascarado del correo electrónico y prohibición de ingresar diagnósticos clínicos en notas administrativas.
- **Agenda por especialidades ambulatorias:** Búsqueda y filtrado rápido por especialidad (*Medicina General*, *Odontología General*, *Laboratorio Clínico*, *Pediatría*, *Psicología Clínica*) y estado.
- **Reserva atómica anti-colisión y comprobante:** Confirmación protegida contra carreras concurrentes con código único `TS-SALUD-*` y opción de copiar comprobante.
- **Cancelación controlada con liberación instantánea:** Al cancelar una cita confirmada, la franja vuelve inmediatamente a estado `Disponible`.
- **Panel administrativo IPS y auditoría SHA-256:** Creación de nuevas franjas médicas, indicadores en vivo y verificador criptográfico de integridad de toda la bitácora.

### Fuera del alcance del PMV v1.0
El PMV **no incluye**: Historia Clínica Electrónica (HCE), generación de **RIPS**, facturación electrónica ante la **DIAN** ni radicación de cuentas a EPS, interoperabilidad HL7/FHIR, telemedicina por video ni recaudo de cuotas moderadoras en línea. Estas integraciones se consideran únicamente como posibles extensiones futuras vía API REST `/api/v1/` si el mercado piloto las solicita.

---

## 5. Idea de negocio: Modelo de suscripción (SaaS) para el mercado colombiano

### 5.1 Segmentación y mercado inicial prioritario
El ingreso al mercado colombiano se organiza en dos etapas enfocadas y realistas:

1. **Etapa 1 — Mercado inicial prioritario (Meses 1–6):**
   - **Consultorios médicos y odontológicos independientes** (2 a 8 profesionales) en ciudades principales e intermedias de Colombia.
   - **Laboratorios clínicos particulares** y centros de toma de muestras.
   - **Servicios de salud y bienestar en instituciones educativas y universidades** (medicina general, enfermería, psicología).
   - *Ventaja estratégica:* Decisión rápida (1–2 semanas directamente con el propietario o coordinador), dolor diario evidente con WhatsApp/Excel y alta valoración de precios claros en **pesos colombianos (COP)**.
2. **Etapa 2 — Expansión (Meses 6–12):**
   - **IPS ambulatorias pequeñas y medianas** (1 a 5 sedes), centros de optometría, fisioterapia y rehabilitación.

### 5.2 Análisis competitivo en el mercado colombiano de salud
| Criterio | WhatsApp / Excel / Cuaderno | Agendas genéricas extranjeras (p. ej., Calendly) | Portales/directorios médicos (p. ej., Doctoralia) | Software hospitalario (HIS / ERP) | **TurnoSeguro Salud (Propuesta Colombia)** |
|---|---|---|---|---|---|
| **Cero colisiones en horas pico** | Muy bajo | Medio–Alto | Alto | Alto | **Alto (control ACID verificado)** |
| **Propiedad de la relación con el paciente** | Propia (desordenada) | Propia | Compartida (directorio con competidores) | Propia | **100 % propia de la IPS (marca limpia)** |
| **Auditoría criptográfica SHA-256** | No | No | No | Solo planes corporativos altos | **Nativa desde el plan base** |
| **Alineación Ley 1581 (sin diagnósticos)** | Riesgo legal alto | Estándar extranjero | Términos de tercero | Requiere consultoría | **Nativa por diseño para Colombia** |
| **Accesibilidad adultos mayores (WCAG AA)** | Baja | Media | Media | Baja en portales paciente | **Prioritaria y verificada** |
| **Tarifa mensual referencial por sede (COP)** | \$0 (alto costo en reprocesos) | \$50.000–\$85.000 COP por médico (cobro internacional) | \$250.000–\$600.000+ COP por médico | \$1.600.000–\$8.000.000+ COP + implementación | **\$0 Piloto · \$199.000 Esencial · \$599.000 IPS Pro** |

### 5.3 Lienzo de Modelo de Negocio (*Business Model Canvas* — Colombia)
| Bloque | Definición para TurnoSeguro Salud en Colombia |
|---|---|
| **1. Segmentos de clientes** | Consultorios médicos y odontológicos, laboratorios clínicos particulares, centros de salud universitarios e IPS ambulatorias (1–5 sedes) en Colombia. |
| **2. Propuesta de valor** | Agendamiento médico web sin sobreasignaciones, accesible para adultos mayores, alineado con la Ley 1581 de 2012 y con auditoría criptográfica SHA-256, facturable en pesos colombianos y listo en un día. |
| **3. Canales** | Demo interactiva pública en GitHub Pages, pilotos gratuitos de 30 días, visitas y demostraciones locales a IPS/consultorios, alianzas con gremios odontológicos/médicos y consultores de habilitación en salud (Resolución 3100). |
| **4. Relación con clientes** | Puesta en marcha asistida (< 2 horas para cargar especialidades y horarios), manual breve en español colombiano y soporte técnico con acuerdos de respuesta según plan. |
| **5. Fuentes de ingresos** | Suscripciones recurrentes mensuales o anuales en COP (2 meses sin costo en pago anual): Plan Piloto (\$0), Clínica Esencial (\$199.000/mes) e IPS Multi-Sede Pro (\$599.000/mes) + acompañamiento inicial opcional para varias sedes. |
| **6. Recursos clave** | Núcleo de software verificado (FastAPI + motor ACID + auditoría SHA-256 + interfaz WCAG 2.1 AA), demo en GitHub Pages, suite automatizada (90,25 % cobertura) y equipo de Ingeniería de Software. |
| **7. Actividades clave** | Pruebas de usabilidad con pacientes/auxiliares (Fase B), despliegue seguro HTTPS (`v1.1`), recordatorios con autorización previa para reducir inasistencias, migración multi-sede (`v2.0`) y gestión comercial B2B. |
| **8. Socios clave** | Proveedores de nube con cifrado, plataformas oficiales de correo/mensajería transaccional (para recordatorios en `v1.1`), pasarelas de pago locales (PSE/Wompi/Mercado Pago para recaudo en COP) y consultores de calidad en salud. |
| **9. Estructura de costos** | Inversión inicial esbelta de **\$3.000.000 COP**; gastos operativos mensuales proyectados de **\$1.400.000 COP** (fase piloto M1–M4) y **\$3.000.000 COP** (fase comercial M5–M12). |

---

## 6. Precios en pesos colombianos, inversión inicial y viabilidad financiera (Proyección)

> **Aclaración metodológica:** Todas las cifras monetarias de esta sección corresponden a **proyecciones financieras en pesos colombianos (COP)** construidas para analizar la sostenibilidad económica del proyecto; están sujetas a validación real con clientes en entrevistas y pilotos.

### 6.1 Planes de suscripción para el mercado colombiano (COP)
| Plan | Tarifa mensual (COP) | Qué incluye para la IPS o consultorio |
|---|---:|---|
| **Consultorio Piloto** | **\$0 COP** | 1 consultorio/profesional, hasta 150 citas/mes, auditoría SHA-256 (30 días), 1 administrador. Diseñado para pruebas reales gratuitas de 30 días. |
| **Clínica Esencial** | **\$199.000 COP** | 1 sede, hasta 5 especialidades/consultorios, hasta 2.500 citas/mes, 5 auxiliares, auditoría SHA-256 (90 días), exportación CSV/JSON, consentimiento Ley 1581 y recordatorios por correo con autorización previa (`v1.1`). |
| **IPS Multi-Sede Pro** | **\$599.000 COP** | Hasta 5 sedes, citas ilimitadas (uso justo), retención de auditoría por 365 días con respaldo externo inmutable (`v2.0`), base de datos PostgreSQL + Redis dedicados, panel gerencial de inasistencias y soporte prioritario con SLA. |

### 6.2 Inversión inicial estimada (Arranque esbelto en Colombia)
| Rubro de inversión inicial (antes de salida comercial v1.1) | Valor estimado (COP) |
|---|---:|
| Dominio `.co`, correo corporativo y configuración DNS/TLS | \$250.000 |
| Revisión legal de Términos de Servicio, Política de Datos (Ley 1581 / Decreto 1377) y contrato de Encargo de Tratamiento (DPA) para IPS | \$1.200.000 |
| Material comercial para demostraciones y pauta piloto segmentada en Colombia | \$950.000 |
| Reserva de infraestructura en la nube (3 primeros meses de operación piloto) | \$600.000 |
| **Total inversión inicial estimada (sin incluir horas de ingeniería ya invertidas en el PMV)** | **\$3.000.000 COP** |

### 6.3 Gastos operativos mensuales y proyección financiera a 12 meses (COP)
- **Gastos operativos mensuales estimados:**
  - **Meses 1–4 (Fase piloto v1.1):** **\$1.400.000 COP/mes** (nube y respaldos \$150.000 + correo/monitoreo \$60.000 + soporte/mantenimiento parcial \$990.000 + gestión comercial \$200.000).
  - **Meses 5–12 (Operación comercial v1.1–v2.0):** **\$3.000.000 COP/mes** (nube/BD/respaldos \$450.000 + mensajería/monitoreo \$180.000 + operación y soporte \$1.800.000 + adquisición comercial \$570.000).
- **Ingreso promedio ponderado por cliente (ARPU — mezcla 75 % Clínica Esencial \$199.000 + 25 % IPS Pro \$599.000):** **\$299.000 COP / cliente-mes**.
- **Margen bruto estimado (~85 %):** **\$254.000 COP / cliente-mes** (costo variable estimado en nube, respaldos y notificaciones ≈ \$45.000 COP/mes).
- **Punto de equilibrio operativo mensual (Fase comercial, gastos operativos \$3.000.000 COP/mes):**
  $$\text{Clientes en equilibrio} = \frac{\$3.000.000}{\$254.000} \approx 11,81 \rightarrow \mathbf{12\text{ IPS o consultorios pagos activos}}$$
  *(En la fase piloto inicial de \$1.400.000 COP/mes, el equilibrio operativo se cubre desde **6 clientes pagos**).*

| Escenario proyectado (Año 1) | IPS / Consultorios pagos (Mes 12) | Ingreso Mensual Recurrente (Mes 12) | Ingreso acumulado Año 1 | Gastos operativos acumulados Año 1 | Resultado operativo acumulado (Ingresos − Gastos) | Mes estimado de equilibrio mensual |
|---|---:|---:|---:|---:|---:|---|
| **Conservador** | 10 (8 Esencial + 2 Pro) | \$2.790.000 COP | \$15.532.000 COP | \$29.600.000 COP | -\$14.068.000 COP | Mes 13–14 |
| **Base (Objetivo)** | 18 (14 Esencial + 4 Pro) | \$5.182.000 COP | \$30.476.000 COP | \$29.600.000 COP | **+\$876.000 COP** | **Mes 9** (12 clientes · \$3.588.000 COP) |
| **Optimista** | 28 (20 Esencial + 8 Pro) | \$8.772.000 COP | \$51.415.000 COP | \$32.800.000 COP | **+\$18.615.000 COP** | **Mes 6** (12 clientes · \$3.588.000 COP) |

- **Indicadores objetivo de economía unitaria (Hipótesis por validar en campo):**
  - **Costo de adquisición por cliente (CAC objetivo):** ≤ **\$880.000 COP** (recuperación del CAC ≈ **3,5 meses** sobre margen bruto de \$254.000 COP/mes).
  - **Deserción mensual objetivo:** ≤ **4 %** (permanencia media estimada de 25 meses).
  - **Valor del tiempo de vida del cliente (LTV estimado):** **\$6.350.000 COP**, con una relación **LTV / CAC ≈ 7,2x** (referencia saludable en suscripciones B2B ≥ 3,0x).

---

## 7. Marco normativo colombiano, riesgos y plan de avances (90 días)

### 7.1 Cumplimiento regulatorio para el sector Salud en Colombia
1. **Ley Estatutaria 1581 de 2012 y Decreto 1377 de 2013 (Protección de Datos Personales):** Por diseño arquitectónico, **TurnoSeguro Salud nunca solicita ni almacena diagnósticos, síntomas ni antecedentes clínicos**, limitándose a identificación mínima enmascarada, especialidad médica y horario. En operación comercial, la IPS actúa como *Responsable del Tratamiento* y TurnoSeguro Salud como *Encargado del Tratamiento*, formalizado mediante contrato de encargo de datos.
2. **Separación frente a la Historia Clínica (Resolución 1995 de 1999):** El producto opera exclusivamente como módulo administrativo de asignación de citas, evitando duplicar o sustituir el software clínico.
3. **Soporte a calidad y habilitación (Resolución 3100 de 2019):** La trazabilidad SHA-256, el control de oportunidad de agenda y la accesibilidad WCAG 2.1 AA respaldan auditorías internas de atención al usuario y gestión de PQRSD.

### 7.2 Estrategia de salida al mercado y plan de avances a 90 días
| Horizonte | Avances técnicos (Producto) | Avances comerciales (Mercado colombiano) | Criterio de paso |
|---|---|---|---|
| **Mes 1 (Días 1–30)** | Demo responsive publicada en GitHub Pages (`site/`), piloto de usabilidad Fase B (8–12 pacientes/auxiliares) y despliegue seguro Docker + HTTPS (`v1.1`). | Realizar **10 entrevistas comerciales** a directores de consultorios, laboratorios e IPS en Colombia (guion 7.3) para validar tarifas en COP (\$199.000 / \$599.000) y vincular 2–3 sedes piloto. | Puntaje SUS real ≥ 75 + ≥ 6/10 entrevistados confirman necesidad prioritaria + 2 acuerdos de piloto. |
| **Mes 2 (Días 31–60)** | Liberar `v1.1` con exportación firmada de auditoría, purga a 90 días (`BL-02`) y recordatorios por correo con autorización previa (`BL-03`) para disminuir inasistencias. | Operar **2 a 3 pilotos gratuitos de 30 días** en consultorios/IPS reales midiendo reducción de cruces de agenda, horas administrativas ahorradas y recomendación (NPS). | 0 colisiones ni incidentes de seguridad en piloto + NPS operativo ≥ +40. |
| **Mes 3 (Días 61–90)** | Iniciar migración a **PostgreSQL + Redis multi-sede** (`BL-05`) y monitoreo (`BL-06`) **solo tras confirmar tracción real**. | Convertir al menos **50 % de los pilotos** a suscripción paga en COP (recaudo PSE/transferencia) o carta de intención + firma de contrato de protección de datos. | Primeros clientes pagos en COP y decisión formal de paso a `v2.0`. |

### 7.3 Guion de entrevista de validación comercial para IPS y consultorios en Colombia
1. ¿Cuántas citas ambulatorias atienden a la semana y qué herramientas usan hoy para agendarlas y cancelarlas?
2. ¿Con qué frecuencia se presentan cruces de horario, confusiones de consultorio o PQRSD de pacientes por cambios no registrados en la agenda?
3. ¿Qué porcentaje aproximado de pacientes no asiste a su cita por dificultad para cancelar o reprogramar a tiempo?
4. ¿Cómo garantizan hoy la protección de datos personales exigida por la Ley 1581 de 2012 en sus listados de citas y el respaldo ante auditorías o reclamos?
5. *(Tras probar la demo en vivo en GitHub Pages)*: Si su consultorio o IPS pudiera implementar este portal en menos de un día, sin sobreasignaciones y con auditoría verificable, ¿qué tanto valor le aporta (1 a 5) y cómo percibe los planes mensuales de **\$199.000 COP** (Clínica Esencial) o **\$599.000 COP** (IPS Multi-Sede Pro)?
6. ¿Estaría dispuesto a ejecutar un piloto gratuito y acompañado de 30 días en una de sus especialidades?

---

## 8. Qué demuestra la Demo Interactiva en GitHub Pages (`site/`)

La demo pública en https://yurivivianaocampo.github.io/turnoseguro-salud-pmv/ permite validar en vivo desde celular, tableta o computador:
1. **Portal de Citas (Demo en Vivo):** Acceso rápido como *Paciente Demo* o *Administrador IPS*, registro con medidor visual de fortaleza de contraseña y autorización Ley 1581, chips táctiles por especialidad, buscador en vivo, reserva atómica con modal de comprobante (`TS-SALUD-*`) y cancelación controlada.
2. **Concurrencia y Auditoría SHA-256:** Simulador de **20 pacientes intentando reservar al mismo instante la misma franja médica** (1 confirmación / 19 conflictos / 0 sobreasignaciones) + bitácora **SHA-256 real (Web Crypto API)** con simulación de alteración maliciosa (`TS-09`) y detección automática.
3. **Proyecto y Negocio Salud (Colombia):** Presentación ejecutiva, planes en **pesos colombianos (COP)**, **calculadora interactiva de punto de equilibrio** frente a gastos operativos de \$3.000.000 COP/mes y hoja de ruta a 90 días.
4. **Evidencias Técnicas PMV:** Resumen verificable de las pruebas reales del backend (`22/22` aprobadas, `90,25 %` cobertura, `158,6 req/s`, `p95 = 264,55 ms`, `0` sobreasignaciones y `206/206` eventos SHA-256 íntegros).
