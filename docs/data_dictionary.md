# Diccionario de datos — Data Warehouse `dw`

PostgreSQL 16 + PostGIS 3 · CRS de todas las geometrías: **EPSG:6372** (Mexico ITRF2008 / LCC) · Áreas calculadas en **EPSG:6371** (UTM 16N).
Diagrama: `docs/warehouse_model.png` (fuente: `docs/warehouse_model.dot`). Esquema: `sql/01_schema.sql`. KPIs: `sql/03_views.sql`.

## Alcance y limitaciones del modelo

- **Unidad de análisis:** AGEB urbana de la localidad Mérida (`310500001****`): 483 AGEB, 921,771 habitantes, 237.3 km².
- **Capa de seguridad pública fuera de alcance.** No se dispuso de un dataset de incidentes delictivos de Mérida con coordenadas: las fuentes públicas (SESNSP, Observatorio Nacional Ciudadano) solo publican datos por municipio, sin desagregación intraurbana. Por eso **no se implementan los KPIs 11–14**: total de incidentes, tasa delictiva, incidentes por tipo y tiempo, e incidentes relativos a la actividad económica.
- **Cómo se extendería:** el modelo admite la capa sin rediseño. Bastaría agregar `fact_incidente` (grano: 1 fila por incidente, con punto, `ageb_key`, tipo de delito y fecha) y las dimensiones `dim_delito` y `dim_tiempo`, que reutilizan la dimensión conformada `dim_ageb`.
- **Desfase temporal:** la población es de 2020 (Censo); los establecimientos son del corte DENUE descargado (ver `data/raw/download_log.csv`).

## Modelo (resumen)

```mermaid
erDiagram
    dim_fuente ||--o{ dim_ageb : origina
    dim_fuente ||--o{ fact_demografia_ageb : origina
    dim_fuente ||--o{ fact_establecimiento : origina
    dim_ageb ||--o| fact_demografia_ageb : "tiene censo"
    dim_ageb ||--o{ fact_establecimiento : contiene
    dim_actividad ||--o{ fact_establecimiento : clasifica
    dim_estrato_personal ||--o{ fact_establecimiento : dimensiona
    ref_sector_scian ||--o{ dim_actividad : agrupa
```

| Tabla | Tipo | Grano | Filas* |
|---|---|---|---|
| `fact_demografia_ageb` | Hechos (foto fija) | 1 fila por AGEB urbana, Censo 2020 | 483 |
| `fact_establecimiento` | Hechos (transacción) | 1 fila por establecimiento DENUE en el municipio de Mérida | 56,948 (54,958 dentro del área de estudio) |
| `dim_ageb` | Dimensión conformada | 1 fila por AGEB urbana + miembro `-1` | 484 |
| `dim_actividad` | Dimensión | 1 fila por clase SCIAN (6 dígitos) + miembro `-1` | 747 (746 clases + `-1`) |
| `dim_estrato_personal` | Dimensión | 1 fila por estrato de personal ocupado + miembro `-1` | 8 |
| `dim_fuente` | Dimensión (trazabilidad) | 1 fila por archivo crudo | 3 |
| `ref_sector_scian` | Catálogo estático | 1 fila por sector SCIAN | 21 |
| `etl_carga` | Bitácora | 1 fila por tabla cargada en cada ejecución | 4 por ejecución |
| `etl_validacion` | Control de calidad | 1 fila por chequeo de integridad de la última carga | 14 |

\*Conteos verificados con los datos reales (Censo 2020, MG 2020, DENUE descargado el 2026-12-11).

**Decisiones de diseño**
- **Dos hechos con distinto grano.** No se fuerza todo a una tabla por AGEB. Los establecimientos se guardan a nivel de punto para poder reagrupar por sector, tamaño o AGEB, o recalcular la unión espacial, sin volver a los archivos crudos.
- **Miembros "desconocido" (`-1`).** Evitan claves foráneas nulas. Un establecimiento fuera del área de estudio queda con `ageb_key = -1` en lugar de eliminarse.
- **Valores suprimidos del censo.** Se cargan como `NULL`, nunca como 0. `n_valores_suprimidos` cuenta cuántos tuvo cada AGEB.

---

## `dw.dim_ageb`

