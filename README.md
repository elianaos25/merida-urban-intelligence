# Mérida Urban Intelligence — Geospatial Data Warehouse

Data Warehouse geoespacial **reproducible** en PostgreSQL/PostGIS que integra datos demográficos (Censo 2020),
económicos (DENUE) y cartográficos (Marco Geoestadístico 2020) de la ciudad de Mérida, Yucatán, a nivel de
**AGEB urbana**. Desde él se calculan 10 KPIs territoriales y se analizan patrones espaciales: Moran global, LISA y Moran bivariado.

| | |
|---|---|
| **Área de estudio** | 483 AGEB urbanas de la localidad Mérida (CVEGEO `310500001****`) · 237.3 km² · 921,771 habitantes |
| **Establecimientos** | 54,958 dentro del área de estudio (56,948 en el municipio) |
| **Base de datos** | PostgreSQL + PostGIS 3 en Supabase (también funciona con una instalación local) |
| **Pipeline** | `RAW → CLEAN → SPATIAL JOIN → POSTGRESQL DW` con 14 validaciones automáticas |

> **Alcance.** La capa de **seguridad pública no se integró**: no se dispuso de un dataset de incidentes delictivos
> de Mérida con coordenadas. Por eso no se calculan los KPIs 11–14. El modelo admite agregarla sin rediseño
> (ver [Limitaciones](#9-supuestos-calidad-de-datos-y-limitaciones)).

---

## Contenido
1. [Objetivo](#1-objetivo)
2. [Fuentes de datos](#2-fuentes-de-datos)
3. [Estrategia geográfica](#3-estrategia-geográfica)
4. [Pipeline ETL](#4-pipeline-etl)
5. [PostgreSQL/PostGIS y modelo dimensional](#5-postgresqlpostgis-y-modelo-dimensional)
6. [KPIs](#6-kpis)
7. [Analítica espacial](#7-analítica-espacial)
8. [Reproducir el proyecto](#8-reproducir-el-proyecto)
9. [Supuestos, calidad de datos y limitaciones](#9-supuestos-calidad-de-datos-y-limitaciones)
10. [Estructura del repositorio](#10-estructura-del-repositorio)
11. [Colaboración en Git](#11-colaboración-en-git)

---

## 1. Objetivo

Construir un Data Warehouse que permita:
- **calcular KPIs territoriales** comparables entre zonas de Mérida;
- **comparar áreas** de la ciudad entre sí;
- **evaluar si los patrones** demográficos y económicos están asociados geográficamente.

Todo se calcula desde la base de datos, nunca desde archivos crudos.

## 2. Fuentes de datos

| Capa | Fuente | Edición | Grano original | Variables usadas |
|---|---|---|---|---|
| Demográfica | INEGI, Censo de Población y Vivienda 2020, *Principales resultados por AGEB y manzana urbana*, Yucatán | CPV 2020 | Manzana urbana, con filas de total por AGEB, localidad, municipio y entidad (40,140 filas, 232 columnas) | `POBTOT`, `PEA`, `P_12YMAS`, `POB0_14`, `POB15_64`, `POB65_MAS`, `P_18A24`, `P_60YMAS`, `GRAPROES`, `PROM_OCUP`, viviendas… (23 variables) |
| Geográfica | INEGI, Marco Geoestadístico 2020 (versión del Censo 2020), Yucatán, capa `31a.shp` | MG 2020 | Polígono AGEB urbana (1,532 en el estado) | `CVEGEO`, `CVE_ENT`, `CVE_MUN`, `CVE_LOC`, `CVE_AGEB`, geometría |
| Económica | INEGI, DENUE, Yucatán | **11/2026** (25-nov-2026) | Establecimiento, como punto lat/lon (146,448 en el estado) | `ID`, `CODIGO_ACT` (SCIAN), `NOMBRE_ACT`, `PER_OCU`, `LATITUD`, `LONGITUD`, `CVE_AGEB`, `FECHA_ALTA` |
| Seguridad | — | — | — | No disponible (ver alcance) |

**Trazabilidad**
- `python -m src.download_data` descarga los ZIP oficiales y registra URL, fecha y SHA-256 en `data/raw/download_log.csv`.
- `data/processed/phase1/raw_manifest.csv` guarda la huella de cada archivo crudo.
- En la base de datos, `dw.dim_fuente` conserva archivo, edición y SHA-256 de cada fuente, y cada fila de hechos apunta a su fuente.
- `data/raw/` nunca se modifica.

Detalle completo: [`docs/data_sources.md`](docs/data_sources.md).

## 3. Estrategia geográfica

**Unidad elegida: AGEB urbana**, limitada a la localidad Mérida (0001).

| Alternativa | Por qué no |
|---|---|
| Manzana | Hay 15,735 en Mérida con muchos valores suprimidos (`*`); la mayoría tendría 0 o 1 establecimiento, así que las tasas serían inestables; un punto en la calle cambia de manzana |
| Colonia | No hay polígono oficial INEGI ni datos censales a ese nivel; habría que repartir la población por área (interpolación) |
| Malla hexagonal | Exige interpolar el censo e introduce error |
| Municipio | Es una sola unidad (n = 1): no permite comparar ni hacer análisis espacial |

**Por qué AGEB:**
- Es el nivel más fino con datos censales completos.
- Tiene polígono oficial y su clave `CVEGEO` coincide 1:1 con el censo: 483/483, verificado.
- Da suficientes unidades para Moran y LISA.
- DENUE declara su AGEB, lo que permite validar la unión espacial.
- Se excluyen las comisarías (Caucel, Cholul, Komchén…) porque son manchas urbanas separadas que quedarían como islas en la matriz de vecindad. Esto se configura en `src/sources.yaml`.

**Integración lat/lon → polígono**
1. Las coordenadas WGS84 (EPSG:4326) se convierten en puntos y se reproyectan a **EPSG:6372** (Mexico ITRF2008 / LCC, CRS nativo del Marco Geoestadístico; el `.prj` de INEGI se verifica como equivalente sin reproyectar polígonos).
2. Unión espacial con `intersects`. Un punto sobre un límite compartido se asigna al **CVEGEO menor**, una regla determinista.
3. Los puntos sin AGEB se conservan con `ageb_key = -1`; no se "adhieren" al polígono más cercano.
4. **Validación:** el 99.91 % de los establecimientos coincide con la AGEB que declara INEGI, y PostGIS re-verifica cada asignación con `ST_Intersects`.
5. Las áreas se calculan en **EPSG:6371** (UTM 16N), con menos distorsión local que LCC (≈ 1 %).

Detalle: [`docs/geographic_unit_decision.md`](docs/geographic_unit_decision.md) · evidencia: [`docs/phase1_assessment_report.md`](docs/phase1_assessment_report.md).

## 4. Pipeline ETL

`src/etl_pipeline.py` sigue el flujo **RAW → CLEAN → SPATIAL JOIN → POSTGRESQL DW**:

| Etapa | Qué hace | Decisiones principales |
|---|---|---|
| **RAW** | Localiza los archivos por patrón (`src/sources.yaml`) y calcula SHA-256 | Solo lectura sobre `data/raw/` |
| **CLEAN · Censo** | Conserva solo las filas de total por AGEB (`MZA = 000`) del área de estudio. Convierte texto a número; `*` y `N/D` pasan a `NULL` | **Cambio de grano:** de 40,140 filas mezcladas a 483 AGEB. Los valores suprimidos no se imputan; se cuentan en `n_valores_suprimidos` (156 en total) |
| **CLEAN · Polígonos** | CRS, validez (`make_valid` si hace falta), `MultiPolygon`, área en UTM 16N, detección de islas | 0 geometrías inválidas y 1 isla (`3105000017039`) |
| **CLEAN · DENUE** | Normaliza encabezados (el DENUE 2026 los trae en MAYÚSCULAS), rellena claves con ceros, elimina duplicados por `ID` y convierte el SCIAN a 6 dígitos y la fecha a `date` | Corrige lat/lon invertidos y longitudes sin signo; descarta coordenadas fuera de Mérida (0 casos en este corte) |
| **SPATIAL JOIN** | Asigna cada punto a una AGEB (GeoPandas) | 54,958 dentro y 1,990 fuera del área (en su mayoría comisarías); 0 empates de frontera |
| **LOAD** | `01_schema.sql` → esquema `stg` → `02_load.sql` (inserta en `dw`, genera claves sustitutas, bitácora y validaciones) → `03_views.sql` | Idempotente: se puede volver a ejecutar sin duplicar datos |

**Validaciones automáticas** (`dw.etl_validacion`, 14 chequeos; todos pasan):
- conteos iguales entre staging y DW;
- llaves censo ↔ polígono sin huérfanos;
- población total conservada (921,771);
- 0 geometrías inválidas y SRID uniforme (6372);
- re-verificación PostGIS de la unión espacial;
- 0 actividades o estratos no reconocidos;
- coincidencia ≥ 95 % con la AGEB declarada por DENUE (resultado: 99.91 %).

## 5. PostgreSQL/PostGIS y modelo dimensional

![Modelo dimensional](docs/warehouse_model.png)

Es un modelo en estrella con **dos tablas de hechos de distinto grano** que comparten la dimensión geográfica `dim_ageb`.

| Tabla | Tipo | Grano / contenido |
|---|---|---|
| `fact_demografia_ageb` | Hechos (foto fija) | 1 fila por AGEB urbana (Censo 2020): 23 medidas; NULL = valor suprimido |
| `fact_establecimiento` | Hechos (transacción) | 1 fila por establecimiento DENUE: conteo = 1, punto `geom`, método de asignación |
| `dim_ageb` | Dimensión conformada | CVEGEO, claves INEGI, área, isla, `MultiPolygon` 6372 + centroide (índices GIST); miembro `-1` = fuera del área |
| `dim_actividad` | Dimensión | Clase SCIAN → subsector → sector, banderas de comercio al por menor y servicios |
| `dim_estrato_personal` | Dimensión | Estrato de personal ocupado → micro / pequeña / mediana / grande |
| `dim_fuente` | Dimensión | Trazabilidad: archivo, edición, SHA-256, URL, grano original |

**Decisiones de diseño:**
- Los establecimientos se guardan a nivel punto, así que cualquier métrica se puede recalcular sin volver a los archivos crudos.
- Los miembros `-1` evitan claves foráneas nulas.
- Las áreas se precalculan con CRS documentado.

Scripts:
- `sql/01_schema.sql`: esquema, claves, índices espaciales y catálogo SCIAN.
- `sql/02_load.sql`: carga y validaciones.
- `sql/03_views.sql`: vistas de KPIs.

Diccionario completo: [`docs/data_dictionary.md`](docs/data_dictionary.md). Instalación de la base: [`docs/setup_postgis.md`](docs/setup_postgis.md).

## 6. KPIs

Todos se calculan en vistas del esquema `dw` (`v_kpi_demografico`, `v_kpi_economico`, `v_actividad_dominante`;
integrados con geometría en `v_kpi_ageb`; totales en `v_kpi_ciudad`).

| # | KPI | Fórmula | Valor del área de estudio |
|---|---|---|---|
| 1 | Total Population | `pobtot` | 921,771 hab |
| 2 | Population Density | `pobtot / area_km2` | 3,884.6 hab/km² |
| 3 | Economically Active Population Rate | `100 · pea / p_12ymas` | 63.08 % |
| 4 | Population by Age Group | `100 · grupo / pobtot` | 0–14: 19.7 % · 15–64: 70.2 % · 65+: 9.9 % |
| 5 | Total Businesses | `count(establecimientos)` | 54,958 |
| 6 | Business Density | `total / area_km2` | 231.6 est/km² |
| 7 | Businesses per 1,000 Residents | `1000 · total / pobtot` | 59.6 |
| 8 | Retail Density | `n(SCIAN 46) / area_km2` | 78.7 est/km² |
| 9 | Service Density | `n(SCIAN 51–56, 61, 62, 71, 72, 81) / area_km2` | 120.5 est/km² |
| 10 | Dominant Economic Activity | sector con más establecimientos (empate → código menor) | Comercio al por menor (46), dominante en 391 de 483 AGEB |
| 11–14 | KPIs de seguridad pública | — | Fuera de alcance (sin datos) |

**Reglas de cálculo:**
- Un denominador 0 se convierte en `NULL`.
- Las AGEB con menos de 100 habitantes se marcan con `poblacion_baja` (16 AGEB).
- Los totales de ciudad se calculan como razón de totales, no como promedio de razones.

## 7. Analítica espacial

`src/spatial_analysis.py` y `notebooks/03_spatial_analysis.ipynb` leen **exclusivamente** `dw.v_kpi_ageb` de PostgreSQL. Generan:
- **Mapas comparativos** por quintiles (demografía, economía, sector dominante).
- **Correlaciones** de Spearman y Pearson (5 pares).
- **Moran global** de 6 indicadores, con 999 permutaciones.
- **LISA** de 2 indicadores.
- **Moran bivariado** de 2 pares.

**Matriz de pesos:**
- Contigüidad **Queen** estandarizada por filas; la AGEB aislada se une a su vecino más cercano.
- Prueba de sensibilidad con **KNN-6**.
- Las AGEB con menos de 100 habitantes se excluyen de los indicadores calculados sobre residentes.

Resultados: [`docs/phase3_results.md`](docs/phase3_results.md) · mapas: `outputs/maps/` · tablas: `outputs/figures/`.
La interpretación está en el reporte técnico (`docs/reporte_tecnico.pdf`).

## 8. Reproducir el proyecto

Requisitos: Python 3.10–3.12, Git y una base PostgreSQL con PostGIS (Supabase o local).

```bash
git clone https://github.com/elianaos25/merida-urban-intelligence.git
cd merida-urban-intelligence
python -m venv .venv
source .venv/Scripts/activate          # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

# 1) Datos crudos oficiales (INEGI) → data/raw/
python -m src.download_data

# 2) Fase 1: evaluación de fuentes y geografía
python -m src.phase1_assessment        # → docs/phase1_assessment_report.md

# 3) Base de datos: crear .env con DATABASE_URL (ver docs/setup_postgis.md)
python -m src.run_sql --check

# 4) Fase 2: ETL completo + validaciones (recrea el esquema dw)
python -m src.etl_pipeline

# 5) Fase 3: analítica espacial desde el DW
python -m src.spatial_analysis

# 6) Reporte técnico PDF (docs/reporte_tecnico.pdf)
python -m src.build_report
```

Tiempo aproximado: descarga 1–3 min, ETL 1–2 min (Supabase), analítica < 1 min.
Los análisis usan una semilla fija (`20261211`), así que los resultados son idénticos en cada ejecución.

## 9. Supuestos, calidad de datos y limitaciones

**Supuestos**
- **Población:** la residente del Censo 2020 representa la población de cada AGEB.
- **Negocios:** el DENUE 11/2026 representa los establecimientos activos.
- **Ubicación:** las coordenadas DENUE se asumen correctas. Su coincidencia de 99.91 % con la AGEB declarada respalda ese supuesto.

**Calidad de datos**
- **Valores suprimidos:** 156 en el censo, hasta 9.7 % en `PDESOCUP` y ≤ 2 % en el resto. Se cargan como `NULL`.
- **AGEB con poca población:** 5 tienen población 0 y 16 tienen menos de 100 habitantes. Sus tasas por residente son inestables y se marcan o excluyen.
- **Fechas:** 6 establecimientos sin fecha de alta válida.

**Limitaciones**
- **Sin capa de seguridad pública.** No hay datos abiertos de delitos con coordenadas para Mérida; SESNSP y el Observatorio Nacional Ciudadano publican solo a nivel municipal. Quedan sin implementar los KPIs 11–14 y los análisis de delitos.
  - Para integrarla: colocar el CSV en `data/raw/seguridad/` y agregar `fact_incidente`, que reutiliza `dim_ageb`.
- **Desfase temporal:** población de 2020 frente a establecimientos de 2026.
- **Población flotante:** las tasas por residente exageran en zonas comerciales. Ejemplo: en el Centro, una AGEB tiene 2,932 establecimientos y solo 211 residentes.
- **MAUP:** los resultados dependen de la zonificación AGEB y de la matriz de vecindad. La sensibilidad se probó con KNN-6.
- **Causalidad:** la asociación espacial no implica causalidad.
- **DENUE:** registra establecimientos fijos; la economía informal móvil queda fuera.

## 10. Estructura del repositorio

```text
merida-urban-intelligence/
├── README.md                  ← este documento
├── requirements.txt           ← entorno Python
├── .env.example               ← plantilla de conexión (el .env real no se versiona)
├── data/
│   ├── raw/                   ← crudos INEGI (solo lectura; no versionados, verificables por SHA-256)
│   └── processed/             ← perfiles de Fase 1 y salidas limpias del ETL
├── notebooks/                 ← 01_phase1_assessment.ipynb · 03_spatial_analysis.ipynb
├── src/
│   ├── sources.yaml           ← rutas, CRS, área de estudio y reglas (fuente única de configuración)
│   ├── config.py · db.py      ← configuración y conexión
│   ├── download_data.py       ← descarga reproducible de INEGI
│   ├── phase1_assessment.py   ← Fase 1: perfilado, CRS, validez, prueba punto-en-polígono
│   ├── etl_pipeline.py        ← Fase 2: RAW → CLEAN → SPATIAL JOIN → DW
│   ├── run_sql.py             ← ejecuta scripts .sql (sustituye a psql)
│   ├── spatial_analysis.py    ← Fase 3: mapas, correlación, Moran, LISA, bivariado
│   └── build_report.py        ← genera el reporte técnico PDF
├── sql/
│   ├── 01_schema.sql          ← esquema dimensional + índices espaciales
│   ├── 02_load.sql            ← staging → DW + validaciones
│   └── 03_views.sql           ← vistas de KPIs
├── docs/
│   ├── data_dictionary.md     ← diccionario de datos y definiciones de KPIs
│   ├── warehouse_model.png    ← diagrama del modelo dimensional (fuente: warehouse_model.dot)
│   ├── reporte_tecnico.pdf    ← reporte técnico (6 páginas)
│   └── …                      ← fuentes, decisión geográfica, setup PostGIS, resultados, CONTRIBUTING
└── outputs/
    ├── maps/                  ← mapas (Fase 1 y 3)
    └── figures/               ← gráficas y tablas de resultados
```

## 11. Colaboración en Git

Proyecto **individual**. El historial muestra el avance fase por fase con commits descriptivos
(`feat`, `docs`, `sql`, `analysis`…), sin cargas masivas al final. Convenciones y plan de commits en
[`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md).
