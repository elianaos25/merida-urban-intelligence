"""ETL reproducible: RAW → CLEAN → SPATIAL JOIN → POSTGRESQL DW (Mérida Urban Intelligence).

Etapas
  1. RAW      Lee los archivos de data/raw/ (solo lectura) y registra su SHA-256.
  2. CLEAN    Censo: filas de total por AGEB, tipos numéricos, '*'/'N/D' → NULL.
              Polígonos: CRS, validez, MultiPolygon, área (EPSG:6371), islas.
              DENUE: encabezados, duplicados, coordenadas, claves, SCIAN, fechas.
  3. SPATIAL  Puntos DENUE → AGEB (intersects + desempate determinista por CVEGEO menor).
  4. LOAD     Esquema stg (staging) → sql/02_load.sql inserta en dw y valida
              → sql/03_views.sql crea las vistas de KPIs → consultas de validación.

Los resultados limpios se guardan también en data/processed/etl/ (no se versionan los .gpkg).

Uso (desde la raíz del repo, con .env configurado):
    python -m src.etl_pipeline                 # pipeline completo (recrea el esquema dw)
    python -m src.etl_pipeline --no-load       # solo RAW → CLEAN → SPATIAL JOIN (sin base de datos)
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import MultiPolygon
from sqlalchemy import text

from src.config import DATA_PROCESSED, PROJECT_ROOT, Settings, load_settings
from src.phase1_assessment import (
    assign_points_to_polygons, in_bbox, read_csv_robust, sha256, to_num,
)

log = logging.getLogger("etl")
OUT = DATA_PROCESSED / "etl"
SQL = PROJECT_ROOT / "sql"

CENSUS_MEASURES = [
    "POBTOT", "POBFEM", "POBMAS", "P_0A2", "P_3A5", "P_6A11", "P_12A14", "P_15A17", "P_18A24",
    "P_60YMAS", "POB0_14", "POB15_64", "POB65_MAS", "P_12YMAS", "PEA", "PE_INAC", "POCUPADA",
    "PDESOCUP", "VIVTOT", "TVIVHAB", "VIVPAR_HAB", "PROM_OCUP", "GRAPROES",
]
CENSUS_AVERAGES = {"PROM_OCUP", "GRAPROES"}   # promedios (numeric); el resto son conteos (integer)


# =============================================================================
# 1. RAW
# =============================================================================
def extract(s: Settings) -> dict[str, Path]:
    files = {k: s.find_file(k) for k in ("census", "ageb_polygons", "denue")}
    missing = [k for k, v in files.items() if v is None]
    if missing:
        raise FileNotFoundError(f"Faltan archivos crudos: {missing}. Ejecuta: python -m src.download_data")
    for k, p in files.items():
        log.info("RAW  %-14s %s (%.1f MB)", k, p.relative_to(s.raw_dir), p.stat().st_size / 1e6)
    return files


def source_table(s: Settings, files: dict[str, Path]) -> pd.DataFrame:
    """Una fila por archivo crudo → dw.dim_fuente (trazabilidad)."""
    meta = [  # fuente_key, capa, clave en sources.yaml, edición
        (1, "geografica", "ageb_polygons", "Marco Geoestadístico 2020 (CPV 2020)"),
        (2, "demografica", "census", "Censo de Población y Vivienda 2020"),
        (3, "economica", "denue", "DENUE (corte de la descarga)"),
    ]
    rows = []
    for key, capa, src_key, edicion in meta:
        src, path = s.source(src_key), files[src_key]
        rows.append({
            "fuente_key": key, "capa": capa, "nombre": src["name"], "institucion": src["publisher"],
            "edicion": edicion, "archivo": path.relative_to(s.raw_dir).as_posix(),
            "sha256": sha256(path), "url": src.get("url"), "grano_original": src["original_grain"],
        })
    return pd.DataFrame(rows)


# =============================================================================
# 2. CLEAN
# =============================================================================
def clean_census(s: Settings, path: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Filas de total por AGEB urbana del área de estudio, con medidas numéricas.

    Cambio de grano: el archivo original mezcla manzanas y totales; se conservan solo
    los totales por AGEB (MZA = 000), que son la cifra oficial de INEGI para la AGEB.
    """
    df, _ = read_csv_robust(path, s.source("census")["encoding_candidates"])
    for c, w in (("ENTIDAD", 2), ("MUN", 3), ("LOC", 4), ("AGEB", 4), ("MZA", 3)):
        df[c] = df[c].str.strip().str.zfill(w)
    mun = df["MUN"] == s.municipality
    loc_ok = (df["LOC"] == s.locality) if s.locality else (df["LOC"] != "0000")

    # Nombres de municipio y localidad desde sus propias filas de total
    nom_mun = df.loc[mun & (df["LOC"] == "0000"), "NOM_MUN"].iloc[0]
    # (las filas de total traen etiquetas como "Total de la localidad urbana"; las de manzana, el nombre)
    loc_names = df.loc[mun & (df["MZA"] != "000"), ["LOC", "NOM_LOC"]] \
                  .drop_duplicates("LOC").set_index("LOC")["NOM_LOC"]

    a = df[mun & loc_ok & (df["AGEB"] != "0000") & (df["MZA"] == "000")].copy()
    a["cvegeo"] = a["ENTIDAD"] + a["MUN"] + a["LOC"] + a["AGEB"]
    tokens = set(s.source("census")["suppressed_tokens"])
    out = pd.DataFrame({"cvegeo": a["cvegeo"].values})
    out["nom_mun"] = nom_mun
    out["nom_loc"] = a["LOC"].map(loc_names).values
    out["n_valores_suprimidos"] = a[CENSUS_MEASURES].apply(lambda col: col.str.strip().isin(tokens)).sum(axis=1).values
    for m in CENSUS_MEASURES:
        v = to_num(a[m]).values                      # '*', 'N/D' → NaN → NULL
        out[m.lower()] = v if m in CENSUS_AVERAGES else pd.array(np.round(v), dtype="Int64")

    dup = int(out["cvegeo"].duplicated().sum())
    out = out.drop_duplicates("cvegeo")
    stats = {"filas_archivo": int(len(df)), "filas_ageb": int(len(out)), "duplicados_eliminados": dup,
             "valores_suprimidos_total": int(out["n_valores_suprimidos"].sum()),
             "ageb_pobtot_nulo": int(out["pobtot"].isna().sum())}
    if stats["ageb_pobtot_nulo"]:
        raise ValueError("POBTOT nulo en alguna AGEB: revisar el archivo del censo")
    return out, stats


