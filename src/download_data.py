"""Descarga las fuentes oficiales de INEGI a data/raw/ (Censo 2020, Marco Geoestadístico 2020, DENUE).

- Guarda el ZIP original tal cual (trazabilidad) y lo descomprime en la misma carpeta.
- No vuelve a descargar si el ZIP ya existe (usar --force para forzar).
- Registra URL, fecha y SHA-256 en data/raw/download_log.csv.
- El dataset de delitos NO se descarga: es el aprobado por el instructor.

Uso (desde la raíz del repo):
    python -m src.download_data
    python -m src.download_data --only denue
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import sys
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

from src.config import DATA_RAW

SOURCES = {
    "censo": {
        "dest": "inegi_censo2020",
        "file": "ageb_mza_urbana_31_cpv2020_csv.zip",
        "url": "https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/"
               "ageb_manzana/ageb_mza_urbana_31_cpv2020_csv.zip",
        "manual": "inegi.org.mx → Censo 2020 → Datos abiertos → Principales resultados por "
                  "AGEB y manzana urbana → Yucatán (CSV)",
    },
    "marco": {
        "dest": "inegi_marco_geo2020",
        "file": "31_yucatan.zip",
        "url": "https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/"
               "bvinegi/productos/geografia/marcogeo/889463807469/31_yucatan.zip",
        "manual": "inegi.org.mx/temas/mg → Descargas → Marco Geoestadístico, Censo de Población "
                  "y Vivienda 2020 → Yucatán",
    },
    "denue": {
        "dest": "inegi_denue",
        "file": "denue_31_csv.zip",
        "url": "https://www.inegi.org.mx/contenidos/masiva/denue/denue_31_csv.zip",
        "manual": "inegi.org.mx/app/descarga → DENUE → Yucatán → CSV",
    },
}
HEADERS = {"User-Agent": "Mozilla/5.0 (merida-urban-intelligence; academic project)"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def download(url: str, out: Path) -> None:
    req = urllib.request.Request(url, headers=HEADERS)
    tmp = out.with_suffix(out.suffix + ".part")
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as fh:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while chunk := r.read(1 << 20):
            fh.write(chunk)
            done += len(chunk)
            msg = f"{done / 1e6:7.1f} MB" + (f" / {total / 1e6:.1f} MB" if total else "")
            print(f"\r    {msg}", end="", flush=True)
    print()
    tmp.replace(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=list(SOURCES), help="Descargar solo una fuente")
    ap.add_argument("--force", action="store_true", help="Volver a descargar aunque exista")
    a = ap.parse_args()

    log_path = DATA_RAW / "download_log.csv"
    new_log = not log_path.exists()
    failures = []
    with open(log_path, "a", newline="", encoding="utf-8") as lf:
        w = csv.writer(lf)
        if new_log:
            w.writerow(["source", "url", "file", "downloaded_at", "size_mb", "sha256"])
        for key, s in SOURCES.items():
            if a.only and key != a.only:
                continue
            dest = DATA_RAW / s["dest"]
            dest.mkdir(parents=True, exist_ok=True)
            zpath = dest / s["file"]
            print(f"[{key}] {s['url']}")
            try:
                if zpath.exists() and not a.force:
                    print("    ya existe, se omite la descarga")
                else:
                    download(s["url"], zpath)
                    w.writerow([key, s["url"], zpath.name, datetime.now().isoformat(timespec="seconds"),
                                round(zpath.stat().st_size / 1e6, 2), sha256(zpath)])
                with zipfile.ZipFile(zpath) as z:
                    z.extractall(dest)
                    print(f"    descomprimido: {len(z.namelist())} archivos en {dest}")
            except Exception as err:  # noqa: BLE001
                failures.append(key)
                zpath.with_suffix(zpath.suffix + ".part").unlink(missing_ok=True)
                if zpath.exists() and not zipfile.is_zipfile(zpath):
                    zpath.unlink()  # INEGI a veces responde HTML en vez del ZIP
                print(f"    ERROR: {err}\n    Descárgalo a mano: {s['manual']}\n"
                      f"    y descomprímelo en {dest}")

    print("\nRecuerda: el CSV de delitos va en data/raw/seguridad/ (no se descarga automáticamente).")
    if failures:
        print(f"Fuentes con error: {', '.join(failures)}")
        return 1
    print("Listo. Ahora ejecuta:  python -m src.phase1_assessment")
    return 0


if __name__ == "__main__":
    sys.exit(main())
