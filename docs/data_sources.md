# Estrategia de fuentes de datos y trazabilidad

## Principios

1. **`data/raw/` es inmutable.** Los archivos se guardan tal como se descargaron (incluido el ZIP original si se desea). Ningún script escribe ahí.
2. **Cada archivo crudo tiene huella digital.** `src/phase1_assessment.py` genera `data/processed/phase1/raw_manifest.csv` con ruta, tamaño, fecha y **SHA-256**. Ese manifiesto sí se versiona: así cualquier persona puede comprobar que trabaja con los mismos insumos aunque los archivos pesados no estén en Git.
3. **La metadata vive en un solo lugar:** `config/sources.yaml` (institución, URL, grano original, columnas, reglas). El README final la resumirá.
4. **Fecha de descarga y versión.** Al descargar, registrar en la tabla de abajo la fecha y la edición (p. ej., *DENUE 05/2025*). DENUE y el dataset de delitos cambian con el tiempo; el Censo y el Marco Geoestadístico 2020 no.

## Inventario de fuentes

| Capa | Fuente oficial | Archivo esperado en `data/raw/` | Grano original | Llave geográfica | Variables clave |
|---|---|---|---|---|---|
| Demográfica | INEGI, Censo de Población y Vivienda 2020, *Principales resultados por AGEB y manzana urbana*, Yucatán | `inegi_censo2020/RESAGEBURB_31CSV20.csv` | Manzana urbana, con filas de totales por AGEB / localidad / municipio | `ENTIDAD`+`MUN`+`LOC`+`AGEB` (+`MZA`) | `POBTOT`, `POBFEM`, `POBMAS`, `P_12YMAS`, `PEA`, `PE_INAC`, `POCUPADA`, `POB0_14`, `POB15_64`, `POB65_MAS`, `P_18A24`, `P_60YMAS`, `VIVTOT`, `TVIVHAB`, `VIVPAR_HAB`, `PROM_OCUP`, `GRAPROES` |
| Geográfica | INEGI, Marco Geoestadístico 2020 (versión del Censo 2020), Yucatán | `inegi_marco_geo2020/**/31a.shp` (AGEB urbanas); opcional `31mun.shp` | Polígono AGEB urbana | `CVEGEO` (13 car.) | `CVE_ENT`, `CVE_MUN`, `CVE_LOC`, `CVE_AGEB`, geometría |
| Económica | INEGI, DENUE, Yucatán (descarga masiva CSV) | `inegi_denue/**/denue_inegi_31_.csv` | Establecimiento (punto) | `latitud`/`longitud`; además `cve_ent`, `cve_mun`, `cve_loc`, `ageb`, `manzana` declarados | `id`, `codigo_act` (SCIAN 6 díg.), `nombre_act`, `per_ocu` (estrato de personal), `fecha_alta` |
| Seguridad | **Fuera de alcance**: no se dispuso de un dataset de incidentes de Mérida con coordenadas | (`seguridad/<archivo>.csv` si se obtiene) | Incidente (punto) | lat/lon | tipo de delito, fecha, hora |

**Enlaces de descarga**
- Censo 2020 (datos abiertos, AGEB y manzana urbana): <https://www.inegi.org.mx/programas/ccpv/2020/#datos_abiertos> — descriptor de archivo: <https://www.inegi.org.mx/contenidos/programas/ccpv/2020/doc/fd_agebmza_urbana_cpv2020.pdf>
- Marco Geoestadístico: <https://www.inegi.org.mx/temas/mg/#descargas> (elegir **la edición 2020 del Censo** y la entidad 31).
- DENUE descarga masiva: <https://www.inegi.org.mx/app/descarga/?ti=6>

| Fuente | Edición / corte | Fecha de descarga | Descargó |
|---|---|---|---|
| Censo 2020 AGEB/manzana | CPV 2020 | _AAAA-MM-DD_ | _integrante_ |
| Marco Geoestadístico | MG 2020 (CPV) | _AAAA-MM-DD_ | _integrante_ |
| DENUE | _MM/AAAA_ | _AAAA-MM-DD_ | _integrante_ |
| Delitos georreferenciados | _periodo_ | _AAAA-MM-DD_ | _integrante_ |

