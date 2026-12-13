# TurnoSeguro Salud — PMV Profesional + Demo Interactiva en GitHub Pages

Desarrollo integral del **Manual de Opción de Grado: Producto Mínimo Viable (PMV) — Ingeniería de Software (Nivel Profesional)** enfocado 100 % al **sector Salud** (*asignación segura de citas médicas en IPS ambulatorias, consultorios y laboratorios clínicos*).

## Estructura limpia del repositorio

```text
turnoseguro-salud-pmv/
├── .github/workflows/deploy-pages.yml                   # Despliegue automático del demo en GitHub Pages
├── site/                                                # Demo web 100% interactiva para GitHub Pages (HTML/CSS/JS + Web Crypto SHA-256)
├── pmv_turnos/                                          # Backend ejecutable FastAPI + SQLite WAL + UI WCAG 2.1 AA + 22 pruebas
├── evidencias/                                          # Reportes reales fechados (pruebas, cobertura, carga L1/L2, gráficos, Git)
├── docs/                                                # Documento final del PMV, anexos A-D y desarrollo del proyecto/negocio Salud
│   ├── Documento_Final_PMV_Profesional.md
│   ├── Desarrollo_Proyecto_e_Idea_de_Negocio_Salud.md
│   ├── Anexo_A_Ficha_Inicio_y_Hipotesis.md
│   ├── Anexo_B_Arquitectura_y_Manual_de_Uso.md
│   ├── Anexo_C_Protocolo_Validacion_y_Casos_Prueba.md
│   ├── Anexo_D_Bitacora_Decisiones_y_Backlog.md
│   └── scripts/generar_docx.py
├── entrega/                                             # Documentos Word (.docx) listos para entrega académica
│   ├── Documento_Final_PMV_TurnoSeguro_Profesional.docx
│   └── Desarrollo_Proyecto_e_Idea_de_Negocio_Salud.docx
├── Manual_03_PMV_Ingenieria_de_Software_3_niveles.pdf   # Guía original
├── LICENSE                                              # Licencia MIT
└── README.md
```

## Publicar el demo en GitHub Pages (3 pasos)

1. Crea un repositorio público en GitHub llamado **`turnoseguro-salud-pmv`** (sin inicializar README ni `.gitignore`).
2. Conecta tu repositorio local y sube la rama principal:

```powershell
git branch -M main
git remote add origin https://github.com/TU-USUARIO/turnoseguro-salud-pmv.git
git push -u origin main
```

3. En GitHub entra a **Settings → Pages → Build and deployment → Source** y selecciona **GitHub Actions**. En ~30 segundos el demo quedará publicado en:
   `https://TU-USUARIO.github.io/turnoseguro-salud-pmv/`

## Ejecutar el backend completo (FastAPI + SQLite WAL) localmente

```powershell
pip install -r pmv_turnos\requirements.txt
python pmv_turnos\run.py --host 127.0.0.1 --port 8000
```

- **Aplicación web backend:** `http://127.0.0.1:8000/` · **OpenAPI:** `http://127.0.0.1:8000/docs`
- **Pruebas automatizadas + cobertura real:** `python pmv_turnos\tests\run_all_tests.py`
- **Pruebas de carga L1 y carrera crítica L2:** `python pmv_turnos\tests\load_test.py`
- **Regenerar documentos Word (`.docx`):** `python docs\scripts\generar_docx.py`
