# Decisión de la unidad geográfica de análisis

**Decisión:** la unidad de análisis es la **AGEB urbana** (Área Geoestadística Básica) del Marco Geoestadístico 2020 de INEGI, limitada a la **localidad Mérida (CVEGEO `310500001****`)**. La llave de integración es `CVEGEO` (13 caracteres).

## Alternativas evaluadas

| Criterio | Manzana | **AGEB urbana** | Colonia | Malla hexagonal | Municipio |
|---|---|---|---|---|---|
| Polígono oficial INEGI | Sí (`31m.shp`) | **Sí (`31a.shp`)** | No (no hay capa oficial INEGI de colonias) | No (se construye) | Sí |
| Censo 2020 tabulado a ese nivel | Sí, con mucha supresión `*` | **Sí, nivel donde INEGI publica totales completos** | No | No (requiere interpolación) | Sí |
| Llave común con DENUE | `manzana` (declarada) | **`ageb` (declarada) + unión espacial** | No | No | Sí |
| Número de unidades en Mérida | Decenas de miles | **Cientos**: suficientes para Moran/LISA | Cientos | Configurable | 1 |
| Conteos de delitos/negocios por unidad | Mayoría 0 o 1: tasas inestables | **Conteos con varianza útil** | Variable | Variable | No hay variación |
| Sensibilidad a error de georreferencia | Muy alta (un punto en la calle cambia de manzana) | **Moderada** | Moderada | Moderada | Nula |
| Viabilidad para autocorrelación espacial | Ruido extremo | **Adecuada** | Sin datos demográficos | Introduce error de interpolación | Imposible (n = 1) |

## Justificación

1. **Integración sin interpolación.** La AGEB es la unidad más fina donde el Censo 2020 publica variables completas (población, PEA, grupos de edad, vivienda) con una llave oficial que coincide 1:1 con los polígonos del Marco Geoestadístico 2020. Cualquier otra unidad (colonia, hexágono) obligaría a repartir población por área (*areal interpolation*), con supuestos difíciles de defender.
2. **Puntos → AGEB es directo.** DENUE y delitos son puntos; asignarlos a polígonos AGEB es una operación punto-en-polígono estándar. DENUE además declara su AGEB, lo que permite **validar** la unión espacial (concordancia esperada cercana al 100 %).
3. **Estabilidad estadística.** Con manzanas, la mayoría tendría 0 delitos y la tasa por 1,000 habitantes explotaría en manzanas poco pobladas (problema de números pequeños). A nivel AGEB los conteos son suficientes para tasas y densidades interpretables.
4. **Análisis espacial.** Se obtienen cientos de unidades contiguas. Eso es suficiente para Global/Local Moran's I con una matriz de contigüidad. Con el municipio (n = 1) no habría análisis posible.
5. **Comparabilidad.** CONEVAL publica el Grado de Rezago Social a nivel AGEB urbana. La unidad es un estándar en análisis urbano en México y permite agregar otros indicadores después.

## Alcance espacial: ¿solo la localidad Mérida o todo el municipio?

El municipio incluye otras localidades urbanas separadas de la mancha principal (p. ej., Caucel, Komchén, Chablekal, San José Tzal). Incluirlas crea **AGEB islas** sin vecinos, que distorsionan las matrices de contigüidad y los estadísticos de Moran.

- **Por defecto** se analiza la **localidad 0001 (Mérida)**, que es "la ciudad".
- **Alternativa:** cambiar `project.locality_code: null` en `config/sources.yaml` para incluir todas las localidades urbanas. El Paso 4 tendría que tratar las islas (p. ej., pesos KNN).
- La Fase 1 reporta cuántas islas hay en el alcance elegido.

## Integración lat/lon → polígono

1. **Convertir a geometría.** Se parsean lat/lon (admitiendo coma decimal) y se crean puntos en WGS84 (EPSG:4326).
2. **Filtrar con caja envolvente.** Se conservan solo los puntos dentro de la caja de Mérida. Las coordenadas invertidas, sin signo o en cero se **cuantifican** en Fase 1; su corrección se define en el ETL (Paso 3).
3. **Reproyectar** a EPSG:6372, el mismo CRS de los polígonos.
4. **Unión espacial** con `intersects`, para no perder puntos sobre un límite.
   - Si un punto toca 2 o más AGEB (frontera compartida), se asigna al **CVEGEO menor**. Es una regla determinista y reproducible.
5. **Puntos sin AGEB.** Se reportan y se diagnostica cuántos están a ≤ 25 m de alguna AGEB (típicamente en vialidades perimetrales o en la periferia). La decisión de "adherir" o excluir se toma en el ETL con base en esa evidencia.
6. **Validar con DENUE.** Se compara la AGEB asignada espacialmente con la declarada por INEGI.

## Limitaciones reconocidas

- **MAUP (problema de la unidad de área modificable).** Los resultados (correlaciones, clústeres) pueden cambiar con otra zonificación. Se reconoce explícitamente y no se generaliza a escalas distintas.
- **Desfase temporal.** Población de 2020 frente a negocios y delitos de otros periodos.
- **Población residente, no flotante.** Las tasas de delito por 1,000 residentes sobrestiman el riesgo en AGEB comerciales y del centro, con mucha población flotante y pocos residentes. Por eso se incluye el KPI de delitos relativos a negocios.
- **AGEB con población 0 o muy baja** (parques industriales, aeropuerto, grandes equipamientos). Las tasas por habitante se marcarán como no definidas o inestables en lugar de imputarse.
