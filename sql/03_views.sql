-- =============================================================================
-- 03_views.sql — Mérida Urban Intelligence · KPIs calculados desde el DW
-- =============================================================================
-- Todas las vistas leen SOLO tablas del esquema dw (nunca archivos crudos).
-- Unidad: AGEB urbana del área de estudio (dim_ageb.en_area_estudio = true).
--
-- KPIs obligatorios implementados (10 de 14):
--   Demográficos : 1 Total Population · 2 Population Density · 3 EAP Rate · 4 Population by Age Group
--   Económicos   : 5 Total Businesses · 6 Business Density · 7 Businesses per 1,000 Residents
--                  8 Retail Density · 9 Service Density · 10 Dominant Economic Activity
-- KPIs de seguridad (11–14) fuera de alcance: no se dispuso de datos de delitos
-- georreferenciados para Mérida (ver docs/data_dictionary.md).
--
-- Reglas comunes:
--   * Razones con denominador 0 o NULL → NULL (no se imputan).
--   * Tasas por residentes se marcan inestables si pobtot < 100 (flag poblacion_baja).
--   * Totales de ciudad = suma de numeradores / suma de denominadores
--     (NO promedio de razones por AGEB).
--
-- Ejecutar después de cargar los datos:  psql -d merida_dw -f sql/03_views.sql
-- =============================================================================

DROP VIEW IF EXISTS dw.v_kpi_ciudad, dw.v_kpi_ageb, dw.v_kpi_economico, dw.v_actividad_dominante,
                    dw.v_establecimientos_sector_ageb, dw.v_kpi_demografico CASCADE;

-- -----------------------------------------------------------------------------
-- KPIs 1–4 · Demográficos por AGEB
-- -----------------------------------------------------------------------------
CREATE VIEW dw.v_kpi_demografico AS
SELECT
    a.ageb_key,
    a.cvegeo,
    a.area_km2,
    f.pobtot                                                     AS poblacion_total,          -- KPI 1
    round(f.pobtot / NULLIF(a.area_km2, 0), 2)                   AS densidad_poblacion_km2,   -- KPI 2
    f.pea,
    f.p_12ymas,
    round(100.0 * f.pea / NULLIF(f.p_12ymas, 0), 2)              AS tasa_pea_pct,             -- KPI 3 (base: 12 años y más)
    f.pob0_14, f.pob15_64, f.pob65_mas, f.p_18a24, f.p_60ymas,                                -- KPI 4 (conteos)
    round(100.0 * f.pob0_14   / NULLIF(f.pobtot, 0), 2)          AS pct_0_14,                 -- KPI 4 (proporciones)
    round(100.0 * f.pob15_64  / NULLIF(f.pobtot, 0), 2)          AS pct_15_64,
    round(100.0 * f.pob65_mas / NULLIF(f.pobtot, 0), 2)          AS pct_65_mas,
    round(100.0 * f.p_18a24   / NULLIF(f.pobtot, 0), 2)          AS pct_18_24,
    round(100.0 * f.p_60ymas  / NULLIF(f.pobtot, 0), 2)          AS pct_60_mas,
    round(100.0 * (f.pob0_14 + f.pob65_mas) / NULLIF(f.pob15_64, 0), 2) AS razon_dependencia,  -- adicional
    f.graproes                                                   AS escolaridad_promedio,      -- adicional
    f.prom_ocup                                                  AS ocupantes_por_vivienda,    -- adicional
    f.n_valores_suprimidos,
    (f.pobtot < 100)                                             AS poblacion_baja
FROM dw.dim_ageb a
JOIN dw.fact_demografia_ageb f USING (ageb_key)
WHERE a.en_area_estudio;

COMMENT ON VIEW dw.v_kpi_demografico IS 'KPIs 1–4: población total, densidad (hab/km²), tasa PEA (%, base 12+), estructura por edad.';

-- -----------------------------------------------------------------------------
-- Conteo de establecimientos por AGEB y sector (formato largo, base del KPI 10)
-- -----------------------------------------------------------------------------
CREATE VIEW dw.v_establecimientos_sector_ageb AS
SELECT
    e.ageb_key,
    d.sector,
    d.nombre_sector,
    count(*) AS n_establecimientos
