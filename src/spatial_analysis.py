"""Fase 3 — Analítica espacial desde PostgreSQL/PostGIS (Mérida Urban Intelligence).

Fuente ÚNICA: la vista dw.v_kpi_ageb del Data Warehouse (nunca archivos crudos ni CSV).

  1. Distribución geográfica  → mapas comparativos (cuantiles) en outputs/maps/
  2. Correlación              → Spearman (principal) y Pearson sobre log, ≥ 3 relaciones
  3. Moran global             → ≥ 2 indicadores, 999 permutaciones, Queen + robustez KNN-6
  4. LISA (Moran local)       → clústeres HH/LL y atípicos HL/LH (p < 0.05; también FDR)
  5. Moran bivariado          → relación espacial entre dos variables distintas
Resultados numéricos: outputs/figures/*.csv y docs/phase3_results.md (generado).

Matriz de pesos (decisión documentada):
  Contigüidad tipo Queen (vecinos = AGEB que comparten borde o vértice), estandarizada
  por filas. La AGEB aislada se conecta a su vecino más cercano (KNN-1) para no
  quedar con rezago espacial nulo. Como prueba de sensibilidad se repite el Moran
  global con k = 6 vecinos más cercanos.

Uso:  python -m src.spatial_analysis
"""
from __future__ import annotations

import logging
import sys
import warnings
from datetime import datetime

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from esda.moran import Moran, Moran_BV, Moran_Local, Moran_Local_BV  # noqa: E402
from esda import fdr  # noqa: E402
from libpysal.weights import KNN, Queen, attach_islands  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from scipy import stats  # noqa: E402

from src.config import DOCS, OUT_FIGURES, OUT_MAPS  # noqa: E402
from src.db import get_engine, safe_url  # noqa: E402

log = logging.getLogger("fase3")
SEED = 20261211
PERMS = 999
ALPHA = 0.05

# Paleta (secuencial de un tono, claro → oscuro) y colores de clúster LISA
SEQ = ["#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#0e3d7e"]
LISA_COLORS = {"Alto-Alto": "#ec4647", "Bajo-Bajo": "#257de0", "Bajo-Alto": "#84b9f3",
               "Alto-Bajo": "#f4a3a3", "No significativo": "#e9e9e9"}
CAT = ["#257de0", "#f47230", "#00b894"]
TEXT, MUTED, EDGE = "#191919", "#666666", "#ffffff"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.titleweight": "bold",
                     "axes.titlesize": 10, "text.color": TEXT, "axes.labelcolor": TEXT,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": "#cccccc"})

# Variables analíticas: (columna en la vista, etiqueta, transformación)
VARS = {
    "densidad_poblacion_km2":        ("Densidad de población (hab/km²)", "log"),
    "tasa_pea_pct":                  ("Tasa de PEA (%)", None),
    "pct_65_mas":                    ("Población de 65+ (%)", None),
    "escolaridad_promedio":          ("Escolaridad promedio (años)", None),
    "densidad_establecimientos_km2": ("Densidad de establecimientos (est/km²)", "log"),
    "establecimientos_por_1000_hab": ("Establecimientos por 1,000 hab", "log"),
    "densidad_comercio_menor_km2":   ("Densidad de comercio al por menor (est/km²)", "log"),
    "densidad_servicios_km2":        ("Densidad de servicios (est/km²)", "log"),
}
# Indicadores calculados sobre residentes: inestables en AGEB con < 100 habitantes → se excluyen
PER_CAPITA = {"establecimientos_por_1000_hab", "tasa_pea_pct", "pct_65_mas", "escolaridad_promedio"}


# =============================================================================
# Datos (solo desde el DW)
# =============================================================================
def load_from_dw() -> gpd.GeoDataFrame:
    sql = "SELECT * FROM dw.v_kpi_ageb ORDER BY cvegeo"
    gdf = gpd.read_postgis(sql, get_engine(), geom_col="geom")
    for col in VARS:
        gdf[col] = pd.to_numeric(gdf[col], errors="coerce")
    for col, (_, tr) in VARS.items():
        if tr == "log":
            gdf[f"log_{col}"] = np.log1p(gdf[col])
    log.info("Leídas %d AGEB desde dw.v_kpi_ageb (CRS %s)", len(gdf), gdf.crs)
    return gdf


def analysis_col(col: str) -> str:
    return f"log_{col}" if VARS[col][1] == "log" else col


def valid_subset(gdf: gpd.GeoDataFrame, cols: list[str]) -> gpd.GeoDataFrame:
    mask = gdf[[analysis_col(c) for c in cols]].notna().all(axis=1)
    if any(c in PER_CAPITA for c in cols):
        mask &= ~gdf["poblacion_baja"].astype(bool)
    return gdf[mask].reset_index(drop=True)


