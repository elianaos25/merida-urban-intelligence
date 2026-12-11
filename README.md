# Mérida Urban Intelligence — Geospatial Data Warehouse

Data Warehouse geoespacial reproducible (PostgreSQL/PostGIS) que integra datos demográficos (Censo 2020),
económicos (DENUE), cartográficos (Marco Geoestadístico 2020) y de seguridad pública georreferenciada
para la ciudad de Mérida, Yucatán, a nivel **AGEB urbana**.

> README en construcción: la versión completa se redacta en el Paso 5.

## Estado por fase
- [x] **Fase 1 — Datos y geografía:** fuentes, unidad geográfica y prueba de integración espacial
- [ ] Fase 2 — ETL y Data Warehouse PostgreSQL/PostGIS
- [ ] Fase 3 — Analítica espacial

## Inicio rápido (Fase 1)
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# 1) Coloca los archivos crudos según data/raw/README.md
# 2) Ejecuta la evaluación (desde la raíz del repo):
python -m src.phase1_assessment
```
Resultados: `docs/phase1_assessment_report.md`, `data/processed/phase1/*.csv|json`, `outputs/maps/phase1_*.png`.

## Documentación
- `docs/data_sources.md` — inventario, trazabilidad y decisiones de compatibilidad
- `docs/geographic_unit_decision.md` — evaluación y justificación de la AGEB urbana
- `config/sources.yaml` — rutas, CRS, área de estudio y reglas de integración (fuente única de configuración)
- `CONTRIBUTING.md` — flujo de trabajo en Git, reparto por capas, convención de commits y plan de commits por paso