| Columna | Tipo | Descripción | Origen / regla |
|---|---|---|---|
| `ageb_key` | integer PK | Clave sustituta. `-1` = fuera del área de estudio | Generada en ETL |
| `cvegeo` | char(13) UQ | Clave geoestadística INEGI (EE+MMM+LLLL+AAAA) | `31a.shp → CVEGEO` |
| `cve_ent`, `cve_mun`, `cve_loc`, `cve_ageb` | char | Componentes de la clave (con ceros a la izquierda) | `31a.shp`; `CHECK` de concatenación |
| `nom_mun`, `nom_loc` | text | Nombre de municipio y localidad | Censo (`NOM_MUN`, `NOM_LOC`) |
| `area_km2` | numeric | Área del polígono en km² | `ST_Area` en EPSG:6371 |
| `es_isla` | boolean | AGEB sin vecinos que compartan frontera (afecta pesos espaciales) | Fase 1: 1 isla (`3105000017039`) |
| `en_area_estudio` | boolean | Pertenece a la localidad 0001 | Regla de alcance (`sources.yaml`) |
| `fuente_key` | smallint FK | Archivo de origen | `dim_fuente` |
| `geom` | MultiPolygon 6372 | Polígono AGEB (índice GIST) | `31a.shp`, `ST_Multi` |
| `centroide` | Point 6372 | Punto interior (`ST_PointOnSurface`) para mapas y distancias | Derivado |

## `dw.dim_actividad` y `dw.ref_sector_scian`

| Columna | Tipo | Descripción | Origen / regla |
|---|---|---|---|
| `actividad_key` | integer PK | Clave sustituta (`-1` = no determinada) | ETL |
| `codigo_act` | char(6) UQ | Clase SCIAN 2018 | DENUE `CODIGO_ACT` |
| `nombre_act` | text | Descripción de la clase | DENUE `NOMBRE_ACT` |
| `subsector` | char(3) | Primeros 3 dígitos | Derivado |
| `sector` | text FK | Sector SCIAN (2 dígitos; `31-33` y `48-49` agrupados) | Derivado → `ref_sector_scian` |
| `nombre_sector` | text | Nombre oficial del sector | `ref_sector_scian` |
| `es_comercio_menor` | boolean | Sector 46 → KPI 8 | `ref_sector_scian.grupo_kpi` |
| `es_servicio` | boolean | Sectores 51–56, 61, 62, 71, 72, 81 → KPI 9 (excluye 93, gobierno) | `ref_sector_scian.grupo_kpi` |

## `dw.dim_estrato_personal`

| Columna | Tipo | Descripción |
|---|---|---|
| `estrato_key` | smallint PK | `-1` = no especificado |
| `per_ocu` | text UQ | Texto original DENUE, p. ej. `"0 a 5 personas"` |
| `orden` | smallint | Orden del estrato (1 = más pequeño) |
| `personas_min`, `personas_max` | integer | Límites del estrato (`max` nulo = sin tope) |
| `tamano` | text | `micro` (0–10), `pequeña` (11–50), `mediana` (51–100), `grande` (101+). Aproxima, solo por número de personas, la estratificación de la Secretaría de Economía para servicios |

## `dw.dim_fuente`

| Columna | Tipo | Descripción |
|---|---|---|
| `fuente_key` | smallint PK | 1 = Marco Geoestadístico 2020, 2 = Censo 2020, 3 = DENUE |
| `capa` | text | `geografica`, `demografica`, `economica` (`seguridad` reservado) |
| `nombre`, `institucion`, `edicion`, `url` | text | Identificación de la fuente |
| `archivo` | text | Ruta relativa dentro de `data/raw/` |
| `sha256` | char(64) | Huella del archivo crudo (igual a `raw_manifest.csv`) |
| `grano_original` | text | Grano del archivo antes de transformar |

## `dw.fact_demografia_ageb` — grano: AGEB urbana

Origen: fila de total por AGEB del CSV del Censo 2020 (`MZA = 000`). Todas las medidas son **aditivas**, salvo `prom_ocup` y `graproes`, que son promedios y no deben sumarse.

| Columna | Descripción (INEGI) | Uso |
|---|---|---|
| `ageb_key` | PK y FK a `dim_ageb` | — |
| `pobtot` | Población total | KPI 1, 2, 7 |
| `pobfem`, `pobmas` | Población femenina / masculina | Descriptivo |
| `p_12ymas` | Población de 12 años y más | Denominador KPI 3 |
| `pea` | Población económicamente activa (12+) | Numerador KPI 3 |
| `pe_inac`, `pocupada`, `pdesocup` | No activa, ocupada, desocupada | Descriptivo |
| `pob0_14`, `pob15_64`, `pob65_mas` | Grandes grupos de edad | KPI 4 |
| `p_0a2`, `p_3a5`, `p_6a11`, `p_12a14`, `p_15a17`, `p_18a24`, `p_60ymas` | Grupos de edad específicos | KPI 4 |
| `vivtot`, `tvivhab`, `vivpar_hab` | Viviendas totales, habitadas, particulares habitadas | Descriptivo |
| `prom_ocup` | Promedio de ocupantes por vivienda | Adicional |
| `graproes` | Grado promedio de escolaridad | Adicional |
| `n_valores_suprimidos` | Cantidad de variables con `*` o `N/D` en la AGEB | Calidad |