def clean_polygons(s: Settings, path: Path) -> tuple[gpd.GeoDataFrame, dict[str, Any]]:
    g = gpd.read_file(path)
    target = s.crs_working
    probe = g.geometry.iloc[[0]].representative_point()
    shift = float(probe.distance(probe.to_crs(target).set_crs(g.crs, allow_override=True)).iloc[0])
    g = g.set_crs(target, allow_override=True) if shift < 0.01 else g.to_crs(target)

    g["cvegeo"] = g["CVEGEO"].astype(str).str.strip()
    g = g[g["cvegeo"].str.startswith(s.cvegeo_prefix)].copy()
    n_invalid = int((~g.is_valid).sum())
    if n_invalid:
        g["geometry"] = g.geometry.make_valid()
    g["geometry"] = g.geometry.apply(lambda x: x if x.geom_type == "MultiPolygon" else MultiPolygon([x]))
    g["area_km2"] = g.to_crs(s.crs_area).geometry.area / 1e6

    pairs = gpd.sjoin(g[["cvegeo", "geometry"]], g[["cvegeo", "geometry"]], predicate="intersects")
    with_neighbour = set(pairs.loc[pairs["cvegeo_left"] != pairs["cvegeo_right"], "cvegeo_left"])
    g["es_isla"] = ~g["cvegeo"].isin(with_neighbour)

    out = gpd.GeoDataFrame({
        "cvegeo": g["cvegeo"], "cve_ent": g["CVE_ENT"].astype(str).str.zfill(2),
        "cve_mun": g["CVE_MUN"].astype(str).str.zfill(3), "cve_loc": g["CVE_LOC"].astype(str).str.zfill(4),
        "cve_ageb": g["CVE_AGEB"].astype(str).str.zfill(4), "area_km2": g["area_km2"].round(6),
        "es_isla": g["es_isla"],
    }, geometry=g.geometry.values, crs=target).reset_index(drop=True)
    stats = {"poligonos": int(len(out)), "invalidos_reparados": n_invalid,
             "islas": out.loc[out["es_isla"], "cvegeo"].tolist(), "area_total_km2": round(float(out["area_km2"].sum()), 3),
             "crs_reproyectado": shift >= 0.01}
    return out, stats


