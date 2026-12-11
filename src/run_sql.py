"""Ejecuta scripts .sql contra la base configurada en .env (sustituye a psql).

Uso (desde la raíz del repo):
    python -m src.run_sql --check                 # prueba la conexión y PostGIS
    python -m src.run_sql sql/01_schema.sql       # crea el esquema dw
    python -m src.run_sql sql/03_views.sql        # crea las vistas de KPIs
Cada archivo se ejecuta en una sola transacción: si algo falla, no queda nada a medias.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.db import check_connection, get_engine, safe_url


def run_file(path: Path) -> None:
    sql = path.read_text(encoding="utf-8")
    engine = get_engine()
    raw = engine.raw_connection()
    try:
        with raw.cursor() as cur:
            cur.execute(sql)            # psycopg2 admite varias sentencias sin parámetros
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--check", action="store_true", help="Probar la conexión y PostGIS")
    a = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        print(f"Conectando a {safe_url()}")
    except ValueError as err:
        print(err)
        return 1
    if a.check or not a.files:
        try:
            info = check_connection()
        except Exception as err:  # noqa: BLE001
            msg = str(getattr(err, "orig", err)).strip().splitlines()[0]
            print(f"  No se pudo conectar: {msg}\n  Revisa DATABASE_URL en .env (usa la cadena 'Session pooler' de Supabase).")
            return 1
        print(f"  {info['servidor']} · base: {info['base']} · PostGIS: {info['postgis'] or 'NO INSTALADO'}")
        if not info["postgis"]:
            print("  Activa PostGIS: Supabase → Database → Extensions → postgis")
    for f in a.files:
        print(f"Ejecutando {f} ...", end=" ", flush=True)
        try:
            run_file(f)
        except Exception as err:  # noqa: BLE001
            print(f"ERROR\n{err}")
            return 1
        print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
