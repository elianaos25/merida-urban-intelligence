-- =============================================================================
-- 01_schema.sql — Mérida Urban Intelligence · Data Warehouse dimensional (PostGIS)
-- =============================================================================
-- Modelo en estrella con dos tablas de hechos que comparten la dimensión
-- geográfica (dimensión conformada dim_ageb):
--
--   fact_demografia_ageb   grano: 1 fila por AGEB urbana (Censo 2020, foto fija)
--   fact_establecimiento   grano: 1 fila por establecimiento DENUE (punto)
--
-- Dimensiones: dim_ageb (geometría), dim_actividad (SCIAN 6 díg. → sector),
--              dim_estrato_personal (tamaño), dim_fuente (trazabilidad).
--
-- CRS: EPSG:6372 (Mexico ITRF2008 / LCC, nativo del Marco Geoestadístico).
--      Las áreas se precalculan en EPSG:6371 (UTM 16N) durante el ETL.
--
-- Alcance: la capa de seguridad pública (incidentes georreferenciados) NO se
-- implementa porque no se dispuso de un dataset de delitos de Mérida con
-- coordenadas. Ver docs/data_dictionary.md → "Alcance y limitaciones".
--
-- Ejecutar:  psql -d merida_dw -f sql/01_schema.sql      (idempotente: recrea el esquema)
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS postgis;

DROP SCHEMA IF EXISTS dw CASCADE;
CREATE SCHEMA dw;
COMMENT ON SCHEMA dw IS 'Mérida Urban Intelligence — Data Warehouse dimensional (AGEB urbana, Censo 2020 + DENUE)';

-- -----------------------------------------------------------------------------
-- dim_fuente — trazabilidad de cada fila hacia el archivo crudo que la originó
-- -----------------------------------------------------------------------------
CREATE TABLE dw.dim_fuente (
    fuente_key      smallint     PRIMARY KEY,
    capa            text         NOT NULL CHECK (capa IN ('demografica','economica','geografica','seguridad')),
    nombre          text         NOT NULL,
    institucion     text         NOT NULL,
    edicion         text,                         -- p. ej. 'CPV 2020', 'MG 2020', 'DENUE 11/2025'
    archivo         text         NOT NULL,        -- ruta relativa dentro de data/raw/
    sha256          char(64),                     -- huella del archivo crudo (raw_manifest.csv)
    url             text,
    grano_original  text         NOT NULL,
    fecha_carga     timestamptz  NOT NULL DEFAULT now()
);

-- -----------------------------------------------------------------------------
-- dim_ageb — dimensión geográfica conformada (1 fila por AGEB urbana)
-- -----------------------------------------------------------------------------
CREATE TABLE dw.dim_ageb (
    ageb_key        integer      PRIMARY KEY,     -- clave sustituta; -1 = "fuera del área de estudio"
    cvegeo          char(13)     NOT NULL UNIQUE, -- EE MMM LLLL AAAA (clave natural INEGI)
    cve_ent         char(2)      NOT NULL,
    cve_mun         char(3)      NOT NULL,
    cve_loc         char(4)      NOT NULL,
    cve_ageb        char(4)      NOT NULL,
    nom_mun         text,
    nom_loc         text,
    area_km2        numeric(12,6),                -- calculada en EPSG:6371
    es_isla         boolean      NOT NULL DEFAULT false,  -- sin vecinos que compartan frontera
    en_area_estudio boolean      NOT NULL DEFAULT true,
    fuente_key      smallint     REFERENCES dw.dim_fuente (fuente_key),
    geom            geometry(MultiPolygon, 6372),
    centroide       geometry(Point, 6372),
    CONSTRAINT ck_cvegeo CHECK (cvegeo = cve_ent || cve_mun || cve_loc || cve_ageb),
    CONSTRAINT ck_geom_miembro CHECK ((ageb_key = -1) = (geom IS NULL))
);
CREATE INDEX ix_dim_ageb_geom      ON dw.dim_ageb USING gist (geom);
CREATE INDEX ix_dim_ageb_centroide ON dw.dim_ageb USING gist (centroide);
COMMENT ON TABLE dw.dim_ageb IS 'AGEB urbanas (Marco Geoestadístico 2020). Miembro -1 agrupa puntos fuera del área de estudio.';