FROM dw.fact_establecimiento e
JOIN dw.dim_actividad d USING (actividad_key)
WHERE e.ageb_key <> -1
GROUP BY e.ageb_key, d.sector, d.nombre_sector;

-- -----------------------------------------------------------------------------
-- KPI 10 · Actividad económica dominante (sector SCIAN con más establecimientos)
-- Empates: se elige el código de sector menor (regla determinista) y se marca.
-- -----------------------------------------------------------------------------
CREATE VIEW dw.v_actividad_dominante AS
WITH ranked AS (
    SELECT s.*,
           sum(n_establecimientos) OVER (PARTITION BY ageb_key)               AS total_ageb,
           rank()       OVER (PARTITION BY ageb_key ORDER BY n_establecimientos DESC) AS rk,
           row_number() OVER (PARTITION BY ageb_key ORDER BY n_establecimientos DESC, sector) AS rn
    FROM dw.v_establecimientos_sector_ageb s
)
SELECT
    ageb_key,
    sector                                                  AS sector_dominante,
    nombre_sector                                           AS nombre_sector_dominante,
    n_establecimientos                                      AS n_sector_dominante,
    round(100.0 * n_establecimientos / total_ageb, 2)       AS pct_sector_dominante,
    (SELECT count(*) FROM ranked r2 WHERE r2.ageb_key = ranked.ageb_key AND r2.rk = 1) > 1 AS hay_empate
FROM ranked
WHERE rn = 1;

COMMENT ON VIEW dw.v_actividad_dominante IS 'KPI 10: sector SCIAN más representado por AGEB, con su participación (%).';

-- -----------------------------------------------------------------------------
-- KPIs 5–9 · Económicos por AGEB (incluye AGEB sin establecimientos con 0)
-- -----------------------------------------------------------------------------
CREATE VIEW dw.v_kpi_economico AS
WITH conteos AS (
    SELECT
        e.ageb_key,
        count(*)                                       AS total_establecimientos,
        count(*) FILTER (WHERE d.es_comercio_menor)    AS n_comercio_menor,
        count(*) FILTER (WHERE d.es_servicio)          AS n_servicios,
        count(*) FILTER (WHERE p.tamano = 'micro')     AS n_micro,
        count(*) FILTER (WHERE p.tamano IN ('mediana','grande')) AS n_mediana_grande
    FROM dw.fact_establecimiento e
    JOIN dw.dim_actividad d         USING (actividad_key)
    JOIN dw.dim_estrato_personal p  USING (estrato_key)
    WHERE e.ageb_key <> -1
    GROUP BY e.ageb_key
)
SELECT
    a.ageb_key,
    a.cvegeo,
    a.area_km2,
    COALESCE(c.total_establecimientos, 0)                                   AS total_establecimientos,      -- KPI 5
    round(COALESCE(c.total_establecimientos, 0) / NULLIF(a.area_km2, 0), 2) AS densidad_establecimientos_km2, -- KPI 6
    round(1000.0 * COALESCE(c.total_establecimientos, 0) / NULLIF(f.pobtot, 0), 2)
                                                                            AS establecimientos_por_1000_hab, -- KPI 7
    COALESCE(c.n_comercio_menor, 0)                                         AS n_comercio_menor,
    round(COALESCE(c.n_comercio_menor, 0) / NULLIF(a.area_km2, 0), 2)       AS densidad_comercio_menor_km2,  -- KPI 8
    COALESCE(c.n_servicios, 0)                                              AS n_servicios,
    round(COALESCE(c.n_servicios, 0) / NULLIF(a.area_km2, 0), 2)            AS densidad_servicios_km2,       -- KPI 9
    COALESCE(c.n_micro, 0)                                                  AS n_micro,
    round(100.0 * c.n_micro / NULLIF(c.total_establecimientos, 0), 2)       AS pct_micro,                    -- adicional
    COALESCE(c.n_mediana_grande, 0)                                         AS n_mediana_grande,
    ad.sector_dominante,                                                                                      -- KPI 10
    ad.nombre_sector_dominante,
    ad.pct_sector_dominante,
    ad.hay_empate                                                           AS sector_dominante_empate,
    (f.pobtot < 100)                                                        AS poblacion_baja