## `dw.fact_establecimiento` — grano: establecimiento

| Columna | Tipo | Descripción / regla |
|---|---|---|
| `establecimiento_id` | bigint PK | ID DENUE (dimensión degenerada) |
| `ageb_key` | FK | AGEB asignada por unión espacial (`-1` si cae fuera del área de estudio) |
| `actividad_key`, `estrato_key`, `fuente_key` | FK | Dimensiones |
| `clee`, `nom_estab` | text | Identificación del establecimiento |
| `cvegeo_declarado` | char(13) | AGEB declarada por DENUE (`CVE_ENT+CVE_MUN+CVE_LOC+CVE_AGEB`). Validación cruzada: coincide en 99.9 % |
| `metodo_asignacion` | text | `dentro` · `frontera_cvegeo_menor` (punto sobre un límite) · `fuera_area_estudio` |
| `fecha_alta` | date | Mes de alta en DENUE (día 1) |
| `n_establecimientos` | smallint | Medida aditiva, siempre 1 |
| `geom` | Point 6372 | Ubicación (índice GIST) |

---

## KPIs (definición, fórmula y origen)

| # | KPI | Fórmula | Unidad | Vista → columna |
|---|---|---|---|---|
| 1 | Total Population | `pobtot` | habitantes | `v_kpi_demografico.poblacion_total` |
| 2 | Population Density | `pobtot / area_km2` | hab/km² | `…densidad_poblacion_km2` |
| 3 | Economically Active Population Rate | `100 · pea / p_12ymas` | % | `…tasa_pea_pct` |
| 4 | Population by Age Group | conteos y `100 · grupo / pobtot` (0–14, 15–64, 65+, 18–24, 60+) | hab, % | `…pct_0_14`, `pct_15_64`, `pct_65_mas`… |
| 5 | Total Businesses | `count(*)` de establecimientos en la AGEB | establecimientos | `v_kpi_economico.total_establecimientos` |
| 6 | Business Density | `total / area_km2` | est./km² | `…densidad_establecimientos_km2` |
| 7 | Businesses per 1,000 Residents | `1000 · total / pobtot` | est./1,000 hab | `…establecimientos_por_1000_hab` |
| 8 | Retail Density | `n(sector 46) / area_km2` | est./km² | `…densidad_comercio_menor_km2` |
| 9 | Service Density | `n(sectores 51–56, 61, 62, 71, 72, 81) / area_km2` | est./km² | `…densidad_servicios_km2` |
| 10 | Dominant Economic Activity | Sector SCIAN con más establecimientos (empate → código menor, marcado) | sector, % | `v_actividad_dominante` |
| 11–14 | KPIs de seguridad | — | — | **Fuera de alcance** (sin datos georreferenciados) |

**Reglas de cálculo**
- **Denominador 0 o nulo:** el resultado es `NULL`; no se imputa.
- **Tasas por residentes con poca población:** si `pobtot < 100`, `poblacion_baja = true` (16 AGEB). Esas tasas son inestables y conviene excluirlas o marcarlas en mapas y correlaciones.
- **KPIs de toda la ciudad** (`v_kpi_ciudad`): se calculan como razón de totales (Σ numeradores / Σ denominadores), no como promedio de razones por AGEB.
- **Indicadores adicionales** (justificados para el análisis): razón de dependencia, escolaridad promedio, ocupantes por vivienda y % de microempresas.

## Vistas

| Vista | Grano | Uso |
|---|---|---|
| `v_kpi_demografico` | AGEB | KPIs 1–4 |
| `v_establecimientos_sector_ageb` | AGEB × sector | Base del KPI 10 y análisis por sector |
| `v_actividad_dominante` | AGEB | KPI 10 |
| `v_kpi_economico` | AGEB (incluye AGEB sin establecimientos con 0) | KPIs 5–10 |
| `v_kpi_ageb` | AGEB, con geometría | **Única entrada de la Fase 3** (mapas, Moran, LISA) |
| `v_kpi_ciudad` | 1 fila | Resumen del área de estudio |