## Decisiones de compatibilidad entre fuentes

- **Censo y polígonos de la misma ronda.** Se usa el Marco Geoestadístico **2020** porque sus `CVEGEO` corresponden exactamente a las AGEB tabuladas en el Censo 2020. Ediciones posteriores del Marco (2023, 2024…) dividen o renombran AGEB y romperían la unión por llave.
- **Sobre la Encuesta Intercensal 2025.** Es muestral y no publica resultados por AGEB, por eso no reemplaza al Censo 2020 en este nivel. Se documenta como limitación el **desfase temporal**: población 2020 frente a negocios y delitos más recientes.
- **Delitos — decisión de alcance.** El proyecto se entrega **sin la capa de seguridad pública**. No se encontró una fuente pública ni se obtuvo un dataset aprobado con coordenadas por incidente para Mérida. Por eso los KPIs 11–14 quedan sin implementar (ver `docs/data_dictionary.md`). El pipeline sigue detectando un CSV en `data/raw/seguridad/` por si se obtiene después.
- **Antecedente.** El SESNSP publica incidencia **a nivel municipal**, sin coordenadas, así que no sirve para el análisis intraurbano. Se requiere el dataset georreferenciado aprobado. Como el formato de origen no es estándar, el script detecta automáticamente las columnas de latitud, longitud, tipo y fecha; si no las encuentra, se fijan en `config/sources.yaml → crime.columns`. **Pendiente:** registrar institución emisora, periodo, licencia y método de georreferenciación (dirección geocodificada, cruce de calles, coordenada de patrulla…), porque eso determina la precisión posicional.
- **CRS.**
  - Polígonos: CRS nativo de INEGI, Lambert Conforme Cónica, ITRF2008, GRS80 = **EPSG:6372**. Es el CRS de trabajo y no se reproyectan.
  - Puntos: lat/lon WGS84 (EPSG:4326) reproyectados a EPSG:6372.
  - Áreas (para densidades): se calculan en **EPSG:6371** (UTM 16N, ITRF2008), que en Mérida tiene menos distorsión de escala que la LCC nacional. La Fase 1 reporta la diferencia porcentual entre ambas.
- **Clasificación económica (SCIAN, 2 dígitos de `codigo_act`):**
  - **Comercio al por menor:** sector 46.
  - **Servicios:** sectores 51–56, 61, 62, 71, 72 y 81.
  - **Excluido de servicios:** el 93 (actividades gubernamentales), para no inflar la densidad de servicios en el centro administrativo.
  - Todo se configura en `sources.yaml`.

## Problemas de calidad anticipados (se cuantifican en la Fase 1)

| Fuente | Problema | Cómo se detecta |
|---|---|---|
| Censo | Valores suprimidos `*` (confidencialidad) y `N/D` | `census_suppression.csv` |
| Censo | Filas de distintos niveles mezcladas (manzana, AGEB, localidad…) | Clasificación por códigos `0000`/`000` |
| Censo | Ceros a la izquierda perdidos si se lee como número | Lectura forzada como texto + `zfill` |
| Polígonos | Geometrías inválidas, traslapes, AGEB aisladas (islas) | `is_valid`, autointersección, vecinos |
| Censo ↔ polígonos | AGEB sin población o polígonos sin fila censal | Comparación de conjuntos `CVEGEO` |
| DENUE | Duplicados, coordenadas fuera de Mérida, AGEB declarada ≠ AGEB espacial | Diagnóstico de coordenadas + concordancia |
| Delitos | lat/lon invertidos, longitud sin signo, coordenadas 0, fechas no parseables, duplicados | `diagnose_coordinates`, `to_datetime` |
| Delitos | Puntos sobre límites (calles) o fuera del área urbana | Empates en frontera y diagnóstico a ≤ 25 m |
