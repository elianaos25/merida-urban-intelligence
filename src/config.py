"""Configuración compartida del proyecto (rutas, CRS, reglas de integración).

Todas las fases importan este módulo para que rutas y supuestos vivan en
un solo lugar: ``config/sources.yaml``.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_FILE = PROJECT_ROOT / "config" / "sources.yaml"

DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
DOCS = PROJECT_ROOT / "docs"
OUT_MAPS = PROJECT_ROOT / "outputs" / "maps"
OUT_FIGURES = PROJECT_ROOT / "outputs" / "figures"


@dataclass(frozen=True)
class Settings:
    raw: dict[str, Any]
    raw_dir: Path

    # --- atajos -----------------------------------------------------------
    @property
    def state(self) -> str:
        return str(self.raw["project"]["state_code"]).zfill(2)

    @property
    def municipality(self) -> str:
        return str(self.raw["project"]["municipality_code"]).zfill(3)

    @property
    def locality(self) -> str | None:
        loc = self.raw["project"].get("locality_code")
        return None if loc in (None, "", "null") else str(loc).zfill(4)

    @property
    def cvegeo_prefix(self) -> str:
        """Prefijo CVEGEO del área de estudio (EE+MMM[+LLLL])."""
        return self.state + self.municipality + (self.locality or "")

    @property
    def crs_wgs84(self) -> str:
        return self.raw["crs"]["source_wgs84"]

    @property
    def crs_working(self) -> str:
        return self.raw["crs"]["working"]

    @property
    def crs_area(self) -> str:
        return self.raw["crs"]["area_metric"]

    @property
    def bbox(self) -> dict[str, float]:
        return self.raw["bbox_wgs84"]

    @property
    def sjoin(self) -> dict[str, Any]:
        return self.raw["spatial_join"]

    def source(self, key: str) -> dict[str, Any]:
        return self.raw["sources"][key]

    def find_file(self, key: str) -> Path | None:
        """Primer archivo que coincide con el glob de la fuente (orden alfabético)."""
        patterns = self.source(key)["glob"]
        for pattern in [patterns] if isinstance(patterns, str) else patterns:
            matches = sorted(self.raw_dir.glob(pattern))
            if matches:
                return matches[0]
        return None


def load_settings(raw_dir: Path | str | None = None) -> Settings:
    with open(CONFIG_FILE, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    return Settings(raw=cfg, raw_dir=Path(raw_dir) if raw_dir else DATA_RAW)
