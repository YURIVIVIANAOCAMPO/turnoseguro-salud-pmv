"""Auditoría automatizada de accesibilidad WCAG 2.1 AA y seguridad frontend (TA-01 a TA-03)."""

from __future__ import annotations

import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

STATIC_DIR = Path(__file__).resolve().parent.parent / "app" / "static"


class AccessibilityHTMLInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.html_lang: str | None = None
        self.tags: set[str] = set()
        self.label_fors: set[str] = set()
        self.form_control_ids: list[str] = []
        self.inline_event_handlers: list[str] = []
        self.inline_styles: int = 0
        self.has_skip_link: bool = False
        self.has_aria_live: bool = False
        self.has_tablist: bool = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        self.tags.add(tag)

        if tag == "html":
            self.html_lang = attr_map.get("lang")
        if tag == "a" and attr_map.get("href") == "#main-content":
            self.has_skip_link = True
        if tag == "label" and attr_map.get("for"):
            self.label_fors.add(str(attr_map["for"]))
        if tag in {"input", "select", "textarea"} and attr_map.get("type") != "hidden":
            ctrl_id = attr_map.get("id")
            self.form_control_ids.append(str(ctrl_id) if ctrl_id else "")
        if "aria-live" in attr_map:
            self.has_aria_live = True
        if attr_map.get("role") == "tablist":
            self.has_tablist = True
        if "style" in attr_map:
            self.inline_styles += 1
        for k in attr_map:
            if k.lower().startswith("on"):
                self.inline_event_handlers.append(f"{tag}.{k}")


class AccessibilityAndFrontendSecurityTests(unittest.TestCase):
    def test_ta01_wcag_semantic_structure_and_labels(self) -> None:
        html_text = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
        inspector = AccessibilityHTMLInspector()
        inspector.feed(html_text)

        self.assertEqual(inspector.html_lang, "es", "El documento HTML debe declarar lang='es'")
        for required_landmark in ("header", "nav", "main", "footer", "title"):
            self.assertIn(required_landmark, inspector.tags, f"Falta landmark semántico <{required_landmark}>")

        self.assertTrue(inspector.has_skip_link, "Debe incluir enlace para saltar al contenido principal")
        self.assertTrue(inspector.has_aria_live, "Debe incluir región aria-live para anuncios dinámicos")
        self.assertTrue(inspector.has_tablist, "Las pestañas deben implementar patrón ARIA tablist")

        # Todos los controles de formulario deben tener id y su <label for> asociado
        for ctrl_id in inspector.form_control_ids:
            self.assertTrue(ctrl_id, "Todo control de formulario debe tener atributo id")
            self.assertIn(ctrl_id, inspector.label_fors, f"Falta <label for='{ctrl_id}'>")

    def test_ta02_csp_clean_no_inline_scripts_or_styles(self) -> None:
        html_text = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
        inspector = AccessibilityHTMLInspector()
        inspector.feed(html_text)
        self.assertEqual(inspector.inline_event_handlers, [], "No se permiten manejadores JS inline (CSP)")
        self.assertEqual(inspector.inline_styles, 0, "No se permiten estilos inline (CSP)")

    def test_ta03_frontend_js_prevents_dom_xss(self) -> None:
        js_text = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("innerHTML", js_text, "Se prohíbe innerHTML para prevenir DOM-XSS")
        self.assertNotIn("outerHTML", js_text)
        self.assertNotIn("eval(", js_text)
        self.assertIn("textContent", js_text)

        css_text = (STATIC_DIR / "styles.css").read_text(encoding="utf-8")
        self.assertRegex(css_text, re.compile(r":focus-visible"), "Debe definir indicador de foco visible")


if __name__ == "__main__":
    unittest.main()
