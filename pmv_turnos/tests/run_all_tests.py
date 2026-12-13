"""Ejecutor unificado de pruebas con medición real de cobertura (trace + ast)."""

from __future__ import annotations

import ast
import json
import sys
import threading
import time
import trace
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT_PMV = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = ROOT_PMV.parent
EVIDENCIAS_DIR = WORKSPACE_ROOT / "evidencias"

sys.path.insert(0, str(ROOT_PMV))


def executable_lines_in_file(py_path: Path) -> set[int]:
    """Calcula las líneas ejecutables aproximadas del archivo mediante análisis AST."""
    source = py_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(py_path))
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(
            node,
            (
                ast.Assign,
                ast.AugAssign,
                ast.AnnAssign,
                ast.Return,
                ast.Raise,
                ast.Assert,
                ast.Delete,
                ast.Expr,
                ast.If,
                ast.For,
                ast.AsyncFor,
                ast.While,
                ast.With,
                ast.AsyncWith,
                ast.Try,
                ast.Import,
                ast.ImportFrom,
            ),
        ):
            # Excluir docstrings (ast.Expr con ast.Constant str)
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                continue
            if hasattr(node, "lineno"):
                lines.add(int(node.lineno))
    return lines


class DetailedTestResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records: list[dict[str, object]] = []
        self._start_times: dict[str, float] = {}

    def startTest(self, test) -> None:
        super().startTest(test)
        self._start_times[test.id()] = time.perf_counter()

    def _record(self, test, status: str, detail: str = "") -> None:
        elapsed_ms = (time.perf_counter() - self._start_times.get(test.id(), time.perf_counter())) * 1000.0
        self.records.append(
            {
                "test_id": test.id(),
                "status": status,
                "duration_ms": round(elapsed_ms, 2),
                "detail": detail,
            }
        )

    def addSuccess(self, test) -> None:
        super().addSuccess(test)
        self._record(test, "PASS")

    def addFailure(self, test, err) -> None:
        super().addFailure(test, err)
        self._record(test, "FAIL", self._exc_info_to_string(err, test))

    def addError(self, test, err) -> None:
        super().addError(test, err)
        self._record(test, "ERROR", self._exc_info_to_string(err, test))


def main() -> int:
    EVIDENCIAS_DIR.mkdir(parents=True, exist_ok=True)
    runner = unittest.TextTestRunner(verbosity=2, resultclass=DetailedTestResult)
    tracer = trace.Trace(count=True, trace=False)

    def _discover_and_run() -> DetailedTestResult:
        loader = unittest.TestLoader()
        suite = loader.discover(str(ROOT_PMV / "tests"), pattern="test_*.py")
        return runner.run(suite)

    t0 = time.perf_counter()
    threading.settrace(tracer.globaltrace)
    try:
        result: DetailedTestResult = tracer.runfunc(_discover_and_run)
    finally:
        threading.settrace(None)
    total_sec = round(time.perf_counter() - t0, 3)

    counts = tracer.results().counts
    app_dir = (ROOT_PMV / "app").resolve()
    executed_by_file: dict[Path, set[int]] = {}
    for (filename, lineno), hit_count in counts.items():
        if hit_count <= 0:
            continue
        try:
            p = Path(filename).resolve()
        except Exception:
            continue
        if app_dir in p.parents and p.suffix == ".py":
            executed_by_file.setdefault(p, set()).add(int(lineno))

    coverage_files = []
    total_exec = 0
    total_hit = 0
    for py_file in sorted(app_dir.glob("*.py")):
        exec_lines = executable_lines_in_file(py_file)
        hit_lines = exec_lines.intersection(executed_by_file.get(py_file.resolve(), set()))
        total_exec += len(exec_lines)
        total_hit += len(hit_lines)
        pct = round((len(hit_lines) / len(exec_lines) * 100.0) if exec_lines else 100.0, 2)
        coverage_files.append(
            {
                "file": f"app/{py_file.name}",
                "executable_statements": len(exec_lines),
                "executed_statements": len(hit_lines),
                "coverage_percent": pct,
            }
        )

    overall_cov = round((total_hit / total_exec * 100.0) if total_exec else 0.0, 2)
    executed_at = datetime.now(timezone.utc).isoformat()

    test_report = {
        "executed_at_utc": executed_at,
        "duration_seconds": total_sec,
        "total_tests": result.testsRun,
        "passed": sum(1 for r in result.records if r["status"] == "PASS"),
        "failed": len(result.failures),
        "errors": len(result.errors),
        "success_rate_percent": round(
            (sum(1 for r in result.records if r["status"] == "PASS") / result.testsRun * 100.0)
            if result.testsRun
            else 0.0,
            2,
        ),
        "tests": result.records,
    }

    cov_report = {
        "executed_at_utc": executed_at,
        "method": "Python stdlib trace + AST executable statement mapping",
        "overall_coverage_percent": overall_cov,
        "total_executable_statements": total_exec,
        "total_executed_statements": total_hit,
        "files": coverage_files,
    }

    (EVIDENCIAS_DIR / "reporte_pruebas_funcionales_seguridad.json").write_text(
        json.dumps(test_report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (EVIDENCIAS_DIR / "reporte_cobertura.json").write_text(
        json.dumps(cov_report, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    lines = [
        "=== REPORTE DE PRUEBAS FUNCIONALES, SEGURIDAD Y ACCESIBILIDAD ===",
        f"Fecha ejecución (UTC): {executed_at}",
        f"Duración total: {total_sec} s",
        f"Total pruebas: {test_report['total_tests']} | Exitosas: {test_report['passed']} | Fallidas: {test_report['failed']} | Errores: {test_report['errors']}",
        f"Tasa de éxito: {test_report['success_rate_percent']}%",
        f"Cobertura real estimada (trace+AST sobre app/): {overall_cov}% ({total_hit}/{total_exec} sentencias ejecutables)",
        "",
        "Detalle por caso:",
    ]
    for rec in result.records:
        lines.append(f"  [{rec['status']}] {rec['test_id']} ({rec['duration_ms']} ms)")
    lines.append("")
    lines.append("Detalle de cobertura por módulo:")
    for cf in coverage_files:
        lines.append(
            f"  - {cf['file']}: {cf['coverage_percent']}% ({cf['executed_statements']}/{cf['executable_statements']})"
        )

    (EVIDENCIAS_DIR / "reporte_pruebas_funcionales_seguridad.txt").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    print("\n".join(lines))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