# =============================================================================
# Pesos espaciales
# =============================================================================
def build_weights(gdf: gpd.GeoDataFrame, kind: str = "queen"):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if kind == "queen":
            w = Queen.from_dataframe(gdf, use_index=False)
            if w.islands:
                w = attach_islands(w, KNN.from_dataframe(gdf.set_geometry(gdf.centroid), k=1))
        else:
            w = KNN.from_dataframe(gdf.set_geometry(gdf.centroid), k=6)
    w.transform = "r"
    return w


def weights_summary(w) -> dict:
    card = pd.Series(w.cardinalities)
    return {"n": w.n, "vecinos_media": round(card.mean(), 2), "vecinos_min": int(card.min()),
            "vecinos_max": int(card.max()), "islas": len(w.islands),
            "pct_no_cero": round(w.pct_nonzero, 3)}


# =============================================================================
# 1. Mapas comparativos
# =============================================================================
def _choropleth(ax, gdf, col, title):
    vals = gdf[col]
    ok = vals.notna()
    import mapclassify
    q = mapclassify.Quantiles(vals[ok], k=5)
    if (~ok).any():
        gdf.loc[~ok].plot(ax=ax, color="#ffffff", edgecolor="#bbbbbb", linewidth=0.2, hatch="////")
    gdf.loc[ok].assign(_c=q.yb).plot(ax=ax, column="_c", cmap=ListedColormap(SEQ), edgecolor=EDGE,
                                     linewidth=0.15, vmin=0, vmax=4)
    bins = [vals[ok].min(), *q.bins]
    fmt = (lambda v: f"{v:,.0f}") if bins[-1] >= 100 else (lambda v: f"{v:,.1f}")
    handles = [Patch(color=SEQ[i], label=f"{fmt(bins[i])} – {fmt(bins[i+1])}") for i in range(5)]
    if (~ok).any():
        handles.append(Patch(facecolor="#ffffff", edgecolor="#bbbbbb", hatch="////", label="Sin dato"))
    ax.legend(handles=handles, loc="lower left", fontsize=7, frameon=False, title="Quintiles",
              title_fontsize=7)
    ax.set_title(title, loc="left")
    ax.set_axis_off()


