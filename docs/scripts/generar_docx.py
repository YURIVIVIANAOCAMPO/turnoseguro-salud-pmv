"""Generador reproducible del documento Word (.docx) y gráficos reales de evidencias."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Cm, Inches, Pt, RGBColor

DEMO_URL = "https://yurivivianaocampo.github.io/turnoseguro-salud-pmv/"
REPO_URL = "https://github.com/YURIVIVIANAOCAMPO/turnoseguro-salud-pmv"
BLOB_BASE = f"{REPO_URL}/blob/main"
TREE_BASE = f"{REPO_URL}/tree/main"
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
    """Genera gráfico de proyección en pesos colombianos (millones de COP/mes) a 12 meses."""
    W, H = 1200, 620
    img = Image.new("RGB", (W, H), "#FFFFFF")
    draw = ImageDraw.Draw(img)

    f_title = load_font(25, bold=True)
    f_sub = load_font(16)
    f_lbl = load_font(15, bold=True)
    f_val = load_font(14, bold=True)
    f_axis = load_font(15)

    draw.text((60, 24), "Proyección financiera a 12 meses en Colombia: Ingreso Mensual (COP) vs. Gastos Operativos", fill="#0F2C59", font=f_title)
    draw.text((60, 58), "PROYECCIÓN SUJETA A VALIDACIÓN COMERCIAL (Millones de COP/mes · ARPU $299.000 · Equilibrio: 12 IPS/consultorios en Mes 9)", fill="#4A5568", font=f_sub)

    months = [f"M{m}" for m in range(1, 13)]
    # Valores en millones de COP (coinciden exactamente al peso con el documento)
    imr_cons = [0.000, 0.199, 0.398, 0.597, 0.796, 0.995, 1.393, 1.592, 1.990, 2.191, 2.591, 2.790]
    imr_base = [0.199, 0.597, 0.995, 1.393, 1.791, 2.189, 2.587, 2.985, 3.588, 4.186, 4.784, 5.182]
    imr_opt = [0.398, 0.796, 1.393, 1.990, 2.786, 3.588, 4.584, 5.580, 6.378, 7.176, 7.974, 8.772]
    gastos = [1.400, 1.400, 1.400, 1.400, 3.000, 3.000, 3.000, 3.000, 3.000, 3.000, 3.000, 3.000]

    left, top, right, bottom = 105, 115, 1125, 505
    max_y = 9.6
    chart_w = right - left
    chart_h = bottom - top

    for val in [0, 2, 4, 6, 8]:
        y = int(bottom - (val / max_y) * chart_h)
        draw.line([(left, y), (right, y)], fill="#E2E8F0", width=1)
        draw.text((20, y - 10), f"${val}M", fill="#4A5568", font=f_axis)

    draw.text((20, top - 14), "COP", fill="#4A5568", font=f_lbl)

    def pts(series):
        out = []
        for idx, val in enumerate(series):
            x = int(left + (idx / 11.0) * chart_w)
            y = int(bottom - (val / max_y) * chart_h)
            out.append((x, y))
        return out

    for idx, m_lbl in enumerate(months):
        x = int(left + (idx / 11.0) * chart_w)
        draw.line([(x, bottom), (x, bottom + 6)], fill="#94A3B8", width=1)
        draw.text((x - 12, bottom + 12), m_lbl, fill="#1A202C", font=f_lbl)

    p_gastos = pts(gastos)
    p_cons = pts(imr_cons)
    p_base = pts(imr_base)
    p_opt = pts(imr_opt)

    for series_pts, color, width in [
        (p_gastos, "#B84A00", 4),
        (p_cons, "#64748B", 3),
        (p_base, "#0F2C59", 5),
        (p_opt, "#135D2B", 4),
    ]:
        draw.line(series_pts, fill=color, width=width)
        for (px, py) in series_pts:
            r = 5 if width >= 4 else 4
            draw.ellipse([px - r, py - r, px + r, py + r], fill=color, outline="#FFFFFF")

    bx, by = p_base[8]
    draw.ellipse([bx - 9, by - 9, bx + 9, by + 9], outline="#B84A00", width=3)
    draw.text((bx - 125, by - 36), "Equilibrio Base (M9: $3,59M)", fill="#0F2C59", font=f_val)

    draw.text((p_opt[-1][0] - 66, p_opt[-1][1] - 26), "$8,77M", fill="#135D2B", font=f_val)
    draw.text((p_base[-1][0] - 66, p_base[-1][1] - 26), "$5,18M", fill="#0F2C59", font=f_val)
    draw.text((p_cons[-1][0] - 60, p_cons[-1][1] + 10), "$2,79M", fill="#64748B", font=f_val)
    draw.text((p_gastos[9][0] - 42, p_gastos[9][1] + 10), "Gastos $3,0M/mes", fill="#B84A00", font=f_val)

    legend = [
        ("#135D2B", "Optimista (28 IPS en M12)"),
        ("#0F2C59", "Base (18 IPS en M12)"),
        ("#64748B", "Conservador (10 IPS en M12)"),
        ("#B84A00", "Gastos operativos mensuales"),
    ]
    lx = 105
    for color, text in legend:
        draw.rectangle([lx, 560, lx + 20, 578], fill=color)
        draw.text((lx + 28, 559), text, fill="#1A202C", font=f_axis)
        lx += 265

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


def add_hyperlink(paragraph, text: str, url: str, font_size: float = 9.8, bold: bool = False) -> None:
    """Inserta un hipervínculo OOXML real (clicables tanto en Word como al exportar a PDF)."""
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)

    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")

    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Calibri")
    rFonts.set(qn("w:hAnsi"), "Calibri")
    rPr.append(rFonts)

    color = OxmlElement("w:color")
    color.set(qn("w:val"), "005FCC")
    rPr.append(color)

    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)

    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(font_size * 2)))
    rPr.append(sz)

    if bold:
        rPr.append(OxmlElement("w:b"))

    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_link_bullet(doc: Document, bold_prefix: str, link_text: str, url: str, suffix: str = "") -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3.5)
    p.paragraph_format.line_spacing = 1.12
    rb = p.add_run(bold_prefix)
    rb.bold = True
    rb.font.name = "Calibri"
    rb.font.size = Pt(10.0)
    rb.font.color.rgb = DARK_TEXT
    add_hyperlink(p, link_text, url, font_size=10.0, bold=True)
    if suffix:
        rs = p.add_run(suffix)
        rs.font.name = "Calibri"
        rs.font.size = Pt(9.8)
        rs.font.color.rgb = MUTED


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
        ["Campo de identificación", "Detalle de la entrega"],
        [
            ["Programa académico", "Ingeniería de Software"],
            ["Nivel de formación", "Profesional"],
            ["Modalidad de opción de grado", "Producto Mínimo Viable (PMV) — Sector Salud (Colombia)"],
            ["Autora", "Yury Viviana Ocampo — Código / Carpeta: 19655"],
            ["Institución / Facultad", "[Nombre de la Institución Universitaria — Facultad / Escuela de Ingeniería]"],
            ["Docente / Acompañante", "[Nombre del Docente / Director de Opción de Grado]"],
            ["Fecha de elaboración", "12 de diciembre de 2026 (evidencias técnicas ejecutadas el 2026-12-13 UTC)"],
            ["Demo interactiva en línea", DEMO_URL],
            ["Repositorio oficial GitHub", REPO_URL],
        ],
        col_widths_cm=[5.2, 11.4],
    )

    p_links = doc.add_paragraph()
    p_links.paragraph_format.space_before = Pt(6)
    p_links.paragraph_format.space_after = Pt(8)
    rl1 = p_links.add_run("Acceso directo clicable — Demo en vivo (GitHub Pages): ")
    rl1.bold = True
    rl1.font.name = "Calibri"
    rl1.font.size = Pt(10.2)
    rl1.font.color.rgb = NAVY
    add_hyperlink(p_links, DEMO_URL, DEMO_URL, font_size=10.2, bold=True)
    rl2 = p_links.add_run("\nRepositorio completo y código fuente (GitHub): ")
    rl2.bold = True
    rl2.font.name = "Calibri"
    rl2.font.size = Pt(10.2)
    rl2.font.color.rgb = NAVY
    add_hyperlink(p_links, REPO_URL, REPO_URL, font_size=10.2, bold=True)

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

    add_heading_2(doc, "7.2 Desarrollo de la idea de negocio en Salud (Mercado colombiano — COP)")
    add_body(
        doc,
        "Como proyección de sostenibilidad organizacional del nivel Profesional, TurnoSeguro Salud se plantea como una plataforma por suscripción en pesos colombianos (COP) dirigida 100 % al sector Salud en Colombia: IPS ambulatorias pequeñas y medianas, consultorios médicos/odontológicos y laboratorios clínicos particulares. Su diferenciador central combina control atómico cero colisiones, cumplimiento de la Ley 1581 de 2012 (sin almacenar diagnósticos clínicos en la agenda), accesibilidad WCAG 2.1 AA para adultos mayores y auditoría criptográfica SHA-256 desde el plan base.",
    )
    add_styled_table(
        doc,
        ["Plan en Colombia", "Tarifa mensual (COP)", "Capacidad y alcance", "Segmento objetivo"],
        [
            ["Consultorio Piloto", "$0 COP", "1 consultorio · hasta 150 citas/mes · auditoría 30 días", "Validación inicial y pilotos de 30 días"],
            ["Clínica Esencial", "$199.000 COP", "1 sede · hasta 5 especialidades · 2.500 citas/mes · auditoría 90 d + exportación", "Consultorios médicos/odontológicos y laboratorios"],
            ["IPS Multi-Sede Pro", "$599.000 COP", "Hasta 5 sedes · retención 365 d + respaldo inmutable · PostgreSQL/Redis + SLA (v2.0)", "IPS ambulatorias y centros clínicos multi-sede"],
        ],
        col_widths_cm=[3.2, 3.0, 6.4, 4.0],
    )
    p_img3 = doc.add_paragraph()
    p_img3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img3.add_run().add_picture(str(biz_img), width=Inches(6.2))
    p_cap3 = doc.add_paragraph("Figura 3. Proyección financiera en Colombia a 12 meses (millones de COP/mes, equilibrio operativo en 12 IPS/consultorios en el Mes 9 escenario Base). Nota: estimación proyectada sujeta a validación comercial.")
    p_cap3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap3.runs[0].font.size = Pt(8.8)
    p_cap3.runs[0].italic = True
    p_cap3.runs[0].font.color.rgb = MUTED

    add_bullet(doc, "Avances inmediatos (90 días en Colombia): ", "Mes 1: demo responsive en GitHub Pages + piloto UX Fase B (8–12 pacientes/auxiliares) + 10 entrevistas a directores de IPS + despliegue HTTPS; Mes 2: 2–3 pilotos gratuitos de 30 días (v1.1 con exportación y recordatorios con autorización previa); Mes 3: decisión de paso a v2.0 (PostgreSQL + Redis) condicionada a conversión ≥ 50% en COP (ver Desarrollo_Proyecto_e_Idea_de_Negocio_Salud.docx).")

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

    # --- ÍNDICE DE ANEXOS Y ENLACES CLICABLES DEL PAQUETE ---
    add_heading_1(doc, "10. Enlaces verificables a demostración, anexos y evidencias en línea")
    add_body(
        doc,
        "Todos los artefactos, anexos metodológicos, código fuente y reportes reales de ejecución se encuentran publicados y accesibles mediante los siguientes enlaces directos:",
    )
    add_link_bullet(doc, "Demo Web Interactiva (GitHub Pages — Responsive + COP): ", DEMO_URL, DEMO_URL, " (cuentas demo: paciente.demo / SaludDemo#2026 y admin.ips / AdminSalud#2026)")
    add_link_bullet(doc, "Repositorio Oficial en GitHub: ", REPO_URL, REPO_URL, " (control de versiones completo)")
    add_link_bullet(doc, "Anexo A — Ficha de inicio, hipótesis y matriz de riesgos: ", "docs/Anexo_A_Ficha_Inicio_y_Hipotesis.md", f"{BLOB_BASE}/docs/Anexo_A_Ficha_Inicio_y_Hipotesis.md")
    add_link_bullet(doc, "Anexo B — Arquitectura, contraste de alternativas y manual de uso: ", "docs/Anexo_B_Arquitectura_y_Manual_de_Uso.md", f"{BLOB_BASE}/docs/Anexo_B_Arquitectura_y_Manual_de_Uso.md")
    add_link_bullet(doc, "Anexo C — Protocolo de validación, casos fechados y consentimiento Fase B: ", "docs/Anexo_C_Protocolo_Validacion_y_Casos_Prueba.md", f"{BLOB_BASE}/docs/Anexo_C_Protocolo_Validacion_y_Casos_Prueba.md")
    add_link_bullet(doc, "Anexo D — Bitácora de decisiones (ADRs) y backlog priorizado: ", "docs/Anexo_D_Bitacora_Decisiones_y_Backlog.md", f"{BLOB_BASE}/docs/Anexo_D_Bitacora_Decisiones_y_Backlog.md")
    add_link_bullet(doc, "Proyecto e Idea de Negocio en Salud (Colombia — COP): ", "docs/Desarrollo_Proyecto_e_Idea_de_Negocio_Salud.md", f"{BLOB_BASE}/docs/Desarrollo_Proyecto_e_Idea_de_Negocio_Salud.md")
    add_link_bullet(doc, "Software PMV Backend (FastAPI + SQLite WAL + 22 pruebas): ", "pmv_turnos/", f"{TREE_BASE}/pmv_turnos")
    add_link_bullet(doc, "Reportes reales de pruebas, cobertura (90,25 %), carga L1/L2 e incidencias: ", "evidencias/", f"{TREE_BASE}/evidencias")

    ENTREGA_DIR.mkdir(parents=True, exist_ok=True)
    out_docx = ENTREGA_DIR / "Documento_Final_PMV_TurnoSeguro_Profesional.docx"
    doc.save(str(out_docx))
    return out_docx


def build_salud_business_docx(biz_img: Path) -> Path:
    """Genera el documento Word completo del Proyecto e Idea de Negocio en Sector Salud."""
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(2.1)
        sec.bottom_margin = Cm(2.1)
        sec.left_margin = Cm(2.1)
        sec.right_margin = Cm(2.1)
        sec.different_first_page_header_footer = True

        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rh = hdr.add_run("TURNOSEGURO SALUD · PROYECTO, IDEA DE NEGOCIO SaaS Y DEMO GITHUB PAGES (NIVEL PROFESIONAL)")
        rh.font.name = "Calibri"
        rh.font.size = Pt(8.5)
        rh.font.color.rgb = MUTED

        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rf1 = ftr.add_run("Desarrollo del Proyecto e Idea de Negocio — TurnoSeguro Salud · Página ")
        rf1.font.name = "Calibri"
        rf1.font.size = Pt(8.5)
        rf1.font.color.rgb = MUTED
        rf_pg = ftr.add_run()
        rf_pg.font.name = "Calibri"
        rf_pg.font.size = Pt(8.5)
        rf_pg.font.color.rgb = MUTED
        add_page_number_to_run(rf_pg)

    # Portada
    banner = doc.add_table(rows=1, cols=1)
    banner.alignment = WD_TABLE_ALIGNMENT.CENTER
    bc = banner.cell(0, 0)
    set_cell_shading(bc, HEX_NAVY)
    set_cell_margins(bc, top=200, bottom=200, left=200, right=200)
    bp = bc.paragraphs[0]
    r1 = bp.add_run("INGENIERÍA DE SOFTWARE — NIVEL PROFESIONAL  |  SECTOR SALUD\n")
    r1.bold = True
    r1.font.name = "Calibri"
    r1.font.size = Pt(9.5)
    r1.font.color.rgb = RGBColor(219, 234, 254)
    r2 = bp.add_run("Desarrollo del Proyecto e Idea de Negocio: TurnoSeguro Salud")
    r2.bold = True
    r2.font.name = "Calibri"
    r2.font.size = Pt(19)
    r2.font.color.rgb = RGBColor(255, 255, 255)

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_before = Pt(10)
    p_sub.paragraph_format.space_after = Pt(8)
    rs = p_sub.add_run("Plataforma SaaS en pesos colombianos (COP) de asignación segura de citas médicas para IPS ambulatorias, consultorios y laboratorios clínicos en Colombia: control anti-colisión ACID, privacidad por diseño (Ley 1581), accesibilidad WCAG 2.1 AA y auditoría SHA-256.")
    rs.italic = True
    rs.font.name = "Calibri"
    rs.font.size = Pt(10.6)
    rs.font.color.rgb = ACCENT

    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_after = Pt(10)
    rm1 = p_meta.add_run("Autora: ")
    rm1.bold = True
    rm1.font.name = "Calibri"
    rm1.font.size = Pt(10)
    p_meta.add_run("Yury Viviana Ocampo (19655)  ·  ").font.size = Pt(10)
    rm2 = p_meta.add_run("Demo en vivo: ")
    rm2.bold = True
    rm2.font.name = "Calibri"
    rm2.font.size = Pt(10)
    add_hyperlink(p_meta, DEMO_URL, DEMO_URL, font_size=10.0, bold=True)
    rm3 = p_meta.add_run("\nRepositorio GitHub: ")
    rm3.bold = True
    rm3.font.name = "Calibri"
    rm3.font.size = Pt(10)
    add_hyperlink(p_meta, REPO_URL, REPO_URL, font_size=10.0, bold=True)

    add_callout(
        doc,
        "DISTINCIÓN METODOLÓGICA Y ÉTICA:",
        "Las capacidades técnicas del PMV v1.0 (0 sobreasignaciones en L2, 158,6 req/s, p95 = 264,55 ms, 22/22 pruebas, 90,25% cobertura e integridad SHA-256) están verificadas en ejecución real. Los precios SaaS, la inversión inicial, los escenarios a 12 meses y la economía unitaria son proyecciones sujetas a validación comercial en pilotos reales (v1.1).",
    )

    add_heading_1(doc, "1. ¿Qué es el proyecto TurnoSeguro Salud?")
    add_body(
        doc,
        "TurnoSeguro Salud es una plataforma web diseñada para resolver la asignación, cancelación y trazabilidad segura de citas médicas en IPS ambulatorias pequeñas y medianas, consultorios médicos/odontológicos y laboratorios clínicos. El proyecto se entrega en una arquitectura dual coherente: (1) un Demo Web 100 % interactivo en site/ listo para GitHub Pages (con Web Crypto API SHA-256 real en el navegador, simulador de carrera crítica de 20 pacientes y calculadora SaaS) y (2) el backend profesional completo en pmv_turnos/ (FastAPI + SQLite WAL + 22 pruebas automatizadas).",
    )
    add_bullet(doc, "Problema en Salud: ", "Sobreasignación de consultorios por gestión en WhatsApp/Excel, pérdida de cupos por ausentismo (no-show), exposición legal en el manejo de datos sensibles de salud (Ley 1581 de 2012), carencia de evidencia auditable ante reclamos PQRSD y barreras de accesibilidad para adultos mayores.")
    add_bullet(doc, "Delimitación explícita (Out-of-Scope): ", "TurnoSeguro Salud no sustituye la Historia Clínica Electrónica (HCE), RIPS ni facturación EPS; por privacidad por diseño jamás solicita ni almacena diagnósticos clínicos en la agenda.")

    add_heading_1(doc, "2. Usuarios, propuesta de valor y diferenciación en Salud")
    add_styled_table(
        doc,
        ["Perfil en Salud", "Dolor actual", "Beneficio entregado por TurnoSeguro Salud"],
        [
            ["Paciente / Cuidador", "Llamadas sin respuesta, citas duplicadas, dificultad para cancelar.", "Reserva autónoma en < 2 min, código único TS-SALUD-*, cancelación 1 clic y diseño accesible WCAG 2.1 AA."],
            ["Auxiliar de agenda IPS", "Saturación de WhatsApp, reprogramaciones manuales y quejas sin soporte.", "Bloqueo automático anti-colisión, liberación instantánea de cupos y menor carga telefónica."],
            ["Director Clínico / Calidad", "Riesgo regulatorio Ley 1581, pérdidas por no-show y falta de trazabilidad.", "Minimización de PII (sin diagnósticos), métricas en tiempo real y bitácora criptográfica SHA-256."],
        ],
        col_widths_cm=[3.5, 5.8, 7.5],
    )
    add_styled_table(
        doc,
        ["Criterio competitivo", "WhatsApp / Excel", "Agendas extranjeras", "Directorios médicos", "Software HIS", "TurnoSeguro Salud (CO)"],
        [
            ["Cero colisiones ACID", "Muy bajo", "Medio–Alto", "Alto", "Alto", "Alto (verificado)"],
            ["Auditoría SHA-256 nativa", "No", "No", "No", "Solo corporativo", "Sí, desde plan base"],
            ["Ley 1581 (sin diagnósticos)", "Riesgo alto", "Genérica", "Datos en tercero", "Con consultoría", "Nativa para Colombia"],
            ["Accesibilidad adulto mayor", "Baja", "Media", "Media", "Baja", "WCAG 2.1 AA"],
            ["Tarifa mensual / sede (COP)", "$0 (alto reproceso)", "$50k–$85k/médico", "$250k–$600k+/méd.", "$1,6M–$8M+ COP", "$0 · $199k · $599k COP"],
        ],
        col_widths_cm=[3.3, 2.3, 2.7, 2.7, 2.7, 3.1],
    )

    add_heading_1(doc, "3. Lienzo de Modelo de Negocio (Sector Salud — Colombia)")
    add_styled_table(
        doc,
        ["Bloque del Lienzo", "Definición concreta para TurnoSeguro Salud en Colombia"],
        [
            ["1. Segmentos de clientes", "Etapa 1 (mercado inicial): consultorios médicos/odontológicos, laboratorios clínicos particulares y centros de salud universitarios. Etapa 2: IPS ambulatorias (1–5 sedes) en Colombia."],
            ["2. Propuesta de valor", "Agendamiento médico web sin sobreasignaciones, accesible para adultos mayores, alineado con Ley 1581, auditoría SHA-256 y tarifas claras en pesos colombianos."],
            ["3. Canales", "Demo pública en GitHub Pages, pilotos gratuitos de 30 días, visitas locales a IPS/consultorios, gremios de salud y consultores de habilitación (Resolución 3100 de 2019)."],
            ["4. Relación con clientes", "Puesta en marcha asistida (< 2 horas), manual breve en español colombiano y soporte técnico con acuerdos de respuesta."],
            ["5. Fuentes de ingresos", "Suscripción mensual o anual en COP ($0 Piloto · $199.000 Clínica Esencial · $599.000 IPS Multi-Sede Pro) con recaudo local (PSE/transferencia)."],
            ["6. Recursos clave", "Núcleo PMV FastAPI + motor ACID + auditoría SHA-256 + interfaz WCAG 2.1 AA + demo GitHub Pages + suite de pruebas (90,25% cobertura)."],
            ["7. Actividades clave", "Piloto de usabilidad Fase B, despliegue HTTPS v1.1, recordatorios con autorización previa, migración multi-sede v2.0 y captación comercial."],
            ["8. Socios clave", "Proveedores de nube cifrados, mensajería transaccional oficial, pasarelas de pago colombianas (PSE/Wompi) y consultores de calidad en salud."],
            ["9. Estructura de costos", "Inversión inicial esbelta de $3.000.000 COP; gastos operativos mensuales de $1.400.000 COP (M1–M4) y $3.000.000 COP (M5–M12)."],
        ],
        col_widths_cm=[4.1, 12.7],
    )

    add_heading_1(doc, "4. Tarifas en pesos colombianos (COP), inversión inicial y proyección a 12 meses")
    add_styled_table(
        doc,
        ["Plan para Colombia", "Tarifa mensual (COP)", "Alcance incluido para la IPS o consultorio"],
        [
            ["Consultorio Piloto", "$0 COP", "1 profesional/consultorio · hasta 150 citas/mes · auditoría 30 días · 1 administrador (pilotos 30 días)."],
            ["Clínica Esencial", "$199.000 COP", "1 sede · hasta 5 especialidades · 2.500 citas/mes · 5 auxiliares · auditoría 90 d + exportación CSV/JSON + recordatorios por correo."],
            ["IPS Multi-Sede Pro", "$599.000 COP", "Hasta 5 sedes · citas ilimitadas (uso justo) · retención 365 d + respaldo inmutable · PostgreSQL/Redis dedicados + SLA (v2.0)."],
        ],
        col_widths_cm=[3.4, 3.2, 10.2],
    )
    add_bullet(doc, "Inversión inicial estimada (Arranque en Colombia): ", "$3.000.000 COP: dominio .co y TLS ($250.000), revisión legal Ley 1581 / contrato de datos para IPS ($1.200.000), material comercial y pauta piloto ($950.000) y reserva de nube por 3 meses ($600.000).")
    add_bullet(doc, "Economía unitaria proyectada (Hipótesis en COP): ", "Ingreso promedio ponderado (ARPU) $299.000 COP/mes (75% Esencial / 25% Pro) · Margen bruto ~85% ($254.000 COP/mes) · Punto de equilibrio fase comercial = 12 IPS/consultorios pagos · CAC objetivo ≤ $880.000 COP (recuperación ~3,5 meses) · LTV estimado $6.350.000 COP (LTV/CAC ≈ 7,2x).")

    add_styled_table(
        doc,
        ["Escenario (Año 1)", "IPS/Cons. M12", "Ingreso mensual M12", "Ingresos Año 1", "Gastos Año 1", "Resultado Año 1", "Mes equilibrio"],
        [
            ["Conservador", "10 clientes", "$2.790.000 COP", "$15.532.000", "$29.600.000", "-$14.068.000", "Mes 13–14"],
            ["Base (Objetivo)", "18 clientes", "$5.182.000 COP", "$30.476.000", "$29.600.000", "+$876.000", "Mes 9"],
            ["Optimista", "28 clientes", "$8.772.000 COP", "$51.415.000", "$32.800.000", "+$18.615.000", "Mes 6"],
        ],
        col_widths_cm=[2.5, 2.1, 2.7, 2.5, 2.4, 2.5, 2.1],
    )

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.add_run().add_picture(str(biz_img), width=Inches(6.3))
    p_cap = doc.add_paragraph("Figura 1. Proyección financiera en Colombia a 12 meses (millones de COP/mes): ingreso mensual frente a gastos operativos en tres escenarios (equilibrio en 12 IPS/consultorios en Mes 9). Estimación sujeta a validación comercial.")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.runs[0].font.size = Pt(8.8)
    p_cap.runs[0].italic = True
    p_cap.runs[0].font.color.rgb = MUTED

    add_heading_1(doc, "5. Plan de avances a 90 días y guía de la Demo en GitHub Pages")
    add_styled_table(
        doc,
        ["Horizonte", "Avances técnicos (Producto)", "Avances comerciales (Colombia)", "Criterio de validación"],
        [
            ["Mes 1 (Días 1–30)", "Demo responsive en GitHub Pages + piloto UX Fase B (8–12 pacientes/auxiliares) + Docker/HTTPS (v1.1).", "10 entrevistas a directores de IPS y consultorios en Colombia; vincular 2–3 sedes piloto.", "SUS ≥ 75 + ≥ 2 acuerdos de piloto firmados."],
            ["Mes 2 (Días 31–60)", "Exportación firmada de auditoría + purga 90 d (BL-02) y recordatorios por correo con autorización previa (BL-03).", "Operar 2–3 pilotos gratuitos de 30 días midiendo ahorro operativo, colisiones y recomendación (NPS).", "0 colisiones en campo + NPS operativo ≥ +40."],
            ["Mes 3 (Días 61–90)", "Migración PostgreSQL + Redis multi-sede (v2.0) únicamente si se valida tracción comercial.", "Convertir ≥ 50% de pilotos a plan pago en COP (PSE/transferencia) o carta de intención + contrato Ley 1581.", "Primeros ingresos en COP y decisión formal de paso a v2.0."],
        ],
        col_widths_cm=[2.6, 5.0, 5.0, 4.2],
    )
    add_bullet(doc, "Qué demuestra la Demo pública en GitHub Pages: ", "(1) Portal de citas responsive con acceso rápido Paciente/Admin IPS y 5 especialidades médicas; (2) Simulador interactivo de carrera crítica de 20 pacientes simultáneos sobre 1 franja; (3) Auditoría SHA-256 real (Web Crypto API) con botón de simulación de alteración maliciosa (TS-09); (4) Presentación interactiva de negocio con calculadora en pesos colombianos (COP) y tablero de evidencias del backend.")
    add_link_bullet(doc, "Abrir Demo Interactiva en vivo: ", DEMO_URL, DEMO_URL)
    add_link_bullet(doc, "Consultar repositorio y código fuente completo: ", REPO_URL, REPO_URL)
    add_link_bullet(doc, "Evidencias técnicas reales (pruebas, cobertura y carga): ", f"{TREE_BASE}/evidencias", f"{TREE_BASE}/evidencias")

    ENTREGA_DIR.mkdir(parents=True, exist_ok=True)
    out_biz = ENTREGA_DIR / "Desarrollo_Proyecto_e_Idea_de_Negocio_Salud.docx"
    doc.save(str(out_biz))
    return out_biz


if __name__ == "__main__":
    output = build_docx()
    biz_output = build_salud_business_docx(GRAFICOS_DIR / "grafico_proyeccion_negocio.png")
    print(f"Documento Word principal generado en: {output}")
    print(f"Documento Word de Proyecto e Idea de Negocio Salud generado en: {biz_output}")