def clean_denue(s: Settings, path: Path) -> tuple[gpd.GeoDataFrame, dict[str, Any]]:
    """Establecimientos del municipio con coordenadas válidas como puntos EPSG:6372.

    Reglas de corrección de coordenadas (cuantificadas en Fase 1):
      - lat/lon invertidos → se intercambian;  longitud sin signo → se niega;
      - fuera de la caja de Mérida tras corregir, nulas o 0 → se descartan (se registran).
    """
    src = s.source("denue")
    df, _ = read_csv_robust(path, src["encoding_candidates"])
    df.columns = [c.lower().strip() for c in df.columns]
    pick = lambda names: next(n for n in ([names] if isinstance(names, str) else names) if n in df.columns)
    c = {k: pick(v) for k, v in src["columns"].items()}
    for k in ("name", "scian_name", "size"):
        df[c[k]] = df[c[k]].str.strip().str.replace(r"\s+", " ", regex=True)

    n_file = len(df)
    for k, w in (("ent", 2), ("mun", 3), ("loc", 4), ("ageb", 4)):
        df[c[k]] = df[c[k]].str.strip().str.upper().str.zfill(w)
    df = df[df[c["mun"]] == s.municipality].copy()
    n_mun = len(df)

    df[c["id"]] = pd.to_numeric(df[c["id"]], errors="coerce")
    no_id = int(df[c["id"]].isna().sum())
    df = df[df[c["id"]].notna()]
    dup = int(df[c["id"]].duplicated().sum())
    df = df.drop_duplicates(c["id"], keep="first")

    lat, lon = to_num(df[c["lat"]]), to_num(df[c["lon"]])
    bb = s.bbox
    swapped = ~in_bbox(lat, lon, bb) & in_bbox(lon, lat, bb)
    lat, lon = lat.where(~swapped, lon), lon.where(~swapped, lat)
    no_sign = ~in_bbox(lat, lon, bb) & in_bbox(lat, -lon, bb)
    lon = lon.where(~no_sign, -lon)
    ok = in_bbox(lat, lon, bb)
    df, lat, lon = df[ok], lat[ok], lon[ok]

    code = df[c["scian_code"]].str.strip().str.zfill(6)
    out = gpd.GeoDataFrame({
        "establecimiento_id": df[c["id"]].astype("int64").values,
        "clee": df["clee"].values if "clee" in df.columns else None,
        "nom_estab": df[c["name"]].values,
        "codigo_act": code.where(code.str.fullmatch(r"\d{6}"), "000000").values,
        "nombre_act": df[c["scian_name"]].values,
        "per_ocu": df[c["size"]].values,
        "cvegeo_declarado": (df[c["ent"]] + df[c["mun"]] + df[c["loc"]] + df[c["ageb"]]).values,
        "fecha_alta": pd.to_datetime(df[c["date"]].str.strip(), format="%Y-%m", errors="coerce").values,
    }, geometry=gpd.points_from_xy(lon, lat), crs=s.crs_wgs84).to_crs(s.crs_working)

    stats = {"filas_archivo": int(n_file), "filas_municipio": int(n_mun), "sin_id": no_id,
             "duplicados_id": dup, "latlon_invertidos_corregidos": int(swapped.sum()),
             "longitud_sin_signo_corregida": int(no_sign.sum()), "descartados_coordenadas": int((~ok).sum()),
             "establecimientos_limpios": int(len(out)),
             "fecha_alta_no_parseable": int(out["fecha_alta"].isna().sum())}
    return out, stats