def maps(gdf: gpd.GeoDataFrame) -> list[str]:
    out = []
    panels = {
        "phase3_map_demografia.png": ("Demografía por AGEB urbana — Mérida (Censo 2020)", [
            ("densidad_poblacion_km2", "Densidad de población (hab/km²)"),
            ("tasa_pea_pct", "Tasa de PEA (% de 12+)"),
            ("pct_65_mas", "Población de 65 años y más (%)"),
            ("escolaridad_promedio", "Escolaridad promedio (años)")]),
        "phase3_map_economia.png": ("Actividad económica por AGEB urbana — Mérida (DENUE)", [
            ("densidad_establecimientos_km2", "Densidad de establecimientos (est/km²)"),
            ("establecimientos_por_1000_hab", "Establecimientos por 1,000 hab"),
            ("densidad_comercio_menor_km2", "Densidad de comercio al por menor (est/km²)"),
            ("densidad_servicios_km2", "Densidad de servicios (est/km²)")]),
    }
    for fname, (suptitle, items) in panels.items():
        fig, axes = plt.subplots(2, 2, figsize=(11, 11.5))
        for ax, (col, title) in zip(axes.flat, items):
            g = gdf.copy()
            if col in PER_CAPITA:
                g.loc[g["poblacion_baja"].astype(bool), col] = np.nan
                title += "\n(sin dato: AGEB con < 100 hab o valor suprimido)"
            _choropleth(ax, g, col, title)
        fig.suptitle(suptitle, x=0.02, ha="left", fontsize=13, fontweight="bold")
        fig.text(0.02, 0.01, "Fuente: dw.v_kpi_ageb (PostgreSQL/PostGIS). Clasificación por quintiles.",
                 fontsize=7, color=MUTED)
        fig.tight_layout(rect=(0, 0.02, 1, 0.97))
        fig.savefig(OUT_MAPS / fname, dpi=150, bbox_inches="tight")
        plt.close(fig)
        out.append(fname)

    # Sector dominante (categórico): 3 sectores más frecuentes + "Otros"
    top = gdf["sector_dominante"].value_counts().head(3).index.tolist()
    names = gdf.drop_duplicates("sector_dominante").set_index("sector_dominante")["nombre_sector_dominante"]
    cat = gdf["sector_dominante"].where(gdf["sector_dominante"].isin(top), "Otros")
    cat = cat.where(gdf["sector_dominante"].notna(), "Sin establecimientos")
    colors = {s: CAT[i] for i, s in enumerate(top)} | {"Otros": "#b5b5b5", "Sin establecimientos": "#ffffff"}
    fig, ax = plt.subplots(figsize=(8, 8.5))
    for k, c in colors.items():
        sub = gdf[cat == k]
        if len(sub):
            sub.plot(ax=ax, color=c, edgecolor="#bbbbbb" if k == "Sin establecimientos" else EDGE, linewidth=0.2)
    label = lambda s: f"{s} · {names.get(s, '')[:45]} ({(cat == s).sum()})"
    handles = [Patch(color=colors[s], label=label(s)) for s in top] + [
        Patch(color=colors["Otros"], label=f"Otros sectores ({(cat == 'Otros').sum()})"),
        Patch(facecolor="#ffffff", edgecolor="#bbbbbb", label=f"Sin establecimientos ({(cat == 'Sin establecimientos').sum()})")]
    ax.legend(handles=handles, loc="lower left", fontsize=7, frameon=False, title="Sector SCIAN dominante (n AGEB)",
              title_fontsize=7)
    ax.set_title("Actividad económica dominante por AGEB (KPI 10)", loc="left")
    ax.set_axis_off()
    fig.savefig(OUT_MAPS / "phase3_map_sector_dominante.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    out.append("phase3_map_sector_dominante.png")
    return out


# =============================================================================
# 2. Correlación
# =============================================================================
PAIRS = [
    ("densidad_poblacion_km2", "densidad_establecimientos_km2"),
    ("escolaridad_promedio", "densidad_servicios_km2"),
    ("tasa_pea_pct", "establecimientos_por_1000_hab"),
    ("pct_65_mas", "densidad_comercio_menor_km2"),
    ("escolaridad_promedio", "tasa_pea_pct"),
]


def correlations(gdf: gpd.GeoDataFrame) -> pd.DataFrame:
    rows = []
    fig, axes = plt.subplots(1, len(PAIRS), figsize=(4.2 * len(PAIRS), 4))
    for ax, (x, y) in zip(axes, PAIRS):
        d = valid_subset(gdf, [x, y])
        xa, ya = d[analysis_col(x)], d[analysis_col(y)]
        rho, p_rho = stats.spearmanr(d[x], d[y])
        r, p_r = stats.pearsonr(xa, ya)
        rows.append({"x": x, "y": y, "n": len(d), "spearman_rho": round(rho, 3), "spearman_p": p_rho,
                     "pearson_r": round(r, 3), "pearson_p": p_r,
                     "pearson_sobre": f"{'log(1+x)' if VARS[x][1] else 'x'} vs {'log(1+y)' if VARS[y][1] else 'y'}"})
        ax.scatter(xa, ya, s=10, color="#257de0", alpha=0.55, edgecolor="none")
        ax.set_xlabel(("log(1+) " if VARS[x][1] else "") + VARS[x][0], fontsize=8)
        ax.set_ylabel(("log(1+) " if VARS[y][1] else "") + VARS[y][0], fontsize=8)
        ax.set_title(f"ρ = {rho:.2f}   r = {r:.2f}   n = {len(d)}", fontsize=9, loc="left")
        ax.grid(color="#eeeeee", linewidth=0.6)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    fig.suptitle("Correlaciones entre indicadores por AGEB (Spearman ρ sobre valores; Pearson r sobre log)",
                 x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT_FIGURES / "phase3_correlations.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    res = pd.DataFrame(rows)
    res.to_csv(OUT_FIGURES / "phase3_correlations.csv", index=False)
    return res


# =============================================================================
# 3. Moran global
# =============================================================================
GLOBAL = ["densidad_poblacion_km2", "densidad_establecimientos_km2", "tasa_pea_pct",
          "escolaridad_promedio", "densidad_servicios_km2", "establecimientos_por_1000_hab"]


def global_moran(gdf: gpd.GeoDataFrame) -> tuple[pd.DataFrame, dict]:
    rows, wsum = [], {}
    for col in GLOBAL:
        d = valid_subset(gdf, [col])
        y = d[analysis_col(col)].to_numpy()
        for kind in ("queen", "knn6"):
            w = build_weights(d, "queen" if kind == "queen" else "knn")
            if col == GLOBAL[0]:
                wsum[kind] = weights_summary(w)
            np.random.seed(SEED)
            m = Moran(y, w, permutations=PERMS)
            rows.append({"variable": col, "transformacion": VARS[col][1] or "ninguna", "pesos": kind, "n": len(d),
                         "I": round(m.I, 4), "E[I]": round(m.EI, 4), "z_sim": round(m.z_sim, 2),
                         "p_sim": m.p_sim, "significativo": m.p_sim < ALPHA})
    res = pd.DataFrame(rows)
    res.to_csv(OUT_FIGURES / "phase3_global_moran.csv", index=False)
    return res, wsum


# =============================================================================
# 4. LISA
# =============================================================================
QUAD = {1: "Alto-Alto", 2: "Bajo-Alto", 3: "Bajo-Bajo", 4: "Alto-Bajo"}


def lisa(gdf: gpd.GeoDataFrame, cols: list[str]) -> pd.DataFrame:
    rows = []
    fig, axes = plt.subplots(1, len(cols), figsize=(7.5 * len(cols), 8))
    for ax, col in zip(np.atleast_1d(axes), cols):
        d = valid_subset(gdf, [col])
        w = build_weights(d)
        np.random.seed(SEED)
        lm = Moran_Local(d[analysis_col(col)].to_numpy(), w, permutations=PERMS, seed=SEED)
        sig = lm.p_sim < ALPHA
        d["cluster"] = np.where(sig, pd.Series(lm.q).map(QUAD), "No significativo")
        fdr_thr = fdr(lm.p_sim, ALPHA)
        counts = d["cluster"].value_counts()
        rows.append({"variable": col, "n": len(d), **{k: int(counts.get(k, 0)) for k in LISA_COLORS},
                     "significativas_fdr": int((lm.p_sim <= fdr_thr).sum())})
        d[["cvegeo", "cluster"]].assign(p_sim=lm.p_sim, Ii=lm.Is).to_csv(
            OUT_FIGURES / f"phase3_lisa_{col}.csv", index=False)
        _cluster_map(ax, gdf, d, f"LISA — {VARS[col][0]}")
    fig.text(0.01, 0.01, f"Pesos Queen (fila-estandarizados), {PERMS} permutaciones, p < {ALPHA}. "
             "Alto-Alto/Bajo-Bajo = clústeres; Alto-Bajo/Bajo-Alto = atípicos espaciales.",
             fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT_MAPS / "phase3_lisa_clusters.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    res = pd.DataFrame(rows)
    res.to_csv(OUT_FIGURES / "phase3_lisa_summary.csv", index=False)
    return res


def _cluster_map(ax, base, d, title):
    base.plot(ax=ax, color="#ffffff", edgecolor="#cccccc", linewidth=0.2)   # AGEB excluidas
    for k, c in LISA_COLORS.items():
        sub = d[d["cluster"] == k]
        if len(sub):
            sub.plot(ax=ax, color=c, edgecolor=EDGE, linewidth=0.2)
    counts = d["cluster"].value_counts()
    ax.legend(handles=[Patch(color=c, label=f"{k} ({counts.get(k, 0)})") for k, c in LISA_COLORS.items()],
              loc="lower left", fontsize=8, frameon=False)
    ax.set_title(title, loc="left")
    ax.set_axis_off()


# =============================================================================
# 5. Moran bivariado
# =============================================================================
BIVARIATE = [
    ("escolaridad_promedio", "densidad_servicios_km2"),
    ("densidad_poblacion_km2", "densidad_establecimientos_km2"),
]


def bivariate(gdf: gpd.GeoDataFrame) -> pd.DataFrame:
    rows = []
    fig, axes = plt.subplots(1, len(BIVARIATE), figsize=(7.5 * len(BIVARIATE), 8))
    for ax, (x, y) in zip(axes, BIVARIATE):
        d = valid_subset(gdf, [x, y])
        w = build_weights(d)
        xv, yv = d[analysis_col(x)].to_numpy(), d[analysis_col(y)].to_numpy()
        np.random.seed(SEED)
        bv = Moran_BV(xv, yv, w, permutations=PERMS)
        lbv = Moran_Local_BV(xv, yv, w, permutations=PERMS, seed=SEED)
        d["cluster"] = np.where(lbv.p_sim < ALPHA, pd.Series(lbv.q).map(QUAD), "No significativo")
        counts = d["cluster"].value_counts()
        rows.append({"x": x, "y_rezago": y, "n": len(d), "I_BV": round(bv.I, 4), "z_sim": round(bv.z_sim, 2),
                     "p_sim": bv.p_sim, **{k: int(counts.get(k, 0)) for k in LISA_COLORS}})
        _cluster_map(ax, gdf, d, f"Bivariado: {VARS[x][0]}\n(x) vs. rezago de {VARS[y][0]} (y)")
    fig.text(0.01, 0.01, "Alto-Alto: x alto rodeado de y alto. Asociación espacial, NO causalidad.",
             fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(OUT_MAPS / "phase3_bivariate_lisa.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    res = pd.DataFrame(rows)
    res.to_csv(OUT_FIGURES / "phase3_bivariate_moran.csv", index=False)
    return res


# =============================================================================
# Reporte
# =============================================================================
def fmt_p(p: float) -> str:
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def write_report(n, wsum, corr, gm, ls, bv) -> None:
    c = corr.copy()
    c["spearman_p"] = c["spearman_p"].map(fmt_p)
    c["pearson_p"] = c["pearson_p"].map(fmt_p)
    g = gm.copy()
    g["p_sim"] = g["p_sim"].map(fmt_p)
    b = bv.copy()
    b["p_sim"] = b["p_sim"].map(fmt_p)
    md = f"""# Resultados de la Fase 3 — Analítica espacial

_Generado por `src/spatial_analysis.py` el {datetime.now():%Y-%m-%d %H:%M} a partir de `dw.v_kpi_ageb`
({n} AGEB urbanas de Mérida). Semilla {SEED}, {PERMS} permutaciones, α = {ALPHA}._

## Matriz de pesos espaciales

Contigüidad **Queen** (AGEB que comparten borde o vértice), estandarizada por filas; la AGEB aislada se
conecta a su vecino más cercano. Sensibilidad: **KNN k = 6**.

| Pesos | n | vecinos (media) | mín | máx | islas |
|---|---|---|---|---|---|
| Queen | {wsum['queen']['n']} | {wsum['queen']['vecinos_media']} | {wsum['queen']['vecinos_min']} | {wsum['queen']['vecinos_max']} | {wsum['queen']['islas']} |
| KNN-6 | {wsum['knn6']['n']} | {wsum['knn6']['vecinos_media']} | {wsum['knn6']['vecinos_min']} | {wsum['knn6']['vecinos_max']} | {wsum['knn6']['islas']} |

**Implicaciones:**
- **Queen.** Define "vecindad" como contacto físico. Las AGEB grandes de la periferia tienen más vecinos que las pequeñas del centro, así que el rezago espacial promedia áreas de tamaño muy distinto.
- **KNN-6.** Iguala el número de vecinos, pero puede conectar AGEB separadas por vialidades o espacios no urbanizados.
- **Robustez.** Si ambas matrices dan el mismo signo y la misma significancia, el patrón no depende de la elección de vecindad.

## Correlaciones

Spearman ρ sobre los valores originales (robusto a la asimetría de densidades); Pearson r sobre log(1+x) cuando se indica.
Los indicadores calculados sobre residentes (tasas, porcentajes, escolaridad) excluyen AGEB con menos de 100 habitantes.

{c.to_markdown(index=False)}

## Moran global

{g.to_markdown(index=False)}

## LISA (Moran local)

Número de AGEB por tipo de clúster (p < {ALPHA}); `significativas_fdr` = AGEB que siguen significativas con corrección FDR.

{ls.to_markdown(index=False)}

## Moran bivariado

I_BV mide la asociación entre x en cada AGEB y el promedio de y en sus vecinas.

{b.to_markdown(index=False)}

> **Asociación espacial no implica causalidad.** Estos estadísticos describen coincidencias geográficas;
> no prueban que una variable cause la otra (puede haber variables omitidas, efecto MAUP y desfase temporal
> entre el Censo 2020 y el corte del DENUE).
"""
    (DOCS / "phase3_results.md").write_text(md, encoding="utf-8")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    OUT_MAPS.mkdir(parents=True, exist_ok=True)
    OUT_FIGURES.mkdir(parents=True, exist_ok=True)
    log.info("Base de datos: %s", safe_url())

    gdf = load_from_dw()
    log.info("1/5 Mapas: %s", maps(gdf))
    corr = correlations(gdf);  log.info("2/5 Correlaciones\n%s", corr.to_string(index=False))
    gm, wsum = global_moran(gdf); log.info("3/5 Moran global\n%s", gm.to_string(index=False))
    ls = lisa(gdf, ["densidad_establecimientos_km2", "escolaridad_promedio"])
    log.info("4/5 LISA\n%s", ls.to_string(index=False))
    bv = bivariate(gdf);       log.info("5/5 Moran bivariado\n%s", bv.to_string(index=False))
    write_report(len(gdf), wsum, corr, gm, ls, bv)
    log.info("Resultados: docs/phase3_results.md · mapas en outputs/maps · tablas en outputs/figures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
