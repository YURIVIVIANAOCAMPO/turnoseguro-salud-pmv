"""Punto de entrada ejecutable para iniciar el servidor web TurnoSeguro PMV."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(description="Ejecutar servidor TurnoSeguro PMV")
    parser.add_argument("--host", default="127.0.0.1", help="Interfaz de escucha (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Puerto HTTP (default: 8000)")
    parser.add_argument("--db", default=None, help="Ruta opcional a base de datos SQLite")
    args = parser.parse_args()

    if args.db:
        os.environ["TURNOSEGURO_DB_PATH"] = args.db

    print(f"Iniciando TurnoSeguro PMV en http://{args.host}:{args.port}")
    uvicorn.run("app.main:app", host=args.host, port=args.port, reload=False, log_level="info")


if __name__ == "__main__":
    main()