# =============================================================================
# 3. SPATIAL JOIN
# =============================================================================
def spatial_join(s: Settings, pts: gpd.GeoDataFrame, polys: gpd.GeoDataFrame) -> tuple[gpd.GeoDataFrame, dict]:
    """Asigna cada establecimiento a la AGEB que lo contiene (o -1 si cae fuera).

    No se "adhieren" al polígono más cercano los puntos que quedan fuera: en Fase 1
    se verificó que son casi todos de comisarías (Caucel, Cholul, Komchén…), fuera
    del área de estudio por diseño.
    """
    p = pts.copy()
    p["_pid"] = np.arange(len(p))
    j = gpd.sjoin(p[["_pid", "geometry"]], polys[["cvegeo", "geometry"]], how="left", predicate="intersects")
    hits = j.groupby("_pid")["cvegeo"].nunique()
    j = j.sort_values(["_pid", "cvegeo"]).drop_duplicates("_pid")
    p["cvegeo_asignado"] = j.set_index("_pid").loc[p["_pid"], "cvegeo"].values
    p["metodo_asignacion"] = np.select(
        [p["cvegeo_asignado"].isna(), p["_pid"].map(hits).fillna(0).gt(1).values],
        ["fuera_area_estudio", "frontera_cvegeo_menor"], default="dentro")
    p = p.drop(columns="_pid")
    inside = p["cvegeo_asignado"].notna()
    stats = {"dentro_area_estudio": int(inside.sum()),
             "fuera_area_estudio": int((~inside).sum()),
             "empates_frontera": int((p["metodo_asignacion"] == "frontera_cvegeo_menor").sum()),
             "pct_coincide_ageb_declarada": round(100 * float(
                 (p.loc[inside, "cvegeo_asignado"] == p.loc[inside, "cvegeo_declarado"]).mean()), 2)}
    return p, stats


# =============================================================================
# 4. LOAD
# =============================================================================
def run_sql_file(engine, path: Path) -> None:
    raw = engine.raw_connection()
    try:
        with raw.cursor() as cur:
            cur.execute(path.read_text(encoding="utf-8"))
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()


def load(engine, fuentes: pd.DataFrame, polys: gpd.GeoDataFrame, censo: pd.DataFrame,
         denue: gpd.GeoDataFrame, stats: dict) -> None:
    t0 = time.time()
    log.info("LOAD 01_schema.sql (recrea el esquema dw)")
    run_sql_file(engine, SQL / "01_schema.sql")

    log.info("LOAD esquema stg (staging)")
    with engine.begin() as c:
        c.execute(text("DROP SCHEMA IF EXISTS stg CASCADE; CREATE SCHEMA stg;"))
    fuentes.to_sql("fuente", engine, schema="stg", index=False)
    polys.rename_geometry("geom").to_postgis("ageb", engine, schema="stg", index=False)
    censo.to_sql("censo_ageb", engine, schema="stg", index=False)
    d = denue.rename_geometry("geom")
    d.to_postgis("denue", engine, schema="stg", index=False, chunksize=5000)
    with engine.begin() as c:
        c.execute(text("CREATE TABLE stg.etl_stats (clave text, valor bigint)"))
        rows = [{"k": k, "v": v} for k, v in stats.items()]
        c.execute(text("INSERT INTO stg.etl_stats VALUES (:k, :v)"), rows)
    log.info("LOAD staging cargado en %.0f s", time.time() - t0)

    log.info("LOAD 02_load.sql (stg → dw, claves, validaciones)")
    run_sql_file(engine, SQL / "02_load.sql")
    log.info("LOAD 03_views.sql (vistas de KPIs)")
    run_sql_file(engine, SQL / "03_views.sql")


