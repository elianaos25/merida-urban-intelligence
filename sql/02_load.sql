-- =============================================================================
-- 02_load.sql — Mérida Urban Intelligence · Carga stg → dw y validaciones
-- =============================================================================
-- Requiere: sql/01_schema.sql ejecutado y el esquema stg poblado por
--           src/etl_pipeline.py (datos ya limpios y con la unión espacial resuelta):
--             stg.fuente      1 fila por archivo crudo (con SHA-256)
--             stg.ageb        polígonos AGEB del área de estudio (MultiPolygon 6372)
--             stg.censo_ageb  1 fila por AGEB (medidas numéricas, NULL = suprimido)
--             stg.denue       1 fila por establecimiento (Point 6372, cvegeo_asignado)
--             stg.etl_stats   conteos de la etapa de limpieza
-- Idempotente: vacía las tablas del DW (conserva miembros -1 y catálogos) y recarga.
-- Lo ejecuta el pipeline; manualmente:  python -m src.run_sql sql/02_load.sql
-- =============================================================================

-- ---------------------------------------------------------------- limpieza ---
DELETE FROM dw.fact_establecimiento;
DELETE FROM dw.fact_demografia_ageb;
DELETE FROM dw.dim_ageb             WHERE ageb_key      <> -1;
DELETE FROM dw.dim_actividad        WHERE actividad_key <> -1;
DELETE FROM dw.dim_estrato_personal WHERE estrato_key   <> -1;
DELETE FROM dw.dim_fuente;
DELETE FROM dw.etl_validacion;

-- ------------------------------------------------------------- dim_fuente ---
INSERT INTO dw.dim_fuente (fuente_key, capa, nombre, institucion, edicion, archivo, sha256, url, grano_original)
SELECT fuente_key, capa, nombre, institucion, edicion, archivo, sha256, url, grano_original
FROM stg.fuente;

-- --------------------------------------------------------------- dim_ageb ---
-- Clave sustituta estable: orden por CVEGEO.
INSERT INTO dw.dim_ageb (ageb_key, cvegeo, cve_ent, cve_mun, cve_loc, cve_ageb, nom_mun, nom_loc,
                         area_km2, es_isla, en_area_estudio, fuente_key, geom, centroide)
SELECT row_number() OVER (ORDER BY a.cvegeo)::int,
       a.cvegeo, a.cve_ent, a.cve_mun, a.cve_loc, a.cve_ageb,
       c.nom_mun, c.nom_loc,
       a.area_km2, a.es_isla, true, 1,
       ST_Multi(a.geom)::geometry(MultiPolygon, 6372),
       ST_PointOnSurface(a.geom)::geometry(Point, 6372)
FROM stg.ageb a
LEFT JOIN stg.censo_ageb c USING (cvegeo);

-- --------------------------------------------------- dim_estrato_personal ---
INSERT INTO dw.dim_estrato_personal (estrato_key, per_ocu, orden, personas_min, personas_max, tamano) VALUES
  (1, '0 a 5 personas',     1,   0,    5, 'micro'),
  (2, '6 a 10 personas',    2,   6,   10, 'micro'),
  (3, '11 a 30 personas',   3,  11,   30, 'pequeña'),
  (4, '31 a 50 personas',   4,  31,   50, 'pequeña'),
  (5, '51 a 100 personas',  5,  51,  100, 'mediana'),
  (6, '101 a 250 personas', 6, 101,  250, 'grande'),
  (7, '251 y más personas', 7, 251, NULL, 'grande');

-- ---------------------------------------------------------- dim_actividad ---
-- Jerarquía SCIAN: clase (6) → subsector (3) → sector (2; 31-33 y 48-49 agrupados).
INSERT INTO dw.dim_actividad (actividad_key, codigo_act, nombre_act, subsector, sector,
                              nombre_sector, es_comercio_menor, es_servicio)
WITH clases AS (
    SELECT codigo_act, max(nombre_act) AS nombre_act
    FROM stg.denue
    WHERE codigo_act <> '000000'
    GROUP BY codigo_act
), con_sector AS (
    SELECT codigo_act, nombre_act, left(codigo_act, 3) AS subsector,
           CASE WHEN left(codigo_act, 2) IN ('31','32','33') THEN '31-33'
                WHEN left(codigo_act, 2) IN ('48','49')      THEN '48-49'
                ELSE left(codigo_act, 2) END AS sector
    FROM clases
)
SELECT row_number() OVER (ORDER BY cs.codigo_act)::int,
       cs.codigo_act, cs.nombre_act, cs.subsector, COALESCE(r.sector, 'ND'),
       COALESCE(r.nombre_sector, 'No determinado'),
       COALESCE(r.grupo_kpi = 'comercio_menor', false),
       COALESCE(r.grupo_kpi = 'servicios', false)