-- -----------------------------------------------------------------------------
-- dim_actividad — clase SCIAN (6 dígitos) con su jerarquía y banderas de KPI
-- -----------------------------------------------------------------------------
CREATE TABLE dw.ref_sector_scian (                -- catálogo estático de sectores SCIAN
    sector          text         PRIMARY KEY,     -- '46', '31-33', '48-49'
    nombre_sector   text         NOT NULL,
    grupo_kpi       text         NOT NULL CHECK (grupo_kpi IN ('comercio_menor','servicios','otros'))
);

CREATE TABLE dw.dim_actividad (
    actividad_key   integer      PRIMARY KEY,     -- -1 = desconocida
    codigo_act      char(6)      NOT NULL UNIQUE, -- clase SCIAN
    nombre_act      text         NOT NULL,
    subsector       char(3)      NOT NULL,
    sector          text         NOT NULL REFERENCES dw.ref_sector_scian (sector),
    nombre_sector   text         NOT NULL,
    es_comercio_menor boolean    NOT NULL,        -- KPI Retail Density
    es_servicio     boolean      NOT NULL         -- KPI Service Density
);
CREATE INDEX ix_dim_actividad_sector ON dw.dim_actividad (sector);

-- -----------------------------------------------------------------------------
-- dim_estrato_personal — tamaño del establecimiento según personal ocupado
-- -----------------------------------------------------------------------------
CREATE TABLE dw.dim_estrato_personal (
    estrato_key     smallint     PRIMARY KEY,     -- -1 = no especificado
    per_ocu         text         NOT NULL UNIQUE, -- texto original DENUE
    orden           smallint     NOT NULL,
    personas_min    integer,
    personas_max    integer,                      -- NULL = sin tope
    tamano          text         NOT NULL CHECK (tamano IN ('micro','pequeña','mediana','grande','no especificado'))
);

-- -----------------------------------------------------------------------------
-- fact_demografia_ageb — grano: 1 fila por AGEB urbana (Censo 2020)
-- Medidas aditivas (conteos) salvo prom_ocup y graproes (promedios: NO sumar).
-- NULL = valor suprimido por INEGI ('*') o no disponible ('N/D').
-- -----------------------------------------------------------------------------
CREATE TABLE dw.fact_demografia_ageb (
    ageb_key        integer      PRIMARY KEY REFERENCES dw.dim_ageb (ageb_key),
    fuente_key      smallint     NOT NULL REFERENCES dw.dim_fuente (fuente_key),
    pobtot          integer      NOT NULL CHECK (pobtot >= 0),
    pobfem          integer,
    pobmas          integer,
    p_0a2           integer,
    p_3a5           integer,
    p_6a11          integer,
    p_12a14         integer,
    p_15a17         integer,
    p_18a24         integer,
    p_60ymas        integer,
    pob0_14         integer,
    pob15_64        integer,
    pob65_mas       integer,
    p_12ymas        integer,
    pea             integer,
    pe_inac         integer,
    pocupada        integer,
    pdesocup        integer,
    vivtot          integer,
    tvivhab         integer,
    vivpar_hab      integer,
    prom_ocup       numeric(6,2),                 -- promedio: semiaditivo
    graproes        numeric(6,2),                 -- promedio: semiaditivo
    n_valores_suprimidos smallint NOT NULL DEFAULT 0
);

-- -----------------------------------------------------------------------------
-- fact_establecimiento — grano: 1 fila por establecimiento DENUE en el municipio
-- Medida: conteo (cada fila = 1 establecimiento). La geometría se conserva para
-- poder recalcular la asignación espacial sin volver a los archivos crudos.
-- -----------------------------------------------------------------------------
CREATE TABLE dw.fact_establecimiento (
    establecimiento_id bigint     PRIMARY KEY,    -- ID DENUE (clave natural, dimensión degenerada)
    ageb_key        integer      NOT NULL REFERENCES dw.dim_ageb (ageb_key),
    actividad_key   integer      NOT NULL REFERENCES dw.dim_actividad (actividad_key),
    estrato_key     smallint     NOT NULL REFERENCES dw.dim_estrato_personal (estrato_key),
    fuente_key      smallint     NOT NULL REFERENCES dw.dim_fuente (fuente_key),
    clee            text,                         -- clave única del establecimiento (DENUE)
    nom_estab       text,
    cvegeo_declarado char(13),                    -- AGEB declarada por DENUE (validación cruzada)
    metodo_asignacion text       NOT NULL CHECK (metodo_asignacion IN
                                   ('dentro','frontera_cvegeo_menor','fuera_area_estudio')),
    fecha_alta      date,                         -- primer día del mes de alta en DENUE
    n_establecimientos smallint  NOT NULL DEFAULT 1 CHECK (n_establecimientos = 1),
    geom            geometry(Point, 6372) NOT NULL
);
CREATE INDEX ix_fact_estab_geom      ON dw.fact_establecimiento USING gist (geom);
CREATE INDEX ix_fact_estab_ageb      ON dw.fact_establecimiento (ageb_key);
CREATE INDEX ix_fact_estab_actividad ON dw.fact_establecimiento (actividad_key);
CREATE INDEX ix_fact_estab_estrato   ON dw.fact_establecimiento (estrato_key);