def validate(engine) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    checks = pd.read_sql("SELECT chequeo, esperado, obtenido, ok FROM dw.etl_validacion ORDER BY orden", engine)
    carga = pd.read_sql("SELECT tabla, filas_origen, filas_cargadas, filas_descartadas, nota "
                        "FROM dw.etl_carga ORDER BY carga_id", engine) \
              .astype({"filas_origen": "Int64", "filas_cargadas": "Int64", "filas_descartadas": "Int64"})
    ciudad = pd.read_sql("SELECT * FROM dw.v_kpi_ciudad", engine).T.rename(columns={0: "valor"})
    return checks, carga, ciudad


# =============================================================================
# Orquestación
# =============================================================================
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-load", action="store_true", help="No cargar a la base (solo limpiar y unir)")
    ap.add_argument("--raw-dir", default=None)
    a = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):          # consola de Windows: acentos y flechas
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    for noisy in ("pyogrio", "fiona"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    s = load_settings(a.raw_dir)
    OUT.mkdir(parents=True, exist_ok=True)

    files = extract(s)
    fuentes = source_table(s, files)
    censo, st_c = clean_census(s, files["census"]);         log.info("CLEAN censo     %s", st_c)
    polys, st_p = clean_polygons(s, files["ageb_polygons"]); log.info("CLEAN polígonos %s", st_p)
    denue, st_d = clean_denue(s, files["denue"]);           log.info("CLEAN DENUE     %s", st_d)

    # Integridad de llaves antes de seguir: cada AGEB censal debe tener polígono y viceversa
    ck, pk = set(censo["cvegeo"]), set(polys["cvegeo"])
    if ck != pk:
        log.warning("Llaves censo/polígono no coinciden: solo censo=%d, solo polígono=%d", len(ck - pk), len(pk - ck))

    denue, st_j = spatial_join(s, denue, polys);            log.info("SPATIAL JOIN    %s", st_j)

    censo.to_csv(OUT / "censo_ageb_clean.csv", index=False)
    polys.to_file(OUT / "ageb_clean.gpkg", driver="GPKG")
    denue.to_file(OUT / "denue_clean.gpkg", driver="GPKG")
    report = {"ejecutado": datetime.now().isoformat(timespec="seconds"), "area_estudio": s.cvegeo_prefix,
              "censo": st_c, "poligonos": st_p, "denue": st_d, "union_espacial": st_j}

    if a.no_load:
        (OUT / "etl_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        log.info("Listo (--no-load). Archivos limpios en %s", OUT.relative_to(PROJECT_ROOT))
        return 0

    from src.db import get_engine, safe_url
    engine = get_engine()
    log.info("Base de datos: %s", safe_url())
    flat = {"censo_filas_archivo": st_c["filas_archivo"], "denue_filas_municipio": st_d["filas_municipio"],
            "denue_descartados_coordenadas": st_d["descartados_coordenadas"], "denue_duplicados_id": st_d["duplicados_id"]}
    load(engine, fuentes, polys, censo, denue, flat)

    checks, carga, ciudad = validate(engine)
    print("\n=== Bitácora de carga (dw.etl_carga) ===\n" + carga.to_string(index=False))
    print("\n=== Validaciones (dw.etl_validacion) ===\n" + checks.to_string(index=False))
    print("\n=== KPIs del área de estudio (dw.v_kpi_ciudad) ===\n" + ciudad.to_string())
    checks.to_csv(OUT / "validation_checks.csv", index=False)
    carga.to_csv(OUT / "load_log.csv", index=False)
    ciudad.to_csv(OUT / "kpi_ciudad.csv")
    report["validaciones_ok"] = bool(checks["ok"].all())
    (OUT / "etl_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")

    if not checks["ok"].all():
        log.error("Hay validaciones fallidas: revisar la tabla anterior")
        return 1
    log.info("ETL completo: todas las validaciones pasaron")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