FROM dw.dim_ageb a
LEFT JOIN conteos                   c  USING (ageb_key)
LEFT JOIN dw.fact_demografia_ageb   f  USING (ageb_key)
LEFT JOIN dw.v_actividad_dominante  ad USING (ageb_key)
WHERE a.en_area_estudio;

COMMENT ON VIEW dw.v_kpi_economico IS 'KPIs 5–10: establecimientos, densidades (por km²), por 1,000 hab. y sector dominante.';

-- -----------------------------------------------------------------------------
-- Vista integrada por AGEB con geometría — insumo único de la Fase 3 (analítica)
-- -----------------------------------------------------------------------------
CREATE VIEW dw.v_kpi_ageb AS
SELECT
    a.ageb_key, a.cvegeo, a.cve_loc, a.nom_loc, a.area_km2, a.es_isla,
    dm.poblacion_total, dm.densidad_poblacion_km2, dm.tasa_pea_pct,
    dm.pct_0_14, dm.pct_15_64, dm.pct_65_mas, dm.pct_18_24, dm.pct_60_mas,
    dm.razon_dependencia, dm.escolaridad_promedio, dm.ocupantes_por_vivienda,
    ec.total_establecimientos, ec.densidad_establecimientos_km2, ec.establecimientos_por_1000_hab,
    ec.n_comercio_menor, ec.densidad_comercio_menor_km2,
    ec.n_servicios, ec.densidad_servicios_km2, ec.pct_micro,
    ec.sector_dominante, ec.nombre_sector_dominante, ec.pct_sector_dominante,
    dm.poblacion_baja,
    a.geom
FROM dw.dim_ageb a
JOIN dw.v_kpi_demografico dm USING (ageb_key)
JOIN dw.v_kpi_economico   ec USING (ageb_key)
WHERE a.en_area_estudio;

COMMENT ON VIEW dw.v_kpi_ageb IS 'Todos los KPIs por AGEB con geometría (EPSG:6372). Fuente de la analítica espacial.';

-- -----------------------------------------------------------------------------
-- KPIs agregados para toda el área de estudio (razón de totales)
-- -----------------------------------------------------------------------------
CREATE VIEW dw.v_kpi_ciudad AS
SELECT
    count(*)                                                                   AS n_ageb,
    sum(area_km2)                                                              AS area_km2,
    sum(poblacion_total)                                                       AS poblacion_total,
    round(sum(poblacion_total) / sum(area_km2), 2)                             AS densidad_poblacion_km2,
    round(100.0 * sum(pea) / NULLIF(sum(p_12ymas), 0), 2)                      AS tasa_pea_pct,
    round(100.0 * sum(pob0_14)   / NULLIF(sum(poblacion_total), 0), 2)         AS pct_0_14,
    round(100.0 * sum(pob15_64)  / NULLIF(sum(poblacion_total), 0), 2)         AS pct_15_64,
    round(100.0 * sum(pob65_mas) / NULLIF(sum(poblacion_total), 0), 2)         AS pct_65_mas,
    (SELECT sum(total_establecimientos) FROM dw.v_kpi_economico)               AS total_establecimientos,
    round((SELECT sum(total_establecimientos) FROM dw.v_kpi_economico) / sum(area_km2), 2)
                                                                               AS densidad_establecimientos_km2,
    round(1000.0 * (SELECT sum(total_establecimientos) FROM dw.v_kpi_economico) / sum(poblacion_total), 2)
                                                                               AS establecimientos_por_1000_hab,
    round((SELECT sum(n_comercio_menor) FROM dw.v_kpi_economico) / sum(area_km2), 2) AS densidad_comercio_menor_km2,
    round((SELECT sum(n_servicios)      FROM dw.v_kpi_economico) / sum(area_km2), 2) AS densidad_servicios_km2,
    (SELECT sector FROM dw.v_establecimientos_sector_ageb
      GROUP BY sector ORDER BY sum(n_establecimientos) DESC, sector LIMIT 1)    AS sector_dominante
FROM dw.v_kpi_demografico;

COMMENT ON VIEW dw.v_kpi_ciudad IS 'KPIs del área de estudio completa, calculados como razón de totales.';
