"""Construye docs/reporte_tecnico.pdf (4–6 páginas) a partir del DW y de outputs/.

Requiere haber ejecutado antes: python -m src.etl_pipeline  y  python -m src.spatial_analysis
Uso:  python -m src.build_report
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

from src import spatial_analysis as sa

OUT = ROOT / "docs" / "reporte_tecnico.pdf"
FIG = ROOT / "outputs" / "figures"
MAPS = ROOT / "outputs" / "maps"

# ---------------------------------------------------------------- figura propia
gdf = sa.load_from_dw()
fig, axes = plt.subplots(1, 3, figsize=(15, 5.6))
sa._choropleth(axes[0], gdf, "densidad_poblacion_km2", "a) Densidad de población (hab/km²)")
sa._choropleth(axes[1], gdf, "densidad_establecimientos_km2", "b) Densidad de establecimientos (est/km²)")
top = gdf["sector_dominante"].value_counts().head(3).index.tolist()
cat = gdf["sector_dominante"].where(gdf["sector_dominante"].isin(top), "Otros").where(gdf["sector_dominante"].notna(), "Sin est.")
names = {"46": "Comercio al por menor", "81": "Otros servicios", "72": "Alojamiento y alimentos"}
cmap = {s: sa.CAT[i] for i, s in enumerate(top)} | {"Otros": "#b5b5b5", "Sin est.": "#ffffff"}
for k, c in cmap.items():
    sub = gdf[cat == k]
    if len(sub):
        sub.plot(ax=axes[2], color=c, edgecolor="#bbbbbb" if k == "Sin est." else "#ffffff", linewidth=0.15)
axes[2].legend(handles=[Patch(color=cmap[s], label=f"{s} {names.get(s, s)} ({(cat == s).sum()})") for s in top]
               + [Patch(color="#b5b5b5", label=f"Otros sectores ({(cat == 'Otros').sum()})"),
                  Patch(facecolor="#ffffff", edgecolor="#bbbbbb", label=f"Sin establecimientos ({(cat == 'Sin est.').sum()})")],
               loc="lower left", fontsize=7, frameon=False, title="AGEB por sector dominante", title_fontsize=7)
axes[2].set_title("c) Sector SCIAN dominante (KPI 10)", loc="left")
axes[2].set_axis_off()
fig.tight_layout()
f_dist = FIG / "report_distribucion.png"
fig.savefig(f_dist, dpi=170, bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- datos
corr = pd.read_csv(FIG / "phase3_correlations.csv")
gm = pd.read_csv(FIG / "phase3_global_moran.csv")
bv = pd.read_csv(FIG / "phase3_bivariate_moran.csv")
ls = pd.read_csv(FIG / "phase3_lisa_summary.csv")

# ---------------------------------------------------------------- estilos
import matplotlib as _mpl
_FONTS = Path(_mpl.get_data_path()) / "fonts" / "ttf"      # DejaVu viene incluida con matplotlib
pdfmetrics.registerFont(TTFont("DV", str(_FONTS / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DVB", str(_FONTS / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DVI", str(_FONTS / "DejaVuSans-Oblique.ttf")))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")
INK, MUTE, ACC = colors.HexColor("#191919"), colors.HexColor("#555555"), colors.HexColor("#1b64be")
body = ParagraphStyle("b", fontName="DV", fontSize=11, leading=14.6, textColor=INK, alignment=TA_JUSTIFY, spaceAfter=5)
h1 = ParagraphStyle("h1", fontName="DVB", fontSize=13.5, leading=17, textColor=ACC, spaceBefore=8, spaceAfter=4, keepWithNext=1)
title = ParagraphStyle("t", fontName="DVB", fontSize=19, leading=23, textColor=INK, spaceAfter=2)
sub = ParagraphStyle("s", fontName="DV", fontSize=11, leading=14, textColor=MUTE, spaceAfter=10)
cap = ParagraphStyle("c", fontName="DVI", fontSize=9, leading=11.5, textColor=MUTE, spaceAfter=8, spaceBefore=2)
cell = ParagraphStyle("cell", fontName="DV", fontSize=9, leading=11, textColor=INK)
cellb = ParagraphStyle("cellb", parent=cell, fontName="DVB")
bullet = ParagraphStyle("bl", parent=body, leftIndent=12, bulletIndent=2, spaceAfter=3)
W = letter[0] - 4 * cm


def P(t, s=body):
    return Paragraph(t, s)


def table(rows, widths, header=True):
    data = [[Paragraph(str(c), cellb if (header and i == 0) else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * W for w in widths], repeatRows=1 if header else 0)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 0.8 if header else 0.3,
                                                 INK if header else colors.HexColor("#dddddd")),
          ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.HexColor("#bbbbbb")),
          ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
          ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
    for r in range(1, len(rows)):
        if r % 2 == 0:
            st.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#f4f7fb")))
    t.setStyle(TableStyle(st))
    return t


def img(path, width):
    from PIL import Image as PI
    w, h = PI.open(path).size
    return Image(str(path), width=width, height=width * h / w)


def fp(p):
    return "&lt; 0.001" if p < 0.001 else f"{p:.3f}"


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 8)
    canvas.setFillColor(MUTE)
    canvas.drawString(2 * cm, 1.2 * cm, "Mérida Urban Intelligence — Reporte técnico")
    canvas.drawRightString(letter[0] - 2 * cm, 1.2 * cm, f"{doc.page}")
    canvas.restoreState()


lab = {"densidad_poblacion_km2": "Densidad de población", "densidad_establecimientos_km2": "Densidad de establecimientos",
       "tasa_pea_pct": "Tasa de PEA", "escolaridad_promedio": "Escolaridad promedio",
       "densidad_servicios_km2": "Densidad de servicios", "establecimientos_por_1000_hab": "Establecimientos / 1,000 hab",
       "pct_65_mas": "% población 65+", "densidad_comercio_menor_km2": "Densidad de comercio al por menor"}

S = []
S += [P("Mérida Urban Intelligence", title),
      P("Data Warehouse geoespacial para el análisis territorial de Mérida, Yucatán · Reporte técnico", sub),
      table([["<b>Materia</b>", "Business Intelligence", "<b>Alumna</b>", "Eliana Osorio"],
             ["<b>Profesor</b>", "Didier Omar Gamboa Angulo", "<b>Matrícula</b>", "2309169"],
             ["<b>Proyecto</b>", "Unidad 2", "<b>Fecha</b>", "Diciembre de 2026"]],
            [0.13, 0.37, 0.13, 0.37], header=False),
      Spacer(1, 6)]

# 1 -------------------------------------------------------------------------
S += [P("1. Problema y fuentes de datos", h1),
      P("Mérida concentra a casi un millón de habitantes, pero las preguntas de planeación urbana son intraurbanas: "
        "¿dónde vive la población, dónde se ubica la actividad económica y si ambos patrones coinciden en el espacio? "
        "Las fuentes oficiales no comparten representación geográfica: el Censo 2020 publica totales por manzana y AGEB, "
        "el DENUE registra cada negocio como un punto con latitud y longitud, y la cartografía del Marco Geoestadístico "
        "define los polígonos. El objetivo fue integrarlas en un Data Warehouse PostgreSQL/PostGIS reproducible del que "
        "salen todos los indicadores y análisis."),
      table([["Capa", "Fuente (INEGI)", "Grano original", "Registros usados"],
             ["Demográfica", "Censo de Población y Vivienda 2020, AGEB y manzana urbana", "Manzana + totales por AGEB",
              "483 AGEB · 921,771 hab"],
             ["Geográfica", "Marco Geoestadístico 2020 (versión censal), capa 31a", "Polígono AGEB urbana", "483 polígonos · 237.3 km²"],
             ["Económica", "DENUE, edición 11/2026", "Establecimiento (punto)", "56,948 en el municipio · 54,958 en el área"],
             ["Seguridad", "Sin fuente georreferenciada disponible", "—", "No integrada"]],
            [0.14, 0.42, 0.21, 0.23]),
      Spacer(1, 4),
      P("La capa de seguridad pública no pudo integrarse: no existe un dataset abierto de incidentes delictivos de Mérida "
        "con coordenadas (las fuentes públicas solo reportan totales municipales), por lo que se implementaron 10 de los 14 "
        "KPIs propuestos. La sección 6 discute sus consecuencias.")]

# 2 -------------------------------------------------------------------------
S += [P("2. Estrategia de integración geográfica", h1),
      P("Se eligió la <b>AGEB urbana de la localidad Mérida</b> como unidad de análisis. Es el nivel más fino en que el "
        "censo publica cifras completas y su clave CVEGEO coincide 1 a 1 con los polígonos oficiales (483 de 483). La "
        "manzana se descartó porque la supresión estadística y los conteos de 0 o 1 negocios hacen inestables las tasas; "
        "el municipio, porque es una sola unidad; y las colonias u hexágonos, porque obligan a interpolar población. "
        "Las comisarías se excluyeron por ser manchas urbanas separadas que quedarían aisladas en el análisis de vecindad."),
      P("Los puntos del DENUE se reproyectaron de WGS84 al CRS nativo del Marco Geoestadístico (EPSG:6372) y se asignaron "
        "a polígonos con una unión espacial; un punto sobre un límite se asigna a la AGEB de clave menor. La integración "
        "se validó contra la AGEB que el propio INEGI declara para cada negocio: <b>coinciden en 99.91 %</b>. Los 1,990 "
        "negocios sin AGEB pertenecen casi todos a las comisarías y se conservan marcados, no se descartan. Las áreas se "
        "calcularon en UTM 16N para reducir la distorsión de la proyección cónica nacional (≈ 1 %).")]

# 3 -------------------------------------------------------------------------
S += [P("3. Arquitectura del Data Warehouse", h1),
      P("El pipeline sigue el flujo <i>RAW → CLEAN → SPATIAL JOIN → PostgreSQL</i>. Python lee los archivos crudos sin "
        "modificarlos, limpia tipos y claves, convierte los valores suprimidos del censo en nulos (no en ceros) y resuelve "
        "la unión espacial; un script SQL carga el esquema dimensional en PostGIS (alojado en Supabase) y ejecuta 14 "
        "validaciones automáticas, entre ellas una re-verificación de cada asignación con <i>ST_Intersects</i>. Todas "
        "pasaron: los conteos y la población total se conservan entre etapas y no hay geometrías inválidas ni llaves huérfanas."),
      KeepTogether([img(ROOT / "docs" / "warehouse_model.png", W * 0.98),
                    P("Figura 1. Modelo dimensional: dos tablas de hechos de distinto grano comparten la dimensión geográfica "
                      "conformada <i>dim_ageb</i>; las vistas calculan los KPIs desde el DW.", cap)]),
      P("Se optó por <b>dos tablas de hechos</b> en lugar de una tabla resumida por AGEB. La demografía es una foto fija "
        "por AGEB; los negocios se guardan como puntos individuales con su actividad SCIAN y tamaño. Esto permite "
        "reagrupar por sector o recalcular la asignación espacial sin regresar a los archivos crudos, y deja preparado "
        "el modelo para una futura tabla de incidentes que reutilice la misma dimensión geográfica.")]

# 4 -------------------------------------------------------------------------
S += [P("4. KPIs y distribución geográfica", h1),
      table([["Indicador (área de estudio)", "Valor", "Indicador", "Valor"],
             ["Población total", "921,771", "Establecimientos", "54,958"],
             ["Densidad de población", "3,885 hab/km²", "Densidad de establecimientos", "231.6 est/km²"],
             ["Tasa de PEA (12+)", "63.1 %", "Establecimientos por 1,000 hab", "59.6"],
             ["Población 0–14 / 15–64 / 65+", "19.7 / 70.2 / 9.9 %", "Densidad comercio al por menor / servicios", "78.7 / 120.5 est/km²"],
             ["AGEB con < 100 habitantes", "16 (tasas marcadas)", "Sector dominante", "Comercio al por menor (391 AGEB)"]],
            [0.27, 0.19, 0.32, 0.22]),
      Spacer(1, 5),
      KeepTogether([img(f_dist, W),
                    P("Figura 2. Distribución por AGEB (quintiles). Fuente: vista dw.v_kpi_ageb.", cap)]),
      P("La densidad residencial es alta en un anillo intermedio y baja en el Centro Histórico y en la periferia; la "
        "densidad de negocios, en cambio, tiene su máximo en el Centro y en los corredores que salen de él. El comercio al "
        "por menor domina en 81 % de las AGEB; en el centro-norte y en algunas zonas del norte aparecen AGEB dominadas por "
        "servicios personales y de reparación (81) y de alimentos y hospedaje (72). Los KPIs por habitante deben leerse con cautela donde hay población flotante: "
        "una AGEB del Centro tiene 2,932 negocios y solo 211 residentes (13,896 negocios por cada 1,000 habitantes).")]

# 5 -------------------------------------------------------------------------
gq = gm[gm.pesos == "queen"].set_index("variable")
gk = gm[gm.pesos == "knn6"].set_index("variable")
S += [P("5. Análisis espacial", h1),
      P("<b>Correlación.</b> Se usó Spearman como medida principal porque las densidades son muy asimétricas, y Pearson "
        "sobre logaritmos como contraste. Los indicadores calculados sobre residentes excluyen las 16 AGEB con menos de "
        "100 habitantes."),
      table([["Relación", "n", "Spearman ρ (p)", "Pearson r (p)"]] +
            [[f"{lab[r.x]} vs. {lab[r.y]}", r.n, f"{r.spearman_rho:+.2f} ({fp(r.spearman_p)})",
              f"{r.pearson_r:+.2f} ({fp(r.pearson_p)})"] for r in corr.itertuples()],
            [0.56, 0.08, 0.18, 0.18]),
      Spacer(1, 4),
      P("La población y la actividad económica están moderadamente asociadas (ρ = 0.46). El porcentaje de adultos "
        "mayores se asocia con más comercio al por menor (ρ = 0.38), reflejo de las colonias consolidadas y envejecidas "
        "del centro frente a la periferia joven y residencial. La relación negativa entre tasa de PEA y negocios por "
        "habitante (ρ = −0.36) se explica en parte por el mismo efecto: donde viven menos personas en edad de trabajar "
        "hay más negocios por residente. Escolaridad y densidad de servicios no muestran una relación robusta."),
      P("<b>Autocorrelación global y matriz de pesos.</b> La vecindad se definió por contigüidad <i>Queen</i> (AGEB que "
        "comparten borde o vértice), con pesos estandarizados por fila; en promedio cada AGEB tiene 5.4 vecinos (1 a 21). "
        "Esta elección hace que las AGEB grandes de la periferia tengan más vecinos que las pequeñas del centro; para "
        "comprobar que los resultados no dependen de ello se repitió el cálculo con los 6 vecinos más cercanos (KNN-6)."),
      table([["Indicador", "I (Queen)", "I (KNN-6)", "p (999 perm.)"]] +
            [[lab[v], f"{gq.loc[v, 'I']:.2f}", f"{gk.loc[v, 'I']:.2f}", fp(gq.loc[v, "p_sim"])] for v in gq.index],
            [0.52, 0.16, 0.16, 0.16]),
      Spacer(1, 4),
      P("Los seis indicadores presentan autocorrelación positiva y significativa con ambas matrices: las AGEB se parecen "
        "a sus vecinas mucho más de lo esperado por azar. El patrón más fuerte es la escolaridad (I = 0.78), seguido de "
        "la tasa de PEA y la densidad de servicios.")]

la_e = ls.set_index("variable").loc["densidad_establecimientos_km2"]
la_s = ls.set_index("variable").loc["escolaridad_promedio"]
S += [KeepTogether([img(MAPS / "phase3_lisa_clusters.png", W),
                    P("Figura 3. Clústeres y atípicos locales (LISA, pesos Queen, p &lt; 0.05).", cap)]),
      P(f"<b>Patrones locales (LISA).</b> La actividad económica forma un núcleo <i>Alto-Alto</i> de {la_e['Alto-Alto']} AGEB "
        "en el Centro Histórico y sus corredores hacia el oriente: ocupa 18 % del área pero concentra el <b>36.8 % de los "
        f"establecimientos</b>. Los {la_e['Bajo-Bajo']} AGEB <i>Bajo-Bajo</i> están en la periferia norte, noroeste y oriente, "
        "zonas de expansión predominantemente residencial. La escolaridad dibuja una división norte–sur nítida: un clúster alto "
        f"en el norte ({la_s['Alto-Alto']} AGEB, 14.0 años en promedio) y uno bajo en el sur ({la_s['Bajo-Bajo']} AGEB, 9.2 años), "
        "una brecha de casi cinco años de escolaridad entre zonas que albergan a 20 % y 24 % de la población. Con corrección "
        f"por comparaciones múltiples (FDR) se mantienen {la_s['significativas_fdr']} AGEB significativas para escolaridad "
        f"y {la_e['significativas_fdr']} para negocios, lo que indica que el patrón educativo es el más robusto.")]

b1 = bv.set_index("x").loc["densidad_poblacion_km2"]
b2 = bv.set_index("x").loc["escolaridad_promedio"]
S += [KeepTogether([img(MAPS / "phase3_bivariate_lisa.png", W),
                    P("Figura 4. LISA bivariado: valor de x en cada AGEB frente al promedio de y en sus vecinas.", cap)]),
      P(f"<b>Relación bivariada.</b> El Moran bivariado entre densidad de población y densidad de negocios en las AGEB "
        f"vecinas es positivo y significativo (I<sub>BV</sub> = {b1.I_BV:.2f}, p = {fp(b1.p_sim)}): las zonas más pobladas "
        "tienden a estar rodeadas de actividad económica, sobre todo en el anillo que circunda el Centro. El Centro "
        f"Histórico aparece como atípico <i>Bajo-Alto</i> ({int(b1['Bajo-Alto'])} AGEB): pocos residentes rodeados de mucha "
        "actividad, un síntoma de despoblamiento del centro. En contraste, escolaridad y densidad de servicios vecina no "
        f"están asociadas (I<sub>BV</sub> = {b2.I_BV:.2f}, p = {fp(b2.p_sim)}): el norte con mayor escolaridad no es donde "
        "se concentran los servicios. <b>Estas asociaciones son espaciales, no causales</b>: no prueban que la población "
        "atraiga negocios ni lo contrario.")]

# 6 -------------------------------------------------------------------------
S += [P("6. Limitaciones y precauciones de interpretación", h1)]
for t in [
    "<b>Sin capa de seguridad.</b> No se calcularon los KPIs de incidencia delictiva (11–14) ni se analizó la relación "
    "entre delitos y actividad económica. El modelo admite agregar una tabla de incidentes ligada a <i>dim_ageb</i> si se "
    "obtiene un dataset con coordenadas.",
    "<b>Desfase temporal.</b> La población es de 2020 y los negocios de noviembre de 2026; las zonas de crecimiento "
    "reciente pueden tener más residentes que los censados.",
    "<b>Población residente, no flotante.</b> Las tasas por habitante exageran la actividad en el Centro y en zonas "
    "comerciales; se excluyeron AGEB con menos de 100 habitantes de los análisis por residente.",
    "<b>Problema de la unidad de área modificable (MAUP).</b> Los coeficientes dependen de la zonificación AGEB y de la "
    "matriz de vecindad; la prueba con KNN-6 mostró los mismos signos y significancia, pero otra escala podría cambiar "
    "las magnitudes.",
    "<b>Cobertura del DENUE.</b> Registra establecimientos fijos; el comercio informal y ambulante no está representado.",
    "<b>Causalidad.</b> La autocorrelación y las asociaciones bivariadas describen coincidencias geográficas; para "
    "explicarlas se requerirían modelos con controles (p. ej., regresión espacial) y fuentes adicionales.",
]:
    S.append(Paragraph(t, bullet, bulletText="•"))
S += [P("En conjunto, el Data Warehouse permite comparar de forma reproducible las 483 AGEB de Mérida y muestra una "
        "ciudad con actividad económica concentrada en el centro, periferias residenciales con pocos servicios y una "
        "marcada división socioeducativa norte–sur, patrones que conviene considerar en la planeación de equipamiento y "
        "movilidad.")]

doc = SimpleDocTemplate(str(OUT), pagesize=letter, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                        bottomMargin=1.9 * cm, title="Mérida Urban Intelligence — Reporte técnico", author="Eliana Osorio", subject="Business Intelligence — Prof. Didier Omar Gamboa Angulo")
doc.build(S, onFirstPage=footer, onLaterPages=footer)
from pypdf import PdfReader
print("páginas:", len(PdfReader(OUT).pages))
