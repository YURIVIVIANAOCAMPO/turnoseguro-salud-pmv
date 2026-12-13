# TurnoSeguro PMV v1.0 — Paquete de Entrega (Nivel Profesional)

Desarrollo integral del **Manual de Opción de Grado: Producto Mínimo Viable (PMV) — Ingeniería de Software (Nivel Profesional)**, basado en el tema orientador *Módulo de asignación segura de turnos*.

## Estructura del paquete de entrega

```text
proyectofinal/
├── Manual_03_PMV_Ingenieria_de_Software_3_niveles.pdf   # Guía original
├── README.md                                            # Esta guía rápida
├── LICENSE                                              # Licencia MIT
├── pmv_turnos/                                          # Artefacto ejecutable PMV v1.0
│   ├── run.py                                           # Arranque del servidor web
│   ├── requirements.txt                                 # Dependencias Python
│   ├── app/                                             # Backend FastAPI + SQLite WAL + UI WCAG 2.1 AA
│   └── tests/                                           # Suite funcional, seguridad, accesibilidad y carga
├── evidencias/                                          # Reportes reales fechados y bitácoras
│   ├── reporte_pruebas_funcionales_seguridad.json/.txt
│   ├── reporte_cobertura.json
│   ├── reporte_pruebas_carga.json/.txt
│   ├── registro_incidencias.md
│   └── historial_git.txt
├── docs/                                                # Documento final y anexos en Markdown
│   ├── Documento_Final_PMV_Profesional.md
│   ├── Anexo_A_Ficha_Inicio_y_Hipotesis.md
│   ├── Anexo_B_Arquitectura_y_Manual_de_Uso.md
│   ├── Anexo_C_Protocolo_Validacion_y_Casos_Prueba.md
│   ├── Anexo_D_Bitacora_Decisiones_y_Backlog.md
│   ├── Anexo_E_Idea_de_Negocio_y_Viabilidad.md
│   └── scripts/generar_docx.py                          # Generador reproducible de los documentos Word (.docx)
└── entrega/
    ├── Documento_Final_PMV_TurnoSeguro_Profesional.docx # Documento final integrado listo para entrega académica
    └── Plan_de_Negocio_y_Avances_TurnoSeguro.docx       # Documento ejecutivo de Idea de Negocio y Plan de Avances (90 días)
```

## Cómo ejecutar el PMV localmente

```powershell
# 1. Instalar dependencias (si no están instaladas)
pip install -r pmv_turnos\requirements.txt

# 2. Iniciar servidor web local
python pmv_turnos\run.py --host 127.0.0.1 --port 8000
```

- **Aplicación web accesible:** `http://127.0.0.1:8000/`
- **API OpenAPI (Swagger):** `http://127.0.0.1:8000/docs`
- **Cuentas de demostración (solo entorno local):**
  - Usuario estándar: `usuario.demo` / `TurnoDemo#2026`
  - Administrador: `admin` / `AdminTurno#2026`

## Cómo reproducir las pruebas y evidencias

```powershell
# Pruebas funcionales (8), seguridad OWASP/auditoría (11), accesibilidad (3) y cobertura real
python pmv_turnos\tests\run_all_tests.py

# Pruebas reales de carga sostenida (L1) y carrera crítica anti-colisión (L2) contra Uvicorn
python pmv_turnos\tests\load_test.py

# Regenerar el documento Word (.docx) con gráficos de los reportes reales
python docs\scripts\generar_docx.py
```

## Resumen de resultados técnicos verificados (2026-12-13)

- **Pruebas automatizadas:** 22/22 aprobadas (**100,0 %**)
- **Cobertura real medida (`app/`):** **90,25 %** (472/523 sentencias ejecutables)
- **Carga mixta L1 (25 usuarios, 250 req):** **158,6 req/s** · `p50 = 136,12 ms` · `p95 = 264,55 ms` · `0 %` errores 5xx
- **Contención crítica L2 (5 rondas × 20 competidores):** **5/5 confirmaciones**, **95/95 conflictos HTTP 409**, **0 sobreasignaciones**
- **Auditoría SHA-256 post-carga:** **100 % íntegra** sobre 206 eventos registrados (y detección exacta ante alteración directa en `TS-09`)
- **Validación con usuarios humanos (Fase B):** Protocolizada en `docs/Anexo_C_Protocolo_Validacion_y_Casos_Prueba.md` (pendiente de ejecución en campo; sin datos inventados).