-- -----------------------------------------------------------------------------
-- etl_carga — bitácora de ejecuciones del pipeline (conteos de entrada/salida)
-- -----------------------------------------------------------------------------
CREATE TABLE dw.etl_carga (
    carga_id        serial       PRIMARY KEY,
    tabla           text         NOT NULL,
    filas_origen    integer,
    filas_cargadas  integer      NOT NULL,
    filas_descartadas integer,
    nota            text,
    ejecutado_en    timestamptz  NOT NULL DEFAULT now()
);

-- -----------------------------------------------------------------------------
-- etl_validacion — resultado de los chequeos de integridad de la última carga
-- -----------------------------------------------------------------------------
CREATE TABLE dw.etl_validacion (
    orden           smallint     PRIMARY KEY,
    chequeo         text         NOT NULL,
    esperado        text         NOT NULL,
    obtenido        text         NOT NULL,
    ok              boolean      NOT NULL,
    ejecutado_en    timestamptz  NOT NULL DEFAULT now()
);

-- -----------------------------------------------------------------------------
-- Catálogo estático: sectores SCIAN 2018 y su grupo para KPIs
--   comercio_menor = 46 ; servicios = 51–56, 61, 62, 71, 72, 81 ;
--   93 (gobierno) y sectores productivos = otros
-- -----------------------------------------------------------------------------
INSERT INTO dw.ref_sector_scian (sector, nombre_sector, grupo_kpi) VALUES
  ('11',    'Agricultura, cría y explotación de animales, aprovechamiento forestal, pesca y caza', 'otros'),
  ('21',    'Minería', 'otros'),
  ('22',    'Generación, transmisión, distribución y comercialización de energía eléctrica, suministro de agua y de gas', 'otros'),
  ('23',    'Construcción', 'otros'),
  ('31-33', 'Industrias manufactureras', 'otros'),
  ('43',    'Comercio al por mayor', 'otros'),
  ('46',    'Comercio al por menor', 'comercio_menor'),
  ('48-49', 'Transportes, correos y almacenamiento', 'otros'),
  ('51',    'Información en medios masivos', 'servicios'),
  ('52',    'Servicios financieros y de seguros', 'servicios'),
  ('53',    'Servicios inmobiliarios y de alquiler de bienes muebles e intangibles', 'servicios'),
  ('54',    'Servicios profesionales, científicos y técnicos', 'servicios'),
  ('55',    'Corporativos', 'servicios'),
  ('56',    'Servicios de apoyo a los negocios y manejo de residuos, y servicios de remediación', 'servicios'),
  ('61',    'Servicios educativos', 'servicios'),
  ('62',    'Servicios de salud y de asistencia social', 'servicios'),
  ('71',    'Servicios de esparcimiento culturales y deportivos, y otros servicios recreativos', 'servicios'),
  ('72',    'Servicios de alojamiento temporal y de preparación de alimentos y bebidas', 'servicios'),
  ('81',    'Otros servicios excepto actividades gubernamentales', 'servicios'),
  ('93',    'Actividades legislativas, gubernamentales, de impartición de justicia y de organismos internacionales y extraterritoriales', 'otros'),
  ('ND',    'No determinado', 'otros');

-- Miembros "desconocido" (evitan claves foráneas nulas en los hechos)
INSERT INTO dw.dim_actividad VALUES (-1, '000000', 'No determinada', '000', 'ND', 'No determinado', false, false);
INSERT INTO dw.dim_estrato_personal VALUES (-1, 'No especificado', 99, NULL, NULL, 'no especificado');
INSERT INTO dw.dim_ageb (ageb_key, cvegeo, cve_ent, cve_mun, cve_loc, cve_ageb, nom_mun, nom_loc, en_area_estudio)
VALUES (-1, '0000000000000', '00', '000', '0000', '0000', 'Fuera del área de estudio', 'Fuera del área de estudio', false);