FROM con_sector cs
LEFT JOIN dw.ref_sector_scian r ON r.sector = cs.sector;

-- --------------------------------------------------- fact_demografia_ageb ---
INSERT INTO dw.fact_demografia_ageb (
    ageb_key, fuente_key, pobtot, pobfem, pobmas, p_0a2, p_3a5, p_6a11, p_12a14, p_15a17, p_18a24,
    p_60ymas, pob0_14, pob15_64, pob65_mas, p_12ymas, pea, pe_inac, pocupada, pdesocup,
    vivtot, tvivhab, vivpar_hab, prom_ocup, graproes, n_valores_suprimidos)
SELECT a.ageb_key, 2, c.pobtot, c.pobfem, c.pobmas, c.p_0a2, c.p_3a5, c.p_6a11, c.p_12a14, c.p_15a17,
       c.p_18a24, c.p_60ymas, c.pob0_14, c.pob15_64, c.pob65_mas, c.p_12ymas, c.pea, c.pe_inac,
       c.pocupada, c.pdesocup, c.vivtot, c.tvivhab, c.vivpar_hab, c.prom_ocup, c.graproes,
       c.n_valores_suprimidos
FROM stg.censo_ageb c
JOIN dw.dim_ageb a USING (cvegeo);

-- --------------------------------------------------- fact_establecimiento ---
INSERT INTO dw.fact_establecimiento (
    establecimiento_id, ageb_key, actividad_key, estrato_key, fuente_key, clee, nom_estab,
    cvegeo_declarado, metodo_asignacion, fecha_alta, geom)
SELECT d.establecimiento_id,
       COALESCE(a.ageb_key, -1),
       COALESCE(act.actividad_key, -1),
       COALESCE(e.estrato_key, -1),
       3, d.clee, d.nom_estab, d.cvegeo_declarado, d.metodo_asignacion,
       d.fecha_alta::date,
       d.geom::geometry(Point, 6372)
FROM stg.denue d
LEFT JOIN dw.dim_ageb a               ON a.cvegeo = d.cvegeo_asignado
LEFT JOIN dw.dim_actividad act        ON act.codigo_act = d.codigo_act
LEFT JOIN dw.dim_estrato_personal e   ON e.per_ocu = d.per_ocu;

-- ------------------------------------------------------------- bitácora ---
INSERT INTO dw.etl_carga (tabla, filas_origen, filas_cargadas, filas_descartadas, nota)
SELECT 'dim_ageb', (SELECT count(*) FROM stg.ageb), count(*), 0, 'AGEB urbanas del área de estudio'
FROM dw.dim_ageb WHERE ageb_key > 0
UNION ALL
SELECT 'fact_demografia_ageb', (SELECT valor FROM stg.etl_stats WHERE clave = 'censo_filas_archivo'), count(*),
       NULL, 'Cambio de grano: manzana/AGEB/localidad → solo filas de total por AGEB'
FROM dw.fact_demografia_ageb
UNION ALL
SELECT 'fact_establecimiento', (SELECT valor FROM stg.etl_stats WHERE clave = 'denue_filas_municipio'), count(*),
       (SELECT sum(valor) FROM stg.etl_stats WHERE clave IN ('denue_descartados_coordenadas','denue_duplicados_id')),
       'Municipio de Mérida; ageb_key = -1 fuera del área de estudio'
FROM dw.fact_establecimiento
UNION ALL
SELECT 'dim_actividad', NULL, count(*), NULL, 'Clases SCIAN presentes en DENUE' FROM dw.dim_actividad WHERE actividad_key > 0;

