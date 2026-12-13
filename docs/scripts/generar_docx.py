"""Generador reproducible del documento Word (.docx) y gráficos reales de evidencias."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont

WORKSPACE = Path(__file__).resolve().parent.parent.parent
EVIDENCIAS_DIR = WORKSPACE / "evidencias"
GRAFICOS_DIR = EVIDENCIAS_DIR / "graficos"
ENTREGA_DIR = WORKSPACE / "entrega"

NAVY = RGBColor(15, 44, 89)       # #0F2C59
ACCENT = RGBColor(184, 74, 0)     # #B84A00
DARK_TEXT = RGBColor(26, 32, 44)  # #1A202C
MUTED = RGBColor(74, 85, 104)     # #4A5568

HEX_NAVY = "0F2C59"
HEX_LIGHT = "F1F5F9"
HEX_CALLOUT = "EEF4FA"
HEX_ACCENT = "B84A00"
HEX_BORDER = "CBD5E1"


def load_font(size: int, bold: bool = False):
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def generate_latency_chart(load_data: dict, out_path: Path) -> None:
    """Genera gráfico de barras comparativo de latencias reales L1 vs L2 y umbral SLO 500 ms."""
    W, H = 1200, 620
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    f_title = load_font(26, bold=True)
    f_sub = load_font(17)
    f_lbl = load_font(17, bold=True)
    f_val = load_font(15, bold=True)
    f_axis = load_font(15)

    draw.text((60, 26), "Resultados reales de latencia bajo carga (Uvicorn + SQLite WAL)", fill="#0F2C59", font=f_title)
    draw.text((60, 62), "Escenario L1 (25 usuarios mixtos, 250 req) vs. L2 (20 competidores por 1 turno, 100 intentos) — Umbral objetivo p95 < 500 ms", fill="#4A5568", font=f_sub)

    l1 = load_data["scenario_l1_mixed_load"]["latency_ms"]
    l2 = load_data["scenario_l2_race_contention"]["latency_ms"]
    metrics = [("Mín", "min"), ("Media", "mean"), ("p50", "p50"), ("p95", "p95"), ("p99", "p99"), ("Máx", "max")]

    left, top, right, bottom = 95, 130, 1140, 520
    max_y = 550.0
    chart_h = bottom - top

    # Rejilla horizontal
    for val in [0, 100, 200, 300, 400, 500]:
        y = int(bottom - (val / max_y) * chart_h)
        color = "#B84A00" if val == 500 else "#E2E8F0"
        width = 3 if val == 500 else 1
        draw.line([(left, y), (right, y)], fill=color, width=width)
        draw.text((35, y - 10), f"{val}", fill="#4A5568", font=f_axis)

    draw.text((right - 220, int(bottom - (500 / max_y) * chart_h) - 26), "Umbral SLO p95 (500 ms)", fill="#B84A00", font=f_val)
    draw.text((22, top - 28), "ms", fill="#4A5568", font=f_lbl)

    group_w = (right - left) / len(metrics)
    bar_w = 48
    gap = 10

    for idx, (label, key) in enumerate(metrics):
        cx = left + idx * group_w + group_w / 2
        v1 = float(l1[key])
        v2 = float(l2[key])

        y1 = int(bottom - (v1 / max_y) * chart_h)
        y2 = int(bottom - (v2 / max_y) * chart_h)

        x1_0 = int(cx - bar_w - gap / 2)
        x1_1 = int(cx - gap / 2)
        x2_0 = int(cx + gap / 2)
        x2_1 = int(cx + bar_w + gap / 2)

        draw.rectangle([x1_0, y1, x1_1, bottom], fill="#0F2C59")
        draw.rectangle([x2_0, y2, x2_1, bottom], fill="#2B6CB0")

        draw.text((x1_0 + 2, y1 - 22), f"{v1:.0f}", fill="#0F2C59", font=f_val)
        draw.text((x2_0 + 2, y2 - 22), f"{v2:.0f}", fill="#2B6CB0", font=f_val)
        draw.text((int(cx - 22), bottom + 14), label, fill="#1A202C", font=f_lbl)

    # Leyenda
    draw.rectangle([95, 565, 120, 585], fill="#0F2C59")
    draw.text((130, 564), "L1: Carga mixta sostenida (158,6 req/s | 0% 5xx)", fill="#1A202C", font=f_axis)
    draw.rectangle([570, 565, 595, 585], fill="#2B6CB0")
    draw.text((605, 564), "L2: Carrera crítica anti-colisión (0 sobreasignaciones)", fill="#1A202C", font=f_axis)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def generate_coverage_chart(cov_data: dict, out_path: Path) -> None:
    """Genera gráfico de barras horizontales con cobertura real por módulo."""
    W, H = 1200, 560
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    f_title = load_font(26, bold=True)
    f_sub = load_font(17)
    f_lbl = load_font(17, bold=True)
    f_val = load_font(16, bold=True)
    f_axis = load_font(15)

    overall = cov_data["overall_coverage_percent"]
    draw.text((60, 26), "Cobertura real de sentencias ejecutables por módulo (app/)", fill="#0F2C59", font=f_title)
    draw.text(
        (60, 62),
        f"Medición multihilo (trace + AST) — Cobertura global: {overall:.2f}% ({cov_data['total_executed_statements']}/{cov_data['total_executable_statements']} sentencias) · Meta ≥ 80%",
        fill="#4A5568",
        font=f_sub,
    )

    files = cov_data["files"]
    left, top, right, bottom = 240, 125, 1000, 490
    chart_w = right - left

    # Rejilla vertical
    for pct in [0, 20, 40, 60, 80, 100]:
        x = int(left + (pct / 100.0) * chart_w)
        color = "#B84A00" if pct == 80 else "#E2E8F0"
        width = 3 if pct == 80 else 1
        draw.line([(x, top - 10), (x, bottom)], fill=color, width=width)
        draw.text((x - 16, bottom + 10), f"{pct}%", fill="#4A5568", font=f_axis)

    draw.text((int(left + 0.80 * chart_w) - 55, top - 34), "Meta 80%", fill="#B84A00", font=f_val)

    row_h = (bottom - top) / len(files)
    for idx, item in enumerate(files):
        y0 = int(top + idx * row_h + 10)
        y1 = int(top + (idx + 1) * row_h - 12)
        pct = float(item["coverage_percent"])
        bar_x = int(left + (pct / 100.0) * chart_w)

        draw.text((60, y0 + 5), item["file"], fill="#1A202C", font=f_lbl)
        fill_color = "#135D2B" if pct >= 90 else "#0F2C59"
        draw.rectangle([left, y0, bar_x, y1], fill=fill_color)
        draw.text(
            (bar_x + 10, y0 + 5),
            f"{pct:.1f}% ({item['executed_statements']}/{item['executable_statements']})",
            fill="#1A202C",
            font=f_val,
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def generate_business_projection_chart(out_path: Path) -> None:
    """Genera gráfico de proyección MRR (Escenarios Conservador/Base/Optimista) vs. OPEX a 12 meses."""
    W, H = 1200, 620
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    f_title = load_font(25, bold=True)
    f_sub = load_font(16)
    f_lbl = load_font(15, bold=True)
    f_val = load_font(14, bold=True)
    f_axis = load_font(15)

    draw.text((60, 24), "Proyección SaaS a 12 meses: Ingreso Mensual Recurrente (MRR) vs. OPEX", fill="#0F2C59", font=f_title)
    draw.text((60, 58), "PROYECCIÓN SUJETA A VALIDACIÓN COMERCIAL (USD/mes · ARPU ponderado $74 · Punto de equilibrio fase comercial: 12 clientes / Mes 9 escenario Base)", fill="#4A5568", font=f_sub)

    months = [f"M{m}" for m in range(1, 13)]
    # Series mensuales exactas (USD) cuya suma coincide exactamente con la tabla del Anexo E
    mrr_cons = [0, 49, 98, 147, 196, 245, 343, 392, 490, 540, 640, 690]
    mrr_base = [49, 147, 245, 343, 441, 539, 637, 735, 888, 1036, 1184, 1282]
    mrr_opt = [98, 196, 343, 490, 686, 888, 1134, 1380, 1578, 1776, 1974, 2172]
    opex = [350, 350, 350, 350, 750, 750, 750, 750, 750, 750, 750, 750]

    left, top, right, bottom = 95, 115, 1130, 505
    max_y = 2400.0
    chart_w = right - left
    chart_h = bottom - top

    for val in [0, 400, 800, 1200, 1600, 2000, 2400]:
        y = int(bottom - (val / max_y) * chart_h)
        draw.line([(left, y), (right, y)], fill="#E2E8F0", width=1)
        draw.text((25, y - 10), f"${val}", fill="#4A5568", font=f_axis)

    def pts(series):
        out = []
        for idx, val in enumerate(series):
            x = int(left + (idx / 11.0) * chart_w)
            y = int(bottom - (val / max_y) * chart_h)
            out.append((x, y))
        return out

    # Etiquetas eje X
    for idx, m_lbl in enumerate(months):
        x = int(left + (idx / 11.0) * chart_w)
        draw.line([(x, bottom), (x, bottom + 6)], fill="#94A3B8", width=1)
        draw.text((x - 12, bottom + 12), m_lbl, fill="#1A202C", font=f_lbl)

    p_opex = pts(opex)
    p_cons = pts(mrr_cons)
    p_base = pts(mrr_base)
    p_opt = pts(mrr_opt)

    # Dibujar líneas y nodos
    for series_pts, color, width in [
        (p_opex, "#B84A00", 4),
        (p_cons, "#64748B", 3),
        (p_base, "#0F2C59", 5),
        (p_opt, "#135D2B", 4),
    ]:
        draw.line(series_pts, fill=color, width=width)
        for (px, py) in series_pts:
            r = 5 if width >= 4 else 4
            draw.ellipse([px - r, py - r, px + r, py + r], fill=color, outline="#FFFFFF")

    # Destacar cruce de equilibrio en M9 (Escenario Base)
    bx, by = p_base[8]
    draw.ellipse([bx - 9, by - 9, bx + 9, by + 9], outline="#B84A00", width=3)
    draw.text((bx - 105, by - 36), "Equilibrio Base (M9: $888)", fill="#0F2C59", font=f_val)

    # Etiquetas finales en M12 y etiqueta OPEX libre de solapamiento
    draw.text((p_opt[-1][0] - 58, p_opt[-1][1] - 26), "$2.172", fill="#135D2B", font=f_val)
    draw.text((p_base[-1][0] - 58, p_base[-1][1] - 26), "$1.282", fill="#0F2C59", font=f_val)
    draw.text((p_cons[-1][0] - 48, p_cons[-1][1] + 10), "$690", fill="#64748B", font=f_val)
    draw.text((p_opex[9][0] - 35, p_opex[9][1] + 10), "OPEX $750/mes", fill="#B84A00", font=f_val)

    # Leyenda inferior
    legend = [
        ("#135D2B", "MRR Optimista (28 clientes M12)"),
        ("#0F2C59", "MRR Base (18 clientes M12)"),
        ("#64748B", "MRR Conservador (10 clientes M12)"),
        ("#B84A00", "OPEX mensual estimado"),
    ]
    lx = 95
    for color, text in legend:
        draw.rectangle([lx, 560, lx + 20, 578], fill=color)
        draw.text((lx + 28, 559), text, fill="#1A202C", font=f_axis)
        lx += 275

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path)


def set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, border_hex: str = HEX_BORDER) -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f"""
        <w:tblBorders {nsdecls("w")}>
            <w:top w:val="single" w:sz="6" w:space="0" w:color="{border_hex}"/>
            <w:bottom w:val="single" w:sz="6" w:space="0" w:color="{border_hex}"/>
            <w:left w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>
            <w:right w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>
            <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>
            <w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>
        </w:tblBorders>
        """
    )
    tblPr.append(borders)


def add_page_number_to_run(run) -> None:
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = "PAGE"
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)


def add_heading_1(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(15)
    r.font.color.rgb = NAVY
    # Línea inferior sutil en el título principal
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="8" w:space="4" w:color="{HEX_ACCENT}"/></w:pBdr>')
    pPr.append(pBdr)


def add_heading_2(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.name = "Calibri"
    r.font.size = Pt(12)
    r.font.color.rgb = NAVY


def add_body(doc: Document, text: str, bold_prefix: str | None = None) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        rb.bold = True
        rb.font.name = "Calibri"
        rb.font.size = Pt(10.5)
        rb.font.color.rgb = DARK_TEXT
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.5)
    r.font.color.rgb = DARK_TEXT


def add_bullet(doc: Document, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.12
    rb = p.add_run(bold_prefix)
    rb.bold = True
    rb.font.name = "Calibri"
    rb.font.size = Pt(10.2)
    rb.font.color.rgb = DARK_TEXT
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(10.2)
    r.font.color.rgb = DARK_TEXT


def add_callout(doc: Document, title: str, text: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_shading(cell, HEX_CALLOUT)
    set_cell_margins(cell, top=110, bottom=110, left=160, right=140)
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}><w:left w:val="single" w:sz="24" w:space="0" w:color="{HEX_NAVY}"/>'
            f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/></w:tcBorders>'
        )
    )
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    rt = p.add_run(title + " ")
    rt.bold = True
    rt.font.name = "Calibri"
    rt.font.size = Pt(10.2)
    rt.font.color.rgb = NAVY
    rb = p.add_run(text)
    rb.font.name = "Calibri"
    rb.font.size = Pt(10.0)
    rb.font.color.rgb = DARK_TEXT
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(3)


def add_styled_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths_cm: list[float] | None = None) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)

    hdr_cells = table.rows[0].cells
    trPr = table.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))

    for i, h_text in enumerate(headers):
        cell = hdr_cells[i]
        set_cell_shading(cell, HEX_NAVY)
        set_cell_margins(cell, top=85, bottom=85, left=100, right=100)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h_text)
        r.bold = True
        r.font.name = "Calibri"
        r.font.size = Pt(9.3)
        r.font.color.rgb = RGBColor(255, 255, 255)

    for r_idx, row_vals in enumerate(rows):
        row_cells = table.rows[r_idx + 1].cells
        bg = HEX_LIGHT if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            cell = row_cells[c_idx]
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=70, bottom=70, left=100, right=100)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            r = p.add_run(str(val))
            r.font.name = "Calibri"
            r.font.size = Pt(9.0)
            r.font.color.rgb = DARK_TEXT
            if c_idx == 0:
                r.bold = True

    if col_widths_cm:
        for row in table.rows:
            for i, w_cm in enumerate(col_widths_cm):
                row.cells[i].width = Cm(w_cm)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def build_docx() -> Path:
    test_data = json.loads((EVIDENCIAS_DIR / "reporte_pruebas_funcionales_seguridad.json").read_text(encoding="utf-8"))
    cov_data = json.loads((EVIDENCIAS_DIR / "reporte_cobertura.json").read_text(encoding="utf-8"))
    load_data = json.loads((EVIDENCIAS_DIR / "reporte_pruebas_carga.json").read_text(encoding="utf-8"))

    lat_img = GRAFICOS_DIR / "grafico_latencias_carga.png"
    cov_img = GRAFICOS_DIR / "grafico_cobertura_modulos.png"
    biz_img = GRAFICOS_DIR / "grafico_proyeccion_negocio.png"
    generate_latency_chart(load_data, lat_img)
    generate_coverage_chart(cov_data, cov_img)
    generate_business_projection_chart(biz_img)

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(2.2)
        sec.bottom_margin = Cm(2.2)
        sec.left_margin = Cm(2.2)
        sec.right_margin = Cm(2.2)
        sec.different_first_page_header_footer = True

        # Encabezado y pie en páginas internas
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rh = hdr.add_run("INGENIERÍA DE SOFTWARE · NIVEL PROFESIONAL · PMV TURNOSEGURO v1.0")
        rh.font.name = "Calibri"
        rh.font.size = Pt(8.5)
        rh.font.color.rgb = MUTED

        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rf1 = ftr.add_run("Opción de Grado — Producto Mínimo Viable (PMV) · Página ")
        rf1.font.name = "Calibri"
        rf1.font.size = Pt(8.5)
        rf1.font.color.rgb = MUTED
        rf_pg = ftr.add_run()
        rf_pg.font.name = "Calibri"
        rf_pg.font.size = Pt(8.5)
        rf_pg.font.color.rgb = MUTED
        add_page_number_to_run(rf_pg)

    # --- PORTADA ---
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bc = banner.cell(0, 0)
    set_cell_shading(bc, HEX_NAVY)
    set_cell_margins(bc, top=220, bottom=220, left=220, right=220)
    bp = bc.paragraphs[0]
    br1 = bp.add_run("OPCIONES DE GRADO  |  INGENIERÍA DE SOFTWARE  |  NIVEL PROFESIONAL\n")
    br1.bold = True
    br1.font.name = "Calibri"
    br1.font.size = Pt(10)
    br1.font.color.rgb = RGBColor(219, 234, 254)
    br2 = bp.add_run("Producto Mínimo Viable (PMV): Módulo de Asignación Segura de Turnos")
    br2.bold = True
    br2.font.name = "Calibri"
    br2.font.size = Pt(20)
    br2.font.color.rgb = RGBColor(255, 255, 255)

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(14)
    p_sub.paragraph_format.space_after = Pt(16)
    rs = p_sub.add_run("TurnoSeguro PMV v1.0 — Autenticación robusta, control atómico anti-colisión, auditoría criptográfica SHA-256, pruebas de carga y seguridad proporcionales, y decisión estratégica de evolución.")
    rs.italic = True
    rs.font.name = "Calibri"
    rs.font.size = Pt(11.5)
    rs.font.color.rgb = ACCENT

    add_styled_table(
        doc,
        ["Campo de identificación", "Detalle (campos entre corchetes editables por el estudiante)"],
        [
            ["Programa académico", "Ingeniería de Software"],
            ["Nivel de formación", "Profesional"],
            ["Modalidad de opción de grado", "Producto Mínimo Viable (PMV)"],
            ["Autor(es)", "[Nombre(s) y Apellido(s) del Estudiante] — ID: [Documento / Código]"],
            ["Institución / Facultad", "[Nombre de la Institución Universitaria — Facultad / Escuela de Ingeniería]"],
            ["Docente / Acompañante", "[Nombre del Docente / Director de Opción de Grado]"],
            ["Fecha de elaboración", "12 de diciembre de 2026 (evidencias técnicas ejecutadas el 2026-12-13 UTC)"],
            ["Artefacto y repositorio", "pmv_turnos/ (TurnoSeguro v1.0.0) · Repositorio Git local + evidencias/ + docs/"],
        ],
        col_widths_cm=[5.2, 11.4],
    )

    add_callout(
        doc,
        "CRITERIO CENTRAL DEL NIVEL PROFESIONAL:",
        "Formular y resolver un problema complejo con sustento conceptual, criterio disciplinar, evaluación rigurosa y recomendaciones de alcance estratégico, argumentando cada conclusión a partir de evidencia verificable y distinguiendo explícitamente entre demostración ejecutada, hipótesis y proyección.",
    )

    doc.add_page_break()

    # --- RESUMEN EJECUTIVO ---
    add_heading_1(doc, "Resumen ejecutivo de hallazgos, limitaciones y decisión")
    l1 = load_data["scenario_l1_mixed_load"]
    l2 = load_data["scenario_l2_race_contention"]
    aud = load_data["post_load_audit_integrity"]

    add_body(
        doc,
        f"TurnoSeguro PMV v1.0 constituye un artefacto ejecutable de Ingeniería de Software desarrollado para validar en condiciones reproducibles una hipótesis prioritaria de uso, rendimiento y seguridad en la asignación de turnos. En la Fase A de validación técnica automatizada se aprobaron {test_data['passed']}/{test_data['total_tests']} pruebas ({test_data['success_rate_percent']}%) con una cobertura real medida de {cov_data['overall_coverage_percent']}% ({cov_data['total_executed_statements']}/{cov_data['total_executable_statements']} sentencias ejecutables sobre app/). En ejecución en vivo contra Uvicorn ASGI, el escenario L1 alcanzó {l1['throughput_req_per_sec']} req/s con latencia p95 de {l1['latency_ms']['p95']} ms (umbral < 500 ms) y 0,0% de errores 5xx; el escenario L2 de carrera crítica (100 intentos sobre 5 turnos) arrojó exactamente {l2['actual_bookings_201']} reservas confirmadas, {l2['controlled_conflicts_409']} conflictos HTTP 409 controlados y 0 sobreasignaciones, preservando 100% íntegra la cadena SHA-256 sobre {aud['total_entries']} eventos auditados.",
    )
    add_bullet(doc, "Limitaciones explícitas: ", "La evaluación con usuarios humanos (Fase B: tasa de éxito sin apoyo y satisfacción SUS) permanece pendiente de ejecución en campo (INC-004); no se inventan sesiones ni resultados. Asimismo, v1.0 opera en un único nodo (revocación/rate-limit en memoria y escritor único SQLite WAL, documentados en INC-002 e INC-003).")
    add_bullet(doc, "Decisión estratégica de iteración: ", "CONTINUAR E ITERAR hacia v1.1 (piloto controlado con 8–12 usuarios reales, despliegue HTTPS y purga/exportación de auditoría) antes de abordar el escalamiento horizontal v2.0 (PostgreSQL + Redis).")

    # --- 1. PROBLEMA ---
    add_heading_1(doc, "1. Problema, usuario y contexto")
    add_body(
        doc,
        "En servicios institucionales, universitarios y de atención ciudadana, la asignación de turnos mediante herramientas informales o módulos sin control transaccional origina cuatro fallos estructurales de Ingeniería de Software: (1) condiciones de carrera y sobreasignación en picos de demanda; (2) vulnerabilidades de autenticación, fuerza bruta e IDOR (OWASP Top 10 A01/A07); (3) carencia de una bitácora verificable frente a reclamos o auditorías de gobierno de datos; y (4) barreras de accesibilidad y experiencia de usuario.",
    )
    add_styled_table(
        doc,
        ["Perfil de usuario", "Necesidad principal", "Cuándo ocurre", "Impacto observable"],
        [
            ["Usuario solicitante", "Reservar y cancelar turnos de forma ágil, segura y con comprobante único.", "Picos de apertura de agenda o cambios de última hora.", "Turnos duplicados, desplazamiento en vano y pérdida de confianza."],
            ["Operador / Administrador", "Publicar franjas, monitorear ocupación y resolver disputas con trazabilidad.", "Alta demanda diaria y atención de quejas.", "Reprogramación manual costosa y falta de soporte probatorio."],
            ["Auditor / Gobierno de datos", "Verificar controles de seguridad, minimización de PII e integridad de registros.", "Revisiones de cumplimiento e incidentes.", "Imposibilidad de demostrar que los logs no fueron alterados."],
        ],
        col_widths_cm=[3.4, 4.4, 4.0, 4.8],
    )

    # --- 2. HIPÓTESIS ---
    add_heading_1(doc, "2. Hipótesis priorizadas, criterios de éxito y riesgos")
    add_bullet(doc, "H1 (Uso y flujo extremo a extremo): ", "Con autenticación segura e interfaz accesible WCAG 2.1 AA, los usuarios completan registro, reserva y cancelación sin inconsistencias de estado ni barreras estructurales.")
    add_bullet(doc, "H2 (Rendimiento y concurrencia ACID): ", "Mediante transacciones BEGIN IMMEDIATE, control optimista por versión e índice único parcial sobre SQLite WAL, el PMV sostiene 25 usuarios concurrentes con p95 < 500 ms, 0% errores 5xx y 0 sobreasignaciones.")
    add_bullet(doc, "H3 (Seguridad proporcional y auditoría SHA-256): ", "Con controles OWASP básicos, minimización de PII y encadenamiento SHA-256 transaccional, el módulo bloquea accesos indebidos y detecta el 100% de alteraciones sobre la bitácora.")

    add_styled_table(
        doc,
        ["Hip.", "Indicador y meta", "Unidad", "Fuente", "Periodo", "Límites declarados"],
        [
            ["H1", "Éxito pruebas funcionales y accesibilidad (Fase A): 100%", "%", "reporte_pruebas_funcionales_seguridad.json", "2026-12-13 UTC", "Valida flujo API y conformidad HTML/ARIA; no mide percepción humana."],
            ["H1", "Éxito sin apoyo ≥ 85% y SUS ≥ 75 (Fase B)", "% y 0–100", "Plantilla Fase B (Anexo C)", "Piloto v1.1 (pendiente)", "Pendiente de ejecución en campo (n = 8–12 voluntarios)."],
            ["H2", "Latencia p95 < 500 ms en L1 y L2", "ms", "reporte_pruebas_carga.json", "2026-12-13 UTC", "Entorno local 1 nodo Uvicorn sin latencia WAN/TLS externa."],
            ["H2", "Errores 5xx = 0% y sobreasignaciones = 0 en L2", "% y conteo", "reporte_pruebas_carga.json", "2026-12-13 UTC", "Válido hasta concurrencia moderada de 1 proceso SQLite WAL."],
            ["H3", "Pruebas OWASP = 100% y cobertura ≥ 80%", "%", "reporte_cobertura.json", "2026-12-13 UTC", "Cobertura sobre app/ (trace+AST); no sustituye pentest externo."],
            ["H3", "Cadena SHA-256 íntegra y detección de manipulación", "Booleano + ID", "TS-09 y reporte_pruebas_carga.json", "2026-12-13 UTC", "Sin anclaje externo WORM, un atacante root podría reescribir toda la tabla."],
        ],
        col_widths_cm=[1.0, 3.8, 1.8, 3.4, 2.3, 4.3],
    )

    add_heading_2(doc, "2.1 Matriz de riesgos principales (Adopción, Calidad, Gobierno de Datos y Escalabilidad)")
    add_styled_table(
        doc,
        ["ID", "Dimensión", "Riesgo", "Sev.", "Mitigación implementada y estado"],
        [
            ["R-01", "Calidad", "Sobreasignación por condición de carrera", "Crítica", "BEGIN IMMEDIATE + versión optimista + índice único parcial SQL. Probado: 0 colisiones."],
            ["R-02", "Seguridad", "Fuerza bruta, IDOR, CSRF, SQLi o escalamiento RBAC", "Crítica", "scrypt, bloqueo HTTP 423, RBAC, anti-IDOR, anti-CSRF y SQL parametrizado. Probado (TS-01..TS-11)."],
            ["R-03", "Gobierno datos", "Filtración de PII o alteración retroactiva de logs", "Alta", "Correo enmascarado + HMAC, redacción [REDACTED], retención 90 d, SHA-256. Probado (TS-09..10)."],
            ["R-04", "Adopción / UX", "Fricción por contraseña compleja o accesibilidad", "Media", "WCAG 2.1 AA, hints claros, foco visible. Técnico OK; pendiente piloto humano (Fase B)."],
            ["R-05", "Escalabilidad", "Bloqueo escritor único SQLite y estado en memoria", "Media", "WAL + busy_timeout=10s en v1.0; arquitectura desacoplada lista para PostgreSQL + Redis en v2.0."],
        ],
        col_widths_cm=[1.2, 2.3, 4.1, 1.5, 7.5],
    )

    # --- 3. PROPUESTA DE VALOR Y ALCANCE ---
    add_heading_1(doc, "3. Propuesta de valor, contraste de alternativas y alcance mínimo")
    add_body(
        doc,
        "El alcance mínimo se concentra en una única función crítica de aprendizaje: asignación segura y atómica de turnos autenticados con auditoría criptográfica verificable. Quedan explícitamente fuera del PMV v1.0 las notificaciones SMS/correo externo, federación SSO/OAuth2, multi-sede distribuida, pagos y aplicación móvil nativa.",
    )
    add_styled_table(
        doc,
        ["Dimensión", "Alternativa seleccionada (PMV v1.0)", "Alternativas contrastadas", "Sustento técnico y trade-off"],
        [
            ["Backend API", "FastAPI + Uvicorn (Python 3.12)", "Express.js (Node); Django + DRF", "Validación tipada Pydantic v2, OpenAPI nativo, ASGI eficiente y criptografía stdlib sin compilación C++ externa."],
            ["Persistencia", "SQLite 3 (WAL + índice único parcial)", "PostgreSQL 16; MongoDB", "Transacciones ACID reales con cero servidores externos para evaluación; capa database.py aislada para migrar a PostgreSQL en v2.0."],
            ["Seguridad / Sesión", "scrypt + HMAC-SHA256 + Cookie HttpOnly + X-Requested-With", "SHA-256 simple; Redis desde v1.0", "Protección frente a cracking offline, XSS y CSRF; trade-off aceptado: revocación en memoria (1 worker, INC-002)."],
            ["Auditoría", "Tabla append-only con hash-chain SHA-256 transaccional", "Archivos .log planos", "Garantiza acoplamiento atómico negocio-auditoría y detección determinística de manipulación directa."],
        ],
        col_widths_cm=[2.5, 4.2, 3.6, 6.3],
    )

    # --- 4. DISEÑO Y CONSTRUCCIÓN ---
    add_heading_1(doc, "4. Diseño y construcción del PMV")
    add_body(
        doc,
        "El artefacto ejecutable (pmv_turnos/) se estructuró en cuatro capas desacopladas: presentación accesible (app/static/: HTML5 semántico, CSS de alto contraste, JS estricto sin innerHTML ni estilos/scripts inline), capa HTTP y seguridad transversal (app/main.py y app/security.py), servicios de dominio y auditoría (app/services.py y app/audit.py) y persistencia ACID (app/database.py).",
    )
    add_bullet(doc, "Gobierno de datos y privacidad por diseño: ", "En la tabla users no se guarda el correo electrónico en texto plano (solo email_masked y email_hash HMAC-SHA256); se exige consentimiento explícito en el registro; scrub_metadata() redacta automáticamente claves sensibles ([REDACTED]) y la política de retención de bitácora (90 días) es parametrizable por variable de entorno.")
    add_bullet(doc, "Accesibilidad WCAG 2.1 AA y seguridad OWASP: ", "Incluye lang='es', enlace skip-link, landmarks semánticos, 100% asociación <label for>, :focus-visible, aria-live='polite', CSP estricta (default-src 'self'), X-Frame-Options: DENY, nosniff, Cache-Control: no-store y bloqueo de cuenta tras 5 intentos fallidos.")
    add_bullet(doc, "Instalación y ejecución demostrable: ", "Desde la raíz del proyecto: pip install -r pmv_turnos\\requirements.txt y python pmv_turnos\\run.py --host 127.0.0.1 --port 8000 (interfaz en http://127.0.0.1:8000/, OpenAPI en /docs). Las cuentas de demostración local (usuario.demo / TurnoDemo#2026 y admin / AdminTurno#2026) solo se crean cuando TURNOSEGURO_SEED_DEMO=true.")

    # --- 5. PLAN DE VALIDACIÓN ---
    add_heading_1(doc, "5. Plan de validación (Fase A técnica y Fase B humana)")
    add_body(
        doc,
        "El plan de validación distingue dos fases complementarias (detalladas en docs/Anexo_C_Protocolo_Validacion_y_Casos_Prueba.md): la Fase A (ejecutada el 2026-12-13) abarca 22 pruebas automatizadas (8 funcionales TF-01..08, 11 de seguridad/auditoría TS-01..11, 3 de accesibilidad/CSP TA-01..03), cobertura real multihilo (trace + AST) y 2 escenarios de carga/concurrencia en vivo contra Uvicorn (L1 y L2). La Fase B (pendiente de campo) protocoliza sesiones moderadas con 8–12 usuarios voluntarios seudonimizados (P01..P12), consentimiento informado, 4 tareas observables (U-01..U-04) y cuestionario SUS.",
    )

    # --- 6. RESULTADOS ---
    add_heading_1(doc, "6. Resultados de la prueba (Evidencia real ejecutada)")
    add_styled_table(
        doc,
        ["Dimensión evaluada", "Meta definida", "Resultado real medido (2026-12-13 UTC)", "Estado"],
        [
            ["Pruebas funcionales (TF-01..TF-08)", "100% aprobadas", "100,0% (8/8 aprobadas)", "Cumplido"],
            ["Pruebas seguridad y auditoría (TS-01..TS-11)", "100% aprobadas", "100,0% (11/11 aprobadas)", "Cumplido"],
            ["Accesibilidad WCAG / CSP / DOM-XSS (TA-01..03)", "100% aprobadas", "100,0% (3/3 aprobadas)", "Cumplido"],
            ["Cobertura real de código (app/)", "≥ 80%", f"{cov_data['overall_coverage_percent']}% ({cov_data['total_executed_statements']}/{cov_data['total_executable_statements']} sentencias)", "Cumplido"],
            ["Carga mixta L1 (25 usuarios, 250 req)", "p95 < 500 ms y 0% 5xx", f"{l1['throughput_req_per_sec']} req/s | p50={l1['latency_ms']['p50']} ms | p95={l1['latency_ms']['p95']} ms | 0% 5xx", "Cumplido"],
            ["Carrera crítica L2 (5 rondas × 20 usuarios)", "5 HTTP 201, 95 HTTP 409, 0 colisiones", f"{l2['actual_bookings_201']} HTTP 201 | {l2['controlled_conflicts_409']} HTTP 409 | 0 errores | 0 sobreasignaciones | p95={l2['latency_ms']['p95']} ms", "Cumplido"],
            ["Integridad bitácora SHA-256", "100% íntegra + detección manipulación", f"Válida ({aud['total_entries']}/{aud['total_entries']} eventos post-carga) y alteración detectada en id=1 (TS-09)", "Cumplido"],
            ["Piloto con usuarios humanos (Fase B)", "≥ 85% éxito y SUS ≥ 75", "Pendiente de ejecución en campo (protocolo completo en Anexo C)", "Pendiente"],
        ],
        col_widths_cm=[4.5, 3.4, 6.7, 2.0],
    )

    p_img1 = doc.add_paragraph()
    p_img1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img1.add_run().add_picture(str(lat_img), width=Inches(6.2))
    p_cap1 = doc.add_paragraph("Figura 1. Distribución real de latencias (ms) en los escenarios L1 y L2 frente al umbral objetivo de 500 ms. Fuente: evidencias/reporte_pruebas_carga.json.")
    p_cap1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap1.runs[0].font.size = Pt(8.8)
    p_cap1.runs[0].italic = True
    p_cap1.runs[0].font.color.rgb = MUTED

    p_img2 = doc.add_paragraph()
    p_img2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img2.add_run().add_picture(str(cov_img), width=Inches(6.2))
    p_cap2 = doc.add_paragraph("Figura 2. Cobertura real de sentencias ejecutables por módulo en pmv_turnos/app/ tras corrección multihilo (INC-001). Fuente: evidencias/reporte_cobertura.json.")
    p_cap2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap2.runs[0].font.size = Pt(8.8)
    p_cap2.runs[0].italic = True
    p_cap2.runs[0].font.color.rgb = MUTED

    add_heading_2(doc, "6.1 Registro resumido de incidencias técnicas reales")
    add_styled_table(
        doc,
        ["ID", "Componente", "Hallazgo real observado", "Resolución / Estado"],
        [
            ["INC-001", "tests/run_all_tests.py", "Primera corrida reportó 13,38% de cobertura por ejecución ASGI en hilos secundarios anyio.", "Cerrada: se instrumentó threading.settrace; cobertura real verificada en 90,25%."],
            ["INC-002", "app/security.py", "Lista de revocación y rate-limiter residen en memoria de un solo proceso.", "Abierta (aceptada v1.0): migración a Redis planificada en BL-05 (v2.0)."],
            ["INC-003", "app/database.py", "Serialización de escrituras en SQLite WAL bajo contención elevada.", "Mitigada en v1.0 (0% errores, p95=226 ms); migración a PostgreSQL en BL-05."],
            ["INC-004", "Validación Fase B", "Sin sesiones con usuarios humanos ejecutadas todavía.", "Documentada con transparencia ética; protocolo listo en Anexo C (BL-01)."],
        ],
        col_widths_cm=[1.6, 3.2, 5.8, 6.0],
    )

    # --- 7. APRENDIZAJES Y SIGUIENTE ITERACIÓN ---
    add_heading_1(doc, "7. Aprendizajes, análisis estratégico y siguiente iteración")
    add_body(
        doc,
        "El contraste empírico demuestra que las hipótesis H2 (rendimiento/concurrencia) y H3 (seguridad/auditoría) se cumplen con margen amplio dentro del alcance del PMV, mientras que H1 queda validada técnicamente pero condicionada al piloto con usuarios humanos (Fase B). Desde una perspectiva estratégica de Ingeniería de Software, el sistema prueba que seguridad por diseño, minimización de PII y auditoría criptográfica son compatibles con latencias sub-300 ms sin sobrecosto arquitectónico prematuro.",
    )
    add_callout(
        doc,
        "DECISIÓN DE ITERACIÓN:",
        "CONTINUAR E ITERAR hacia la versión v1.1 (piloto controlado de campo con 8–12 usuarios reales, despliegue con HTTPS/HSTS y automatización de retención/exportación de auditoría) antes de comprometer recursos en el escalamiento horizontal v2.0 (PostgreSQL + Redis + anclaje externo WORM).",
    )
    add_heading_2(doc, "7.1 Backlog priorizado por Valor vs. Esfuerzo")
    add_styled_table(
        doc,
        ["Prio", "ID", "Cambio propuesto", "Versión", "Valor", "Esf.", "V/E"],
        [
            ["1", "BL-01", "Ejecutar piloto de usabilidad Fase B (8–12 usuarios, U-01..U-04, SUS) y ajustar UX", "v1.1", "5", "2", "2,50"],
            ["2", "BL-02", "Exportación firmada de auditoría (CSV/JSON) y archivado/purga automática a 90 días", "v1.1", "4", "2", "2,00"],
            ["3", "BL-03", "Notificaciones transaccionales opcionales de confirmación/recordatorio (opt-in)", "v1.1", "4", "2", "2,00"],
            ["4", "BL-04", "Proxy inverso TLS (HTTPS obligatorio, HSTS, cookie_secure=true) y gestor de secretos", "v1.1", "5", "3", "1,67"],
            ["5", "BL-05", "Migración a PostgreSQL (SELECT FOR UPDATE) + Redis para escalamiento multi-worker", "v2.0", "5", "4", "1,25"],
            ["6", "BL-06", "Observabilidad (OpenTelemetry/Prometheus) y anclaje externo inmutable WORM", "v2.0", "4", "4", "1,00"],
        ],
        col_widths_cm=[1.1, 1.5, 8.6, 1.4, 1.3, 1.2, 1.5],
    )

    add_heading_2(doc, "7.2 Desarrollo de la idea de negocio SaaS y avances a 90 días (Proyección)")
    add_body(
        doc,
        "Como proyección de sostenibilidad organizacional del nivel Profesional, TurnoSeguro se plantea como un servicio SaaS B2B dirigido inicialmente a dependencias universitarias, oficinas de trámites locales, IPS pequeñas y firmas de servicios (beachhead market). Su diferenciador central combina control atómico cero colisiones, cumplimiento de protección de datos (Ley 1581 de 2012), accesibilidad WCAG 2.1 AA y auditoría criptográfica SHA-256 desde el plan base.",
    )
    add_styled_table(
        doc,
        ["Plan SaaS propuesto", "Precio/mes", "Capacidad y alcance", "Segmento objetivo"],
        [
            ["Piloto / Académico", "$0 USD", "1 sede · hasta 200 turnos/mes · auditoría 30 días", "Validación inicial y pilotos de 30 días"],
            ["Estándar PYME", "$49 USD (~$196k COP)", "1 sede · hasta 3.000 turnos/mes · 5 operadores · auditoría 90 d + exportación", "Oficinas universitarias, consultorios, notarías y PYMEs"],
            ["Institucional Pro", "$149 USD (~$596k COP)", "Hasta 5 sedes · retención 365 d + anclaje WORM · PostgreSQL/Redis + SLA (v2.0)", "Instituciones multicampus, IPS medianas y entidades locales"],
        ],
        col_widths_cm=[3.2, 3.2, 6.2, 4.0],
    )
    p_img3 = doc.add_paragraph()
    p_img3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img3.add_run().add_picture(str(biz_img), width=Inches(6.2))
    p_cap3 = doc.add_paragraph("Figura 3. Proyección financiera SaaS a 12 meses (MRR vs. OPEX, equilibrio operativo en 12 clientes / Mes 9 escenario Base). Nota: estimación proyectada sujeta a validación comercial en v1.1 (Anexo E).")
    p_cap3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap3.runs[0].font.size = Pt(8.8)
    p_cap3.runs[0].italic = True
    p_cap3.runs[0].font.color.rgb = MUTED

    add_bullet(doc, "Avances inmediatos (90 días): ", "Mes 1: piloto UX Fase B (8–12 usuarios) + 10 entrevistas B2B + despliegue HTTPS; Mes 2: 2–3 pilotos reales de 30 días (v1.1 con exportación y notificaciones opt-in); Mes 3: decisión Go/No-Go comercial hacia v2.0 (PostgreSQL + Redis) condicionada a conversión ≥ 50% (ver detalle completo en Anexo E y Plan_de_Negocio_y_Avances_TurnoSeguro.docx).")

    # --- 8. VERIFICACIÓN, FICHA Y ÉTICA ---
    add_heading_1(doc, "8. Verificación antes de presentar y consideraciones éticas")
    add_styled_table(
        doc,
        ["Criterio de verificación (Sección 7 del Manual)", "Estado", "Respaldo verificable"],
        [
            ["Problema, objetivos y resultado final alineados", "Cumplido", "Coherencia completa en Apartados 1–7."],
            ["Todos los apartados desarrollados con evidencia", "Cumplido", "Artefacto pmv_turnos/, evidencias/ y docs/Anexo_A..D."],
            ["Alcance realista del nivel Profesional", "Cumplido", "Contraste de alternativas, pruebas de carga/seguridad y análisis estratégico."],
            ["Afirmaciones apoyadas en datos/fuentes identificables", "Cumplido", "Reportes JSON/TXT fechados + referencias APA 7.ª ed."],
            ["Respeto a derechos de uso, confidencialidad y permisos", "Cumplido", "Licencia MIT, datos sintéticos en Fase A, consentimiento listo en Fase B."],
            ["Identificación honesta de límites y aspectos por validar", "Cumplido", "INC-002, INC-003 e INC-004 declarados explícitamente."],
            ["Documento legible con anexos localizables", "Cumplido", "Paquete en Markdown y Word (.docx) + README.md."],
        ],
        col_widths_cm=[6.5, 2.2, 7.9],
    )

    add_bullet(doc, "Privacidad, credenciales y licencias: ", "Licencia MIT (LICENSE), cero secretos productivos codificados, correo enmascarado + huella HMAC y credenciales demo aisladas al modo local.")
    add_bullet(doc, "Distinción ética entre demostración, hipótesis y proyección: ", "Lo demostrado (22/22 pruebas, 90,25% cobertura, carga L1/L2, integridad SHA-256) se separa estrictamente de lo pendiente en campo (Fase B humana) y de las proyecciones de v2.0.")
    add_bullet(doc, "Declaración transparente de uso de IA: ", "Se utilizaron herramientas de asistencia de IA como apoyo en estructuración, código base, pruebas y maquetación. Todo el software fue ejecutado, depurado (incluyendo INC-001), verificado localmente y revisado críticamente sin fabricar fuentes ni resultados humanos.")

    # --- 9. REFERENCIAS APA ---
    add_heading_1(doc, "9. Referencias bibliográficas (Normas APA 7.ª edición)")
    refs = [
        "Bass, L., Clements, P., & Kazman, R. (2021). Software architecture in practice (4th ed.). Addison-Wesley Professional.",
        "Blank, S., & Dorf, B. (2012). The startup owner's manual: The step-by-step guide for building a great company. K&S Ranch.",
        "Congreso de la República de Colombia. (2012). Ley Estatutaria 1581 de 2012, por la cual se dictan disposiciones generales para la protección de datos personales. Diario Oficial No. 48.587.",
        "Grassi, P. A., Fenton, J. L., Newton, E. M., Perlner, R. A., Regenscheid, A. R., Burr, W. E., Richer, J. P., Lefkovitz, N. B., Danker, J. M., Choong, Y.-Y., Greene, K. K., & Theofanos, M. F. (2017). Digital identity guidelines: Authentication and lifecycle management (NIST Special Publication 800-63B). National Institute of Standards and Technology. https://doi.org/10.6028/NIST.SP.800-63b",
        "International Organization for Standardization. (2023). Systems and software engineering — Systems and software Quality Requirements and Evaluation (SQuaRE) — Product quality model (ISO/IEC 25010:2023).",
        "Osterwalder, A., & Pigneur, Y. (2010). Business model generation: A handbook for visionaries, game changers, and challengers. John Wiley & Sons.",
        "OWASP Foundation. (2021). OWASP Top 10:2021 — The ten most critical web application security risks. https://owasp.org/Top10/",
        "OWASP Foundation. (2021). OWASP Application Security Verification Standard (ASVS) 4.0.3. https://owasp.org/www-project-application-security-verification-standard/",
        "Presidencia de la República de Colombia. (2013). Decreto 1377 de 2013, por el cual se reglamenta parcialmente la Ley 1581 de 2012. Diario Oficial No. 48.834.",
        "Ries, E. (2011). The lean startup: How today's entrepreneurs use continuous innovation to create radically successful businesses. Crown Business.",
        "Sommerville, I. (2016). Software engineering (10th ed.). Pearson Education.",
        "World Wide Web Consortium (W3C). (2018). Web Content Accessibility Guidelines (WCAG) 2.1. https://www.w3.org/TR/WCAG21/",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.12
        r = p.add_run(ref)
        r.font.name = "Calibri"
        r.font.size = Pt(9.8)
        r.font.color.rgb = DARK_TEXT

    # --- ÍNDICE DE ANEXOS DEL PAQUETE ---
    add_heading_1(doc, "10. Mapa de anexos y evidencias localizables del paquete")
    add_styled_table(
        doc,
        ["Anexo / Artefacto", "Ubicación en el paquete", "Contenido principal"],
        [
            ["Anexo A", "docs/Anexo_A_Ficha_Inicio_y_Hipotesis.md", "Ficha editable de inicio (Sección 8), fichas de hipótesis y matriz de riesgos."],
            ["Anexo B", "docs/Anexo_B_Arquitectura_y_Manual_de_Uso.md", "Contraste de alternativas, diagrama de arquitectura, gobierno de datos y manual breve de uso."],
            ["Anexo C", "docs/Anexo_C_Protocolo_Validacion_y_Casos_Prueba.md", "Casos de prueba fechados (Fase A) y protocolo + consentimiento para usuarios humanos (Fase B)."],
            ["Anexo D", "docs/Anexo_D_Bitacora_Decisiones_y_Backlog.md", "Registro de decisiones ADRs, decisión de iteración y backlog priorizado v1.1 / v2.0."],
            ["Anexo E", "docs/Anexo_E_Idea_de_Negocio_y_Viabilidad.md", "Desarrollo de la idea de negocio SaaS, Business Model Canvas, análisis competitivo, finanzas y plan de avances 90 días."],
            ["Plan de Negocio", "entrega/Plan_de_Negocio_y_Avances_TurnoSeguro.docx", "Entregable ejecutivo independiente de Idea de Negocio, modelo SaaS y plan de avances."],
            ["Software PMV", "pmv_turnos/", "Aplicación ejecutable FastAPI + SQLite WAL + UI WCAG 2.1 AA + suite de pruebas."],
            ["Evidencias", "evidencias/", "Reportes JSON/TXT de pruebas, cobertura, carga L1/L2, incidencias, gráficos e historial Git."],
        ],
        col_widths_cm=[3.0, 6.2, 7.4],
    )

    ENTREGA_DIR.mkdir(parents=True, exist_ok=True)
    out_docx = ENTREGA_DIR / "Documento_Final_PMV_TurnoSeguro_Profesional.docx"
    doc.save(str(out_docx))
    return out_docx


def build_business_plan_docx(biz_img: Path) -> Path:
    """Genera el documento Word ejecutivo independiente de Idea de Negocio y Plan de Avances."""
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(2.1)
        sec.bottom_margin = Cm(2.1)
        sec.left_margin = Cm(2.1)
        sec.right_margin = Cm(2.1)
        sec.different_first_page_header_footer = True

        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rh = hdr.add_run("TURNOSEGURO SaaS · IDEA DE NEGOCIO, VIABILIDAD Y PLAN DE AVANCES (NIVEL PROFESIONAL)")
        rh.font.name = "Calibri"
        rh.font.size = Pt(8.5)
        rh.font.color.rgb = MUTED

        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rf1 = ftr.add_run("Anexo E — Plan de Negocio y Avances TurnoSeguro · Página ")
        rf1.font.name = "Calibri"
        rf1.font.size = Pt(8.5)
        rf1.font.color.rgb = MUTED
        rf_pg = ftr.add_run()
        rf_pg.font.name = "Calibri"
        rf_pg.font.size = Pt(8.5)
        rf_pg.font.color.rgb = MUTED
        add_page_number_to_run(rf_pg)

    # Portada compacta ejecutiva
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bc = banner.cell(0, 0)
    set_cell_shading(bc, HEX_NAVY)
    set_cell_margins(bc, top=200, bottom=200, left=200, right=200)
    bp = bc.paragraphs[0]
    r1 = bp.add_run("AVANCE ESTRATÉGICO Y COMERCIAL  |  INGENIERÍA DE SOFTWARE — NIVEL PROFESIONAL\n")
    r1.bold = True
    r1.font.name = "Calibri"
    r1.font.size = Pt(9.5)
    r1.font.color.rgb = RGBColor(219, 234, 254)
    r2 = bp.add_run("Idea de Negocio, Modelo SaaS y Plan de Avances: TurnoSeguro")
    r2.bold = True
    r2.font.name = "Calibri"
    r2.font.size = Pt(19)
    r2.font.color.rgb = RGBColor(255, 255, 255)

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(10)
    p_sub.paragraph_format.space_after = Pt(12)
    rs = p_sub.add_run("Evolución empresarial del Producto Mínimo Viable TurnoSeguro v1.0 hacia una plataforma B2B de asignación segura de turnos, privacidad por diseño y auditoría verificable SHA-256.")
    rs.italic = True
    rs.font.name = "Calibri"
    rs.font.size = Pt(11)
    rs.font.color.rgb = ACCENT

    add_callout(
        doc,
        "DISTINCIÓN METODOLÓGICA Y ÉTICA:",
        "Las capacidades técnicas del núcleo (0 sobreasignaciones en L2, 158,6 req/s, p95 = 264,55 ms, 22/22 pruebas, integridad SHA-256) están demostradas en el PMV v1.0. Las tarifas, proyecciones de clientes, punto de equilibrio y economía unitaria presentados a continuación son estimaciones e hipótesis comerciales sujetas a validación en campo (Fase B / pilotos v1.1).",
    )

    add_heading_1(doc, "1. Oportunidad de mercado y propuesta de valor")
    add_body(
        doc,
        "Miles de dependencias universitarias, oficinas de trámites locales, IPS pequeñas, consultorios y firmas de servicios en Colombia y Latinoamérica operan sus agendas con herramientas informales (Excel, WhatsApp, formularios abiertos) expuestas a sobreasignaciones, reclamos sin respaldo y riesgos frente a la Ley 1581 de 2012, mientras las suites corporativas de gestión de filas resultan costosas y lentas de implementar. TurnoSeguro captura el segmento intermedio desatendido ofreciendo despliegue web rápido, precio SaaS predecible y garantías de ingeniería profesional.",
    )
    add_styled_table(
        doc,
        ["Atributo diferenciador", "Gestión informal (Excel/WhatsApp)", "Agendas genéricas (Calendly/Bookings)", "Suites Enterprise (Qmatic/ACF)", "TurnoSeguro SaaS"],
        [
            ["Cero colisiones ACID en ráfagas", "Nulo", "Individual", "Muy alto", "Verificado (0 colisiones L2)"],
            ["Auditoría criptográfica SHA-256", "No", "No (logs planos)", "Solo planes altos", "Nativa desde plan base"],
            ["Privacidad por diseño (Ley 1581)", "Riesgo alto", "Estándar genérico", "Requiere consultoría", "Nativa (PII enmascarado + consent.)"],
            ["Accesibilidad WCAG 2.1 AA (ES)", "Baja", "Media–Alta", "Variable", "Verificada (TA-01..TA-03)"],
            ["Precio mensual estimado/sede", "$0 (alto costo oculto)", "$10–$20/usuario", "$300–$1.500+ USD", "$0 piloto · $49 · $149 USD"],
        ],
        col_widths_cm=[3.6, 2.8, 3.2, 3.2, 4.0],
    )

    add_heading_1(doc, "2. Segmentos objetivo y Business Model Canvas")
    add_bullet(doc, "Beachhead Market (Meses 1–6): ", "Dependencias universitarias (registro, bienestar, asesorías, soporte TI) y centros locales de trámites, por su alta sensibilidad a picos de demanda, accesibilidad y auditoría.")
    add_bullet(doc, "Segmento de expansión (Meses 6–12): ", "IPS pequeñas, laboratorios, consultorios odontológicos/médicos y firmas jurídicas o contables que requieren cumplimiento de datos personales y reducción de reprocesos.")

    add_styled_table(
        doc,
        ["Bloque del Canvas", "Definición operativa para TurnoSeguro"],
        [
            ["1. Segmentos de clientes", "B2B institucional/educativo (beachhead) + IPS pequeñas y servicios profesionales en Colombia/LATAM."],
            ["2. Propuesta de valor", "Asignación cero colisiones (ACID), auditoría verificable SHA-256, privacidad Ley 1581 y accesibilidad WCAG 2.1 AA sin hardware."],
            ["3. Canales", "Pilotos directos de 30 días, demos interactivas web, alianzas con consultores TI/calidad y referidos institucionales."],
            ["4. Relación con clientes", "Onboarding asistido en piloto, autoservicio documentado y soporte por ticket con SLA según plan."],
            ["5. Fuentes de ingresos", "Suscripción SaaS mensual/anual ($0 Piloto · $49 Estándar · $149 Institucional Pro) + setup opcional."],
            ["6. Recursos clave", "Código PMV FastAPI + motor ACID + auditoría SHA-256 + suite automatizada (90,25% cobertura) + equipo de Ingeniería."],
            ["7. Actividades clave", "Ejecución piloto Fase B, endurecimiento HTTPS v1.1, migración PostgreSQL/Redis v2.0 y captación B2B."],
            ["8. Socios clave", "Proveedores cloud gestionados, pasarela correo transaccional opt-in, incubadoras universitarias y consultores legales/TI."],
            ["9. Estructura de costos", "OPEX esbelto: $350 USD/mes en fase piloto (M1–M4) y $750 USD/mes en operación comercial (M5–M12)."],
        ],
        col_widths_cm=[4.2, 12.6],
    )

    add_heading_1(doc, "3. Modelo de ingresos, economía unitaria y proyección a 12 meses")
    add_styled_table(
        doc,
        ["Plan SaaS", "Precio USD/mes", "Referencia COP/mes", "Alcance principal"],
        [
            ["Piloto / Académico", "$0", "$0", "1 sede · hasta 200 turnos/mes · auditoría 30 días · 1 admin."],
            ["Estándar PYME", "$49", "$196.000", "1 sede · hasta 3.000 turnos/mes · 5 operadores · auditoría 90 d + CSV/JSON + correo opt-in."],
            ["Institucional Pro", "$149", "$596.000", "Hasta 5 sedes · retención 365 d + anclaje WORM · PostgreSQL/Redis dedicado + SLA (v2.0)."],
        ],
        col_widths_cm=[3.2, 2.5, 3.0, 8.1],
    )
    add_styled_table(
        doc,
        ["Escenario (Año 1)", "Clientes M12", "MRR M12", "Ingresos Año 1", "OPEX Año 1", "Resultado Año 1", "Mes equilibrio"],
        [
            ["Conservador", "10 clientes", "$690 USD", "$3.830 USD", "$7.400 USD", "-$3.570 USD", "Mes 13–14"],
            ["Base (Objetivo)", "18 clientes", "$1.282 USD", "$7.526 USD", "$7.400 USD", "+$126 USD", "Mes 9"],
            ["Optimista", "28 clientes", "$2.172 USD", "$12.715 USD", "$8.200 USD", "+$4.515 USD", "Mes 6"],
        ],
        col_widths_cm=[2.6, 2.2, 2.2, 2.5, 2.3, 2.6, 2.4],
    )
    add_bullet(doc, "Economía unitaria proyectada (Hipótesis): ", "ARPU ponderado $74 USD/mes (75% Estándar / 25% Pro) · Margen bruto ~85% ($63 USD/mes) · Punto de equilibrio fase comercial = 12 clientes pagos · CAC objetivo ≤ $220 USD (payback ~3,5 meses) · LTV estimado $1.575 USD (LTV/CAC ≈ 7,1x).")

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(str(biz_img), width=Inches(6.3))
    p_cap = doc.add_paragraph("Figura 1. Proyección comparativa de Ingreso Mensual Recurrente (MRR) frente a OPEX mensual en tres escenarios a 12 meses. Fuente: elaboración propia con supuestos explícitos del Anexo E.")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.runs[0].font.size = Pt(8.8)
    p_cap.runs[0].italic = True
    p_cap.runs[0].font.color.rgb = MUTED

    add_heading_1(doc, "4. Estrategia Go-To-Market, marco legal y plan de avances (90 días)")
    add_styled_table(
        doc,
        ["Horizonte", "Avances técnicos (Producto)", "Avances de negocio (Mercado)", "Hito verificable"],
        [
            ["Mes 1 (Días 1–30)", "Piloto UX Fase B (BL-01) + empaquetado Docker y proxy TLS HTTPS (BL-04).", "10 entrevistas B2B (guion Anexo E.7), validación de precios y captación de 2–3 pilotos.", "Reporte SUS real + Informe entrevistas B2B + 2 acuerdos piloto."],
            ["Mes 2 (Días 31–60)", "Exportación firmada de auditoría + purga 90 d (BL-02) y correo opt-in (BL-03).", "Operación de 2–3 pilotos gratuitos de 30 días midiendo ahorro operativo y NPS.", "Versión v1.1 en piloto real + tablero de adopción en campo."],
            ["Mes 3 (Días 61–90)", "Migración PostgreSQL + Redis multi-tenant (BL-05/06) solo si se valida tracción.", "Conversión ≥ 50% de pilotos a suscripción o carta de intención (LOI) + DPA Ley 1581.", "Decisión Go/No-Go a v2.0 + primeros ingresos recurrentes (MRR)."],
        ],
        col_widths_cm=[2.6, 4.9, 5.1, 4.2],
    )
    add_bullet(doc, "Cumplimiento legal y propiedad intelectual: ", "Alineado a la Ley Estatutaria 1581 de 2012 y Decreto 1377 de 2013 (cliente como Responsable, TurnoSeguro como Encargado mediante DPA). Base académica v1.0 bajo licencia MIT; módulos SaaS multi-tenant bajo modelo open-core/comercial respetando licencias permisivas de dependencias.")
    add_bullet(doc, "Instrumento de validación B2B listo: ", "El guion completo de 6 preguntas para entrevistas de descubrimiento comercial y validación de precio se encuentra en docs/Anexo_E_Idea_de_Negocio_y_Viabilidad.md (sección E.7).")

    ENTREGA_DIR.mkdir(parents=True, exist_ok=True)
    out_biz = ENTREGA_DIR / "Plan_de_Negocio_y_Avances_TurnoSeguro.docx"
    doc.save(str(out_biz))
    return out_biz


if __name__ == "__main__":
    output = build_docx()
    biz_output = build_business_plan_docx(GRAFICOS_DIR / "grafico_proyeccion_negocio.png")
    print(f"Documento Word principal generado en: {output}")
    print(f"Documento Word de Idea de Negocio generado en: {biz_output}")
