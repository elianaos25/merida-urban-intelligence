# Mérida Urban Intelligence — Geospatial Data Warehouse

Data Warehouse geoespacial reproducible (PostgreSQL/PostGIS) que integra datos demográficos (Censo 2020),
económicos (DENUE) y cartográficos (Marco Geoestadístico 2020)
para la ciudad de Mérida, Yucatán, a nivel **AGEB urbana**.

> README en construcción: la versión completa se redacta en el Paso 5.
>
> **Alcance:** la capa de seguridad pública queda fuera; no se dispuso de delitos georreferenciados para Mérida. Se implementan 10 de los 14 KPIs; ver `docs/data_dictionary.md`.

## Estado por fase
- [x] **Fase 1 — Datos y geografía:** fuentes, unidad geográfica y prueba de integración espacial
- [x] Fase 2A — Diseño del Data Warehouse: modelo, diagrama, diccionario, `01_schema.sql`, `03_views.sql`
- [x] Fase 2B — ETL y carga a PostgreSQL/PostGIS (`src/etl_pipeline.py`, `sql/02_load.sql`)
- [x] Fase 3 — Analítica espacial (`src/spatial_analysis.py`, `notebooks/03_spatial_analysis.ipynb`)

## Inicio rápido (Fase 1)
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# 1) Coloca los archivos crudos según data/raw/README.md
# 2) Ejecuta la evaluación (desde la raíz del repo):
python -m src.phase1_assessment
```
Resultados: `docs/phase1_assessment_report.md`, `data/processed/phase1/*.csv|json`, `outputs/maps/phase1_*.png`.

## Cargar el Data Warehouse (Fase 2)
```bash
python -m src.run_sql --check      # conexión a PostgreSQL/PostGIS (.env; ver docs/setup_postgis.md)
python -m src.etl_pipeline         # RAW → CLEAN → SPATIAL JOIN → staging → 02_load.sql → 03_views.sql
```
Imprime la bitácora de carga, 14 validaciones de integridad y los KPIs del área de estudio.

## Analítica espacial (Fase 3)
```bash
python -m src.spatial_analysis     # lee SOLO dw.v_kpi_ageb → mapas, correlaciones, Moran, LISA, bivariado
```
Mapas en `outputs/maps/`, tablas y figuras en `outputs/figures/`, resumen en `docs/phase3_results.md`.

## Documentación
- `docs/warehouse_model.png` — modelo dimensional · `docs/data_dictionary.md` — diccionario y definiciones de KPIs
- `docs/setup_postgis.md` — instalación de PostgreSQL + PostGIS en Windows
- `docs/data_sources.md` — inventario, trazabilidad y decisiones de compatibilidad
- `docs/geographic_unit_decision.md` — evaluación y justificación de la AGEB urbana
- `config/sources.yaml` — rutas, CRS, área de estudio y reglas de integración (fuente única de configuración)
- `CONTRIBUTING.md` — flujo de Git (individual), convención y plan de commits por paso