-- ----------------------------------------------------------- validaciones ---
INSERT INTO dw.etl_validacion (orden, chequeo, esperado, obtenido, ok)
WITH v AS (
    SELECT 1 AS orden, 'Filas dim_ageb = polígonos en staging' AS chequeo,
           (SELECT count(*) FROM stg.ageb)::text AS esperado,
           (SELECT count(*) FROM dw.dim_ageb WHERE ageb_key > 0)::text AS obtenido
    UNION ALL
    SELECT 2, 'Filas fact_demografia_ageb = AGEB censales en staging',
           (SELECT count(*) FROM stg.censo_ageb)::text, (SELECT count(*) FROM dw.fact_demografia_ageb)::text
    UNION ALL
    SELECT 3, 'Filas fact_establecimiento = establecimientos limpios',
           (SELECT count(*) FROM stg.denue)::text, (SELECT count(*) FROM dw.fact_establecimiento)::text
    UNION ALL
    SELECT 4, 'AGEB del área de estudio sin fila censal', '0',
           (SELECT count(*) FROM dw.dim_ageb a WHERE ageb_key > 0
              AND NOT EXISTS (SELECT 1 FROM dw.fact_demografia_ageb f WHERE f.ageb_key = a.ageb_key))::text
    UNION ALL
    SELECT 5, 'AGEB censales sin polígono (perdidas en el join)', '0',
           (SELECT count(*) FROM stg.censo_ageb c WHERE NOT EXISTS (SELECT 1 FROM dw.dim_ageb a WHERE a.cvegeo = c.cvegeo))::text
    UNION ALL
    SELECT 6, 'Población total DW = staging',
           (SELECT sum(pobtot) FROM stg.censo_ageb)::text, (SELECT sum(pobtot) FROM dw.fact_demografia_ageb)::text
    UNION ALL
    SELECT 7, 'Geometrías inválidas en dim_ageb', '0',
           (SELECT count(*) FROM dw.dim_ageb WHERE ageb_key > 0 AND NOT ST_IsValid(geom))::text
    UNION ALL
    SELECT 8, 'Geometrías con SRID distinto de 6372', '0',
           ((SELECT count(*) FROM dw.dim_ageb WHERE ageb_key > 0 AND ST_SRID(geom) <> 6372)
          + (SELECT count(*) FROM dw.fact_establecimiento WHERE ST_SRID(geom) <> 6372))::text
    UNION ALL
    SELECT 9, 'Establecimientos asignados que PostGIS NO ubica en su AGEB (recheck ST_Intersects)', '0',
           (SELECT count(*) FROM dw.fact_establecimiento f JOIN dw.dim_ageb a USING (ageb_key)
             WHERE f.ageb_key > 0 AND NOT ST_Intersects(f.geom, a.geom))::text
    UNION ALL
    SELECT 10, 'Establecimientos "fuera" que sí caen en alguna AGEB (recheck PostGIS)', '0',
           (SELECT count(*) FROM dw.fact_establecimiento f WHERE f.ageb_key = -1
              AND EXISTS (SELECT 1 FROM dw.dim_ageb a WHERE a.ageb_key > 0 AND ST_Intersects(f.geom, a.geom)))::text
    UNION ALL
    SELECT 11, 'Establecimientos con actividad no determinada (actividad_key = -1)', '0',
           (SELECT count(*) FROM dw.fact_establecimiento WHERE actividad_key = -1)::text
    UNION ALL
    SELECT 12, 'Establecimientos con estrato no reconocido (estrato_key = -1)', '0',
           (SELECT count(*) FROM dw.fact_establecimiento WHERE estrato_key = -1)::text
    UNION ALL
    SELECT 13, 'CVEGEO duplicados en dim_ageb', '0',
           (SELECT count(*) - count(DISTINCT cvegeo) FROM dw.dim_ageb)::text
)
SELECT orden, chequeo, esperado, obtenido, esperado = obtenido FROM v
UNION ALL
SELECT 14, 'Coincidencia AGEB espacial vs AGEB declarada por DENUE (%)', '>= 95',
       round(100.0 * count(*) FILTER (WHERE f.cvegeo_declarado = a.cvegeo) / NULLIF(count(*), 0), 2)::text,
       100.0 * count(*) FILTER (WHERE f.cvegeo_declarado = a.cvegeo) / NULLIF(count(*), 0) >= 95
FROM dw.fact_establecimiento f JOIN dw.dim_ageb a USING (ageb_key) WHERE f.ageb_key > 0;

-- Estadísticas para el planificador tras la carga masiva
ANALYZE dw.dim_ageb;
ANALYZE dw.fact_establecimiento;
ANALYZE dw.fact_demografia_ageb;
