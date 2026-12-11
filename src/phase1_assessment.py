"""Fase 1 — Evaluación de datos y geografía (Mérida Urban Intelligence).

Qué hace (sin modificar nada en ``data/raw/``):
  1. Inventario de archivos crudos con hash SHA-256 (trazabilidad).
  2. Perfilado del Censo 2020 por AGEB/manzana: niveles de agregación,
     valores suprimidos por confidencialidad, consistencia AGEB vs manzanas.
  3. Inspección de polígonos AGEB (Marco Geoestadístico 2020): CRS, validez,
     tipos de geometría, unicidad/formato de CVEGEO, áreas, traslapes, islas.
  4. Cobertura de llaves Censo ↔ polígonos (CVEGEO).
  5. Perfilado de DENUE y delitos; conversión lat/lon → puntos; prueba de
     integración punto-en-polígono y comparación con la AGEB declarada por DENUE.
  6. Mapa de variables fuente → KPI (disponibles / faltantes).
  7. Evidencia: reporte Markdown, resumen JSON, tablas CSV y mapas PNG.

Uso:
    python -m src.phase1_assessment                  # usa data/raw/
    python -m src.phase1_assessment --raw-dir ruta/  # otra carpeta de crudos
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import warnings
from datetime import datetime
from pathlib import Path
from typing import Any

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from pyproj import CRS  # noqa: E402
from shapely.validation import explain_validity  # noqa: E402

from src.config import (  # noqa: E402
    DATA_PROCESSED, DOCS, OUT_FIGURES, OUT_MAPS, PROJECT_ROOT, Settings, load_settings,
)

log = logging.getLogger("phase1")
OUT_DIR = DATA_PROCESSED / "phase1"

# Variables fuente requeridas por cada KPI obligatorio (lista preliminar).
KPI_SOURCE_MAP: list[dict[str, Any]] = [
    {"kpi": "Total Population", "source": "census", "vars": ["POBTOT"]},
    {"kpi": "Population Density", "source": "census+ageb_polygons", "vars": ["POBTOT", "geometry (área km²)"]},
    {"kpi": "Economically Active Population Rate", "source": "census", "vars": ["PEA", "P_12YMAS"]},
    {"kpi": "Population by Age Group", "source": "census", "vars": ["POB0_14", "POB15_64", "POB65_MAS", "P_18A24", "P_60YMAS"]},
    {"kpi": "Total Businesses", "source": "denue", "vars": ["id", "latitud", "longitud"]},
    {"kpi": "Business Density", "source": "denue+ageb_polygons", "vars": ["id", "geometry (área km²)"]},
    {"kpi": "Businesses per 1,000 Residents", "source": "denue+census", "vars": ["id", "POBTOT"]},
    {"kpi": "Retail Density", "source": "denue", "vars": ["codigo_act (sector 46)"]},
    {"kpi": "Service Density", "source": "denue", "vars": ["codigo_act (sectores 51–81)"]},
    {"kpi": "Dominant Economic Activity", "source": "denue", "vars": ["codigo_act", "nombre_act"]},
    {"kpi": "Total Crime Incidents", "source": "crime", "vars": ["lat", "lon"]},
    {"kpi": "Crime Rate", "source": "crime+census", "vars": ["lat", "lon", "POBTOT"]},
    {"kpi": "Incidents by Type and Time", "source": "crime", "vars": ["crime_type", "date", "time (opcional)"]},
    {"kpi": "Crime relative to Business Activity", "source": "crime+denue", "vars": ["lat", "lon", "id (DENUE)"]},
]


# =============================================================================
# Utilidades
# =============================================================================
def sha256(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def read_csv_robust(path: Path, encodings: list[str], **kw) -> tuple[pd.DataFrame, str]:
    """Lee un CSV probando codificaciones; todo como texto para no perder ceros a la izquierda."""
    last_err: Exception | None = None
    for enc in encodings:
        try:
            df = pd.read_csv(path, encoding=enc, dtype=str, keep_default_na=False,
                             low_memory=False, **kw)
            df.columns = [c.strip().replace("﻿", "") for c in df.columns]
            return df, enc
        except UnicodeDecodeError as err:
            last_err = err
    raise RuntimeError(f"No se pudo leer {path} con {encodings}: {last_err}")


def to_num(s: pd.Series) -> pd.Series:
    """Texto → número; acepta coma decimal y deja NaN lo no numérico."""
    return pd.to_numeric(s.astype(str).str.strip().str.replace(",", ".", regex=False),
                         errors="coerce")


def basic_profile(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """Perfil por columna: nulos/vacíos, cardinalidad y ejemplos."""
    rows = []
    for c in df.columns:
        s = df[c]
        blank = s.isna() | (s.astype(str).str.strip() == "")
        rows.append({
            "source": name, "column": c,
            "n_blank": int(blank.sum()),
            "pct_blank": round(100 * blank.mean(), 2),
            "n_unique": int(s.nunique(dropna=True)),
            "numeric_share_pct": round(100 * to_num(s[~blank]).notna().mean(), 1) if (~blank).any() else 0.0,
            "examples": " | ".join(map(str, s[~blank].drop_duplicates().head(3).tolist())),
        })
    return pd.DataFrame(rows)


def in_bbox(lat: pd.Series, lon: pd.Series, bb: dict[str, float]) -> pd.Series:
    return lat.between(bb["lat_min"], bb["lat_max"]) & lon.between(bb["lon_min"], bb["lon_max"])


def diagnose_coordinates(lat: pd.Series, lon: pd.Series, bb: dict[str, float]) -> dict[str, int]:
    """Cuenta problemas típicos de coordenadas antes de crear geometrías."""
    both = lat.notna() & lon.notna()
    ok = both & in_bbox(lat, lon, bb)
    swapped = both & ~ok & in_bbox(lon, lat, bb)                       # lat/lon invertidos
    sign = both & ~ok & ~swapped & in_bbox(lat, -lon, bb)              # longitud sin signo
    zero = both & ((lat == 0) | (lon == 0))
    return {
        "n_records": int(len(lat)),
        "n_missing_coord": int((~both).sum()),
        "n_zero_coord": int(zero.sum()),
        "n_inside_bbox": int(ok.sum()),
        "n_swapped_latlon": int(swapped.sum()),
        "n_lon_missing_sign": int(sign.sum()),
        "n_outside_bbox_other": int((both & ~ok & ~swapped & ~sign & ~zero).sum()),
    }


def make_points(df: pd.DataFrame, lat_col: str, lon_col: str, s: Settings) -> gpd.GeoDataFrame:
    """lat/lon WGS84 → puntos en el CRS de trabajo. Solo filas dentro de la caja de Mérida.

    En Fase 1 NO se corrigen coordenadas invertidas o sin signo: solo se cuantifican.
    La regla de corrección se decidirá y documentará en el ETL (Paso 3).
    """
    lat, lon = to_num(df[lat_col]), to_num(df[lon_col])
    keep = lat.notna() & lon.notna() & in_bbox(lat, lon, s.bbox)
    sub = df.loc[keep].copy()
    return gpd.GeoDataFrame(
        sub, geometry=gpd.points_from_xy(lon[keep], lat[keep]), crs=s.crs_wgs84
    ).to_crs(s.crs_working)


def assign_points_to_polygons(points: gpd.GeoDataFrame, polys: gpd.GeoDataFrame,
                              s: Settings, label: str) -> tuple[gpd.GeoDataFrame, dict[str, Any]]:
    """Integración punto-en-polígono con regla determinista para empates en frontera.

    - predicate=intersects: un punto exactamente sobre un límite compartido toca 2+ AGEB.
    - desempate: se conserva el CVEGEO menor (reproducible, sin aleatoriedad).
    - puntos sin AGEB: se diagnostica si caen a <= tolerancia de alguna AGEB.
    """
    pts = points[["geometry"]].copy()
    pts["_pid"] = np.arange(len(pts))
    joined = gpd.sjoin(pts, polys[["CVEGEO", "geometry"]], how="left",
                       predicate=s.sjoin["predicate"])
    hits = joined.groupby("_pid")["CVEGEO"].nunique()
    ties = int((hits > 1).sum())
    joined = joined.sort_values(["_pid", "CVEGEO"]).drop_duplicates("_pid", keep="first")

    out = points.copy()
    out["CVEGEO"] = joined.set_index("_pid").loc[np.arange(len(pts)), "CVEGEO"].to_numpy()

    unmatched = out[out["CVEGEO"].isna()]
    near = 0
    tol = float(s.sjoin["nearest_tolerance_m"])
    if len(unmatched):
        nn = gpd.sjoin_nearest(unmatched[["geometry"]], polys[["CVEGEO", "geometry"]],
                               how="left", max_distance=tol, distance_col="dist_m")
        near = int(nn.loc[~nn.index.duplicated(), "CVEGEO"].notna().sum())

    n = len(out)
    stats = {
        "dataset": label,
        "n_points_in_bbox": n,
        "n_assigned": int(out["CVEGEO"].notna().sum()),
        "pct_assigned": round(100 * out["CVEGEO"].notna().mean(), 2) if n else 0.0,
        "n_boundary_ties": ties,
        "n_unassigned": int(out["CVEGEO"].isna().sum()),
        f"n_unassigned_within_{int(tol)}m": near,
        "n_polygons_with_points": int(out["CVEGEO"].nunique()),
        "n_polygons_total": int(len(polys)),
    }
    return out, stats


def pick_column(df: pd.DataFrame, configured: str | None, candidates: list[str]) -> str | None:
    if configured and configured in df.columns:
        return configured
    norm = {re.sub(r"[^a-z0-9]", "", c.lower()): c for c in df.columns}
    for cand in candidates:
        key = re.sub(r"[^a-z0-9]", "", cand.lower())
        if key in norm:
            return norm[key]
    return None


# =============================================================================
# 1. Inventario de crudos
# =============================================================================
def raw_manifest(s: Settings) -> pd.DataFrame:
    rows = []
    for p in sorted(s.raw_dir.rglob("*")):
        if p.is_file() and p.name not in {".gitkeep", "README.md", "download_log.csv"}:
            rows.append({
                "path": str(p.relative_to(s.raw_dir)),
                "size_mb": round(p.stat().st_size / 1e6, 3),
                "modified": datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"),
                "sha256": sha256(p),
            })
    return pd.DataFrame(rows, columns=["path", "size_mb", "modified", "sha256"])


# =============================================================================
# 2. Censo 2020 por AGEB y manzana
# =============================================================================
def assess_census(s: Settings) -> dict[str, Any]:
    src = s.source("census")
    path = s.find_file("census")
    if path is None:
        log.warning("Censo: archivo no encontrado (%s)", src["glob"])
        return {"found": False, "glob": src["glob"]}

    df, enc = read_csv_robust(path, src["encoding_candidates"])
    for c, w in (("ENTIDAD", 2), ("MUN", 3), ("LOC", 4), ("AGEB", 4), ("MZA", 3)):
        if c in df.columns:
            df[c] = df[c].str.strip().str.zfill(w)

    req = src["required_columns"]["keys"] + src["required_columns"]["kpi"]
    missing = [c for c in req if c not in df.columns]

    # Niveles de agregación del archivo (ver descriptor de archivo INEGI)
    is_mun = (df["MUN"] == s.municipality)
    level = np.select(
        [df["MUN"] == "000", df["LOC"] == "0000", df["AGEB"] == "0000", df["MZA"] == "000"],
        ["entidad", "municipio", "localidad", "ageb"], default="manzana")
    df["_level"] = level
    df["CVEGEO"] = df["ENTIDAD"] + df["MUN"] + df["LOC"] + df["AGEB"]

    scope = is_mun & (df["LOC"] == s.locality if s.locality else True)
    ageb = df[scope & (df["_level"] == "ageb")].copy()
    mza = df[scope & (df["_level"] == "manzana")].copy()

    # Supresión por confidencialidad ("*") y no disponibles ("N/D") en variables KPI
    kpi_cols = [c for c in src["required_columns"]["kpi"] if c in ageb.columns]
    supp = []
    for c in kpi_cols:
        v = ageb[c].astype(str).str.strip()
        supp.append({"column": c,
                     "n_asterisk": int((v == "*").sum()),
                     "n_ND": int(v.isin(["N/D", "N/A"]).sum()),
                     "n_blank": int((v == "").sum()),
                     "pct_suppressed": round(100 * v.isin(src["suppressed_tokens"]).mean(), 2)})
    supp_df = pd.DataFrame(supp)

    # Consistencia: POBTOT de la fila AGEB vs suma de sus manzanas
    ageb["POBTOT_n"] = to_num(ageb["POBTOT"])
    mza["POBTOT_n"] = to_num(mza["POBTOT"])
    sum_mza = mza.groupby("CVEGEO")["POBTOT_n"].sum(min_count=1)
    chk = ageb.set_index("CVEGEO")["POBTOT_n"].to_frame("ageb_total").join(sum_mza.rename("sum_manzanas"))
    chk["diff"] = chk["ageb_total"] - chk["sum_manzanas"]

    prof = basic_profile(ageb[[c for c in req if c in ageb.columns]], "census_ageb")
    prof.to_csv(OUT_DIR / "profile_census_ageb.csv", index=False)
    supp_df.to_csv(OUT_DIR / "census_suppression.csv", index=False)
    ageb[["CVEGEO"] + kpi_cols].to_csv(OUT_DIR / "census_ageb_scope_preview.csv", index=False)

    return {
        "found": True, "file": str(path.relative_to(s.raw_dir)), "encoding": enc,
        "n_rows_file": int(len(df)), "n_columns": int(df.shape[1]),
        "rows_by_level_municipality": df.loc[is_mun, "_level"].value_counts().to_dict(),
        "n_ageb_rows_scope": int(len(ageb)), "n_manzana_rows_scope": int(len(mza)),
        "missing_required_columns": missing,
        "duplicated_cvegeo_ageb": int(ageb["CVEGEO"].duplicated().sum()),
        "pop_scope_total": float(ageb["POBTOT_n"].sum()),
        "n_ageb_pop_zero": int((ageb["POBTOT_n"] == 0).sum()),
        "n_ageb_total_neq_sum_manzanas": int((chk["diff"].abs() > 0).sum()),
        "suppression_table": supp_df,
        "ageb_keys": set(ageb["CVEGEO"]),
        "ageb_pop": ageb.set_index("CVEGEO")["POBTOT_n"],
    }


# =============================================================================
# 3. Polígonos AGEB (Marco Geoestadístico 2020)
# =============================================================================
def assess_polygons(s: Settings) -> dict[str, Any]:
    src = s.source("ageb_polygons")
    path = s.find_file("ageb_polygons")
    if path is None:
        log.warning("Polígonos AGEB: archivo no encontrado (%s)", src["glob"])
        return {"found": False, "glob": src["glob"]}

    gdf = gpd.read_file(path)
    crs_info: dict[str, Any] = {"crs_present": gdf.crs is not None}
    if gdf.crs is None:
        raise ValueError("El shapefile no trae .prj: no se asume CRS. Revisar la descarga.")
    crs_info["crs_name"] = gdf.crs.name
    crs_info["crs_epsg_detected"] = gdf.crs.to_epsg(min_confidence=20)
    crs_info["is_projected"] = gdf.crs.is_projected
    crs_info["equals_working_crs"] = gdf.crs.equals(CRS.from_user_input(s.crs_working))
    crs_info["prj_wkt_head"] = gdf.crs.to_wkt()[:160]
    if not crs_info["equals_working_crs"]:
        # Los .prj de INEGI (p. ej. "MEXICO_ITRF_2008_LCC") no siempre traen código EPSG.
        # Si la transformación al CRS de trabajo desplaza < 1 cm, son la misma proyección:
        # se etiqueta como EPSG:6372 sin reproyectar (no se alteran coordenadas).
        probe = gdf.geometry.iloc[[0]].representative_point()
        shift = float(probe.distance(probe.to_crs(s.crs_working).set_crs(gdf.crs, allow_override=True)).iloc[0])
        crs_info["shift_to_working_crs_m"] = round(shift, 6)
        if shift < 0.01:
            crs_info["crs_equivalent_to_working"] = True
            log.info("CRS %s equivalente a %s (desplazamiento %.6f m): se etiqueta sin reproyectar",
                     gdf.crs.name, s.crs_working, shift)
            gdf = gdf.set_crs(s.crs_working, allow_override=True)
        else:
            crs_info["crs_equivalent_to_working"] = False
            log.info("Reproyectando AGEB %s → %s", gdf.crs.name, s.crs_working)
            gdf = gdf.to_crs(s.crs_working)

    missing = [c for c in src["required_columns"] if c not in gdf.columns]
    gdf["CVEGEO"] = gdf["CVEGEO"].astype(str).str.strip()
    n_state = len(gdf)
    bad_len = int((gdf["CVEGEO"].str.len() != 13).sum())

    gdf = gdf[gdf["CVEGEO"].str.startswith(s.cvegeo_prefix)].copy()

    # Validez geométrica
    valid = gdf.geometry.is_valid
    invalid_geoms = gdf.loc[~valid].geometry
    reasons = (invalid_geoms.apply(lambda g: explain_validity(g).split("[")[0]).value_counts()
               if len(invalid_geoms) else pd.Series(dtype=int))
    geom_types = gdf.geom_type.value_counts().to_dict()
    empty = int(gdf.geometry.is_empty.sum())
    gdf_fixed = gdf.copy()
    if (~valid).any():
        gdf_fixed["geometry"] = gdf_fixed.geometry.make_valid()

    # Áreas: comparación CRS de trabajo (LCC) vs UTM 16N
    a_lcc = gdf_fixed.geometry.area / 1e6
    a_utm = gdf_fixed.to_crs(s.crs_area).geometry.area / 1e6
    gdf_fixed["area_km2"] = a_utm
    rel_diff = ((a_lcc - a_utm) / a_utm * 100)

    # Traslapes entre AGEB (deberían ser ~0 en una partición oficial)
    left = gdf_fixed[["CVEGEO", "geometry"]]
    pairs = gpd.sjoin(left, left, predicate="intersects")
    pairs = pairs[pairs["CVEGEO_left"] < pairs["CVEGEO_right"]]
    overlap_area_m2 = 0.0
    n_overlap_pairs = 0
    if len(pairs):
        g = left.set_index("CVEGEO").geometry
        inter = [g[a].intersection(g[b]).area for a, b in
                 zip(pairs["CVEGEO_left"], pairs["CVEGEO_right"])]
        inter = np.array(inter)
        n_overlap_pairs = int((inter > 1.0).sum())          # > 1 m² = traslape real
        overlap_area_m2 = float(inter[inter > 1.0].sum())

    # Islas (polígonos sin vecino que comparta frontera) → relevante para pesos Queen en Paso 4
    neigh = pairs.groupby("CVEGEO_left").size().add(pairs.groupby("CVEGEO_right").size(), fill_value=0)
    islands = sorted(set(gdf_fixed["CVEGEO"]) - set(neigh.index))

    gdf_fixed.to_file(OUT_DIR / "ageb_scope_inspected.gpkg", driver="GPKG")
    return {
        "found": True, "file": str(path.relative_to(s.raw_dir)), **crs_info,
        "missing_required_columns": missing,
        "n_polygons_state": int(n_state), "n_cvegeo_bad_length_state": bad_len,
        "n_polygons_scope": int(len(gdf_fixed)),
        "duplicated_cvegeo": int(gdf_fixed["CVEGEO"].duplicated().sum()),
        "geom_types": geom_types, "n_empty": empty,
        "n_invalid": int((~valid).sum()), "invalid_reasons": reasons.to_dict(),
        "area_km2_total": round(float(a_utm.sum()), 3),
        "area_km2_min": round(float(a_utm.min()), 5) if len(a_utm) else None,
        "area_km2_median": round(float(a_utm.median()), 4) if len(a_utm) else None,
        "area_km2_max": round(float(a_utm.max()), 3) if len(a_utm) else None,
        "area_diff_lcc_vs_utm_pct_mean": round(float(rel_diff.mean()), 3) if len(a_utm) else None,
        "n_overlap_pairs_gt_1m2": n_overlap_pairs, "overlap_area_m2": round(overlap_area_m2, 1),
        "n_islands": len(islands), "islands": islands[:20],
        "gdf": gdf_fixed,
    }


# =============================================================================
# 4. DENUE
# =============================================================================
def assess_denue(s: Settings, polys: gpd.GeoDataFrame | None) -> dict[str, Any]:
    src = s.source("denue")
    path = s.find_file("denue")
    if path is None:
        log.warning("DENUE: archivo no encontrado (%s)", src["glob"])
        return {"found": False, "glob": src["glob"]}
    df, enc = read_csv_robust(path, src["encoding_candidates"])
    df.columns = [col.lower() for col in df.columns]
    c, missing = {}, []
    for key, names in src["columns"].items():
        names = [names] if isinstance(names, str) else names
        found = next((n for n in names if n in df.columns), None)
        c[key] = found or names[0]
        if found is None:
            missing.append("/".join(names))

    for col, w in ((c["ent"], 2), (c["mun"], 3), (c["loc"], 4), (c["ageb"], 4)):
        if col in df.columns:
            df[col] = df[col].str.strip().str.upper().str.zfill(w)
    n_file = len(df)
    df = df[df[c["mun"]] == s.municipality].copy()
    n_mun = len(df)

    dup_id = int(df[c["id"]].duplicated().sum())
    dup_full = int(df.duplicated().sum())
    df["sector2"] = df[c["scian_code"]].str.strip().str[:2]
    df["is_retail"] = df["sector2"].isin(src["retail_sectors"])
    df["is_service"] = df["sector2"].isin(src["service_sectors"])
    df["cvegeo_declared"] = df[c["ent"]] + df[c["mun"]] + df[c["loc"]] + df[c["ageb"]]

    coord = diagnose_coordinates(to_num(df[c["lat"]]), to_num(df[c["lon"]]), s.bbox)
    basic_profile(df, "denue").to_csv(OUT_DIR / "profile_denue.csv", index=False)
    sectors = df["sector2"].value_counts().rename_axis("sector_scian").reset_index(name="n")
    sectors.to_csv(OUT_DIR / "denue_sectors.csv", index=False)

    res: dict[str, Any] = {
        "found": True, "file": str(path.relative_to(s.raw_dir)), "encoding": enc,
        "n_rows_file": int(n_file), "n_rows_municipality": int(n_mun),
        "missing_expected_columns": missing, "duplicated_id": dup_id, "duplicated_full_row": dup_full,
        "n_retail": int(df["is_retail"].sum()), "n_service": int(df["is_service"].sum()),
        "size_categories": df[c["size"]].value_counts().to_dict(),
        "top_sectors": sectors.head(10).to_dict("records"),
        "coordinates": coord,
    }
    if polys is not None:
        pts = make_points(df, c["lat"], c["lon"], s)
        pts, stats = assign_points_to_polygons(pts, polys, s, "denue")
        # Concordancia: AGEB asignada espacialmente vs AGEB declarada por INEGI en DENUE
        both = pts["CVEGEO"].notna()
        agree = (pts.loc[both, "CVEGEO"] == pts.loc[both, "cvegeo_declared"]).mean()
        stats["pct_agree_with_declared_ageb"] = round(100 * float(agree), 2) if both.any() else None
        res["spatial_join"] = stats
        res["points"] = pts
    return res


# =============================================================================
# 5. Delitos georreferenciados
# =============================================================================
def assess_crime(s: Settings, polys: gpd.GeoDataFrame | None) -> dict[str, Any]:
    src = s.source("crime")
    path = s.find_file("crime")
    if path is None:
        log.warning("Delitos: archivo no encontrado (%s)", src["glob"])
        return {"found": False, "glob": src["glob"]}
    df, enc = read_csv_robust(path, src["encoding_candidates"])
    cols = {k: pick_column(df, src["columns"].get(k), src["candidates"][k]) for k in src["candidates"]}
    if not cols["lat"] or not cols["lon"]:
        return {"found": True, "file": str(path.relative_to(s.raw_dir)), "detected_columns": cols,
                "error": "No se detectaron columnas lat/lon: fijarlas en config/sources.yaml → crime.columns"}

    lat, lon = to_num(df[cols["lat"]]), to_num(df[cols["lon"]])
    coord = diagnose_coordinates(lat, lon, s.bbox)

    date_stats: dict[str, Any] = {}
    if cols["date"]:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            d = pd.to_datetime(df[cols["date"]], errors="coerce", dayfirst=True)
        date_stats = {"pct_parseable": round(100 * d.notna().mean(), 2),
                      "min": str(d.min().date()) if d.notna().any() else None,
                      "max": str(d.max().date()) if d.notna().any() else None,
                      "by_year": d.dt.year.value_counts().sort_index().to_dict()}
    types = (df[cols["crime_type"]].str.strip().str.upper().value_counts()
             if cols["crime_type"] else pd.Series(dtype=int))
    types.rename_axis("crime_type").reset_index(name="n").to_csv(OUT_DIR / "crime_types.csv", index=False)

    dup_keys = [k for k in (cols["lat"], cols["lon"], cols["date"], cols["time"], cols["crime_type"]) if k]
    basic_profile(df, "crime").to_csv(OUT_DIR / "profile_crime.csv", index=False)
    res: dict[str, Any] = {
        "found": True, "file": str(path.relative_to(s.raw_dir)), "encoding": enc,
        "n_rows_file": int(len(df)), "columns": list(df.columns), "detected_columns": cols,
        "duplicated_full_row": int(df.duplicated().sum()),
        "duplicated_same_place_time_type": int(df.duplicated(subset=dup_keys).sum()),
        "duplicated_id": int(df[cols["id"]].duplicated().sum()) if cols["id"] else None,
        "n_crime_types": int(types.size), "top_crime_types": types.head(10).to_dict(),
        "dates": date_stats, "coordinates": coord,
    }
    if polys is not None:
        pts = make_points(df, cols["lat"], cols["lon"], s)
        pts, stats = assign_points_to_polygons(pts, polys, s, "crime")
        res["spatial_join"] = stats
        res["points"] = pts
    return res


# =============================================================================
# 6. Figuras de evidencia
# =============================================================================
def plot_integration(polys: gpd.GeoDataFrame, crime: dict, denue: dict) -> list[Path]:
    out = []
    fig, axes = plt.subplots(1, 2, figsize=(14, 7))
    for ax, res, title in ((axes[0], crime, "Delitos"), (axes[1], denue, "DENUE")):
        polys.boundary.plot(ax=ax, linewidth=0.3, color="#555555")
        pts = res.get("points")
        if pts is not None and len(pts):
            sample = pts.sample(min(len(pts), 20000), random_state=42)
            sample[sample["CVEGEO"].notna()].plot(ax=ax, markersize=1, color="#1f77b4",
                                                  label="asignado a AGEB")
            sample[sample["CVEGEO"].isna()].plot(ax=ax, markersize=4, color="#d62728",
                                                 label="sin AGEB")
            ax.legend(loc="lower left", fontsize=8, markerscale=4)
        ax.set_title(f"Prueba punto-en-polígono — {title}")
        ax.set_axis_off()
    fig.tight_layout()
    p = OUT_MAPS / "phase1_point_in_polygon_test.png"
    fig.savefig(p, dpi=150, bbox_inches="tight")
    plt.close(fig)
    out.append(p)

    if crime.get("points") is not None:
        counts = crime["points"].groupby("CVEGEO").size().rename("n_crime")
        g = polys.merge(counts, left_on="CVEGEO", right_index=True, how="left").fillna({"n_crime": 0})
        fig, ax = plt.subplots(figsize=(8, 8))
        g.plot(column="n_crime", ax=ax, cmap="OrRd", legend=True, linewidth=0.1, edgecolor="#999999",
               legend_kwds={"label": "Incidentes asignados (conteo bruto)", "shrink": 0.6})
        ax.set_title("Fase 1 — Incidentes por AGEB urbana (prueba de integración)")
        ax.set_axis_off()
        p = OUT_MAPS / "phase1_crime_count_by_ageb.png"
        fig.savefig(p, dpi=150, bbox_inches="tight")
        plt.close(fig)
        out.append(p)
    return out


# =============================================================================
# 7. Reporte
# =============================================================================
def _clean(d: dict) -> dict:
    """Quita objetos no serializables para JSON."""
    skip = {"gdf", "points", "ageb_keys", "ageb_pop", "suppression_table"}
    return {k: v for k, v in d.items() if k not in skip}


def kpi_availability(census: dict, polys: dict, denue: dict, crime: dict) -> pd.DataFrame:
    found = {"census": census.get("found"), "ageb_polygons": polys.get("found"),
             "denue": denue.get("found"), "crime": crime.get("found") and "error" not in crime}
    miss_c = set(census.get("missing_required_columns", []))
    rows = []
    for k in KPI_SOURCE_MAP:
        srcs = k["source"].split("+")
        ok = all(found.get(x) for x in srcs)
        lacking = [v for v in k["vars"] if v in miss_c]
        rows.append({"KPI": k["kpi"], "Fuentes": k["source"], "Variables fuente": ", ".join(k["vars"]),
                     "Estado": "OK" if ok and not lacking else
                               ("Faltan columnas: " + ", ".join(lacking) if lacking else
                                "Fuera de alcance (sin datos de delitos)" if "crime" in srcs else "Fuente pendiente")})
    return pd.DataFrame(rows)


def write_report(s: Settings, manifest: pd.DataFrame, census: dict, polys: dict,
                 denue: dict, crime: dict, kpis: pd.DataFrame, figs: list[Path]) -> Path:
    def block(d: dict) -> str:
        return "```json\n" + json.dumps(_clean(d), indent=2, ensure_ascii=False, default=str) + "\n```"

    key_cov = ""
    if census.get("found") and polys.get("found"):
        ck, pk = census["ageb_keys"], set(polys["gdf"]["CVEGEO"])
        key_cov = (f"| AGEB en censo (alcance) | {len(ck)} |\n| AGEB en polígonos (alcance) | {len(pk)} |\n"
                   f"| En ambos | {len(ck & pk)} |\n| Solo censo | {len(ck - pk)} |\n"
                   f"| Solo polígonos | {len(pk - ck)} |\n")
        only_poly = sorted(pk - ck)
        if only_poly:
            key_cov += f"\nPolígonos sin fila censal (primeros 15): `{', '.join(only_poly[:15])}`\n"

    sj = [x["spatial_join"] for x in (denue, crime) if x.get("spatial_join")]
    lines = [
        "# Reporte de Fase 1 — Evaluación de datos y geografía",
        f"_Generado automáticamente por `src/phase1_assessment.py` el {datetime.now():%Y-%m-%d %H:%M}._",
        "",
        f"**Área de estudio:** prefijo CVEGEO `{s.cvegeo_prefix}` "
        f"(entidad {s.state}, municipio {s.municipality}, localidad {s.locality or 'todas'}). "
        f"**CRS de trabajo:** {s.crs_working}; **áreas:** {s.crs_area}.",
        "",
        "## 1. Inventario de archivos crudos (trazabilidad)",
        manifest.to_markdown(index=False) if len(manifest) else "_Sin archivos en data/raw/._",
        "",
        "## 2. Censo 2020 — AGEB urbana", block(census),
        "",
        "### Supresión por confidencialidad en variables KPI",
        census["suppression_table"].to_markdown(index=False) if census.get("found") else "_n/d_",
        "",
        "## 3. Polígonos AGEB — CRS y validez geométrica", block(polys),
        "",
        "## 4. Cobertura de llaves Censo ↔ Polígonos (CVEGEO)",
        ("| Concepto | n |\n|---|---|\n" + key_cov) if key_cov else "_Requiere ambas fuentes._",
        "",
        "## 5. DENUE", block(denue),
        "",
        "## 6. Delitos georreferenciados", block(crime),
        "",
        "## 7. Integración punto-en-polígono",
        pd.DataFrame(sj).to_markdown(index=False) if sj else "_Requiere polígonos y puntos._",
        "",
        "## 8. Variables fuente requeridas por KPI (preliminar)",
        kpis.to_markdown(index=False),
        "",
        "## 9. Figuras",
        *[f"![{p.stem}](../{p.relative_to(PROJECT_ROOT).as_posix()})" for p in figs],
        "",
    ]
    out = DOCS / "phase1_assessment_report.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# =============================================================================
# Orquestación
# =============================================================================
def run(raw_dir: str | None = None) -> dict[str, Any]:
    s = load_settings(raw_dir)
    for d in (OUT_DIR, OUT_MAPS, OUT_FIGURES, DOCS):
        d.mkdir(parents=True, exist_ok=True)

    log.info("1/6 Inventario de crudos en %s", s.raw_dir)
    manifest = raw_manifest(s)
    manifest.to_csv(OUT_DIR / "raw_manifest.csv", index=False)

    log.info("2/6 Censo"); census = assess_census(s)
    log.info("3/6 Polígonos AGEB"); polys = assess_polygons(s)
    g = polys.get("gdf")
    log.info("4/6 DENUE"); denue = assess_denue(s, g)
    log.info("5/6 Delitos"); crime = assess_crime(s, g)

    log.info("6/6 Evidencia")
    kpis = kpi_availability(census, polys, denue, crime)
    kpis.to_csv(OUT_DIR / "kpi_source_variables.csv", index=False)
    figs = plot_integration(g, crime, denue) if g is not None else []

    summary = {"generated": datetime.now().isoformat(timespec="seconds"),
               "study_area_prefix": s.cvegeo_prefix,
               "census": _clean(census), "ageb_polygons": _clean(polys),
               "denue": _clean(denue), "crime": _clean(crime)}
    (OUT_DIR / "phase1_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    report = write_report(s, manifest, census, polys, denue, crime, kpis, figs)
    log.info("Reporte: %s", report.relative_to(PROJECT_ROOT))
    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw-dir", default=None, help="Carpeta de datos crudos (por defecto data/raw)")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args()
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    run(a.raw_dir)


if __name__ == "__main__":
    main()
