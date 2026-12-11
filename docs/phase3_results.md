# Resultados de la Fase 3 — Analítica espacial

_Generado por `src/spatial_analysis.py` el 2026-12-11 09:24 a partir de `dw.v_kpi_ageb`
(483 AGEB urbanas de Mérida). Semilla 20261211, 999 permutaciones, α = 0.05._

## Matriz de pesos espaciales

Contigüidad **Queen** (AGEB que comparten borde o vértice), estandarizada por filas; la AGEB aislada se
conecta a su vecino más cercano. Sensibilidad: **KNN k = 6**.

| Pesos | n | vecinos (media) | mín | máx | islas |
|---|---|---|---|---|---|
| Queen | 483 | 5.41 | 1 | 21 | 0 |
| KNN-6 | 483 | 6.0 | 6 | 6 | 0 |

**Implicaciones:**
- **Queen.** Define "vecindad" como contacto físico. Las AGEB grandes de la periferia tienen más vecinos que las pequeñas del centro, así que el rezago espacial promedia áreas de tamaño muy distinto.
- **KNN-6.** Iguala el número de vecinos, pero puede conectar AGEB separadas por vialidades o espacios no urbanizados.
- **Robustez.** Si ambas matrices dan el mismo signo y la misma significancia, el patrón no depende de la elección de vecindad.

## Correlaciones

Spearman ρ sobre los valores originales (robusto a la asimetría de densidades); Pearson r sobre log(1+x) cuando se indica.
Los indicadores calculados sobre residentes (tasas, porcentajes, escolaridad) excluyen AGEB con menos de 100 habitantes.

| x                      | y                             |   n |   spearman_rho | spearman_p   |   pearson_r | pearson_p   | pearson_sobre        |
|:-----------------------|:------------------------------|----:|---------------:|:-------------|------------:|:------------|:---------------------|
| densidad_poblacion_km2 | densidad_establecimientos_km2 | 483 |          0.457 | < 0.001      |       0.523 | < 0.001     | log(1+x) vs log(1+y) |
| escolaridad_promedio   | densidad_servicios_km2        | 467 |         -0.04  | 0.392        |      -0.128 | 0.006       | x vs log(1+y)        |
| tasa_pea_pct           | establecimientos_por_1000_hab | 467 |         -0.362 | < 0.001      |      -0.31  | < 0.001     | x vs log(1+y)        |
| pct_65_mas             | densidad_comercio_menor_km2   | 465 |          0.376 | < 0.001      |       0.317 | < 0.001     | x vs log(1+y)        |
| escolaridad_promedio   | tasa_pea_pct                  | 467 |         -0.096 | 0.038        |      -0.123 | 0.008       | x vs y               |

## Moran global

| variable                      | transformacion   | pesos   |   n |      I |    E[I] |   z_sim |   p_sim | significativo   |
|:------------------------------|:-----------------|:--------|----:|-------:|--------:|--------:|--------:|:----------------|
| densidad_poblacion_km2        | log              | queen   | 483 | 0.3716 | -0.0021 |   12.93 |   0.001 | True            |
| densidad_poblacion_km2        | log              | knn6    | 483 | 0.2468 | -0.0021 |   10.18 |   0.001 | True            |
| densidad_establecimientos_km2 | log              | queen   | 483 | 0.4998 | -0.0021 |   16.91 |   0.001 | True            |
| densidad_establecimientos_km2 | log              | knn6    | 483 | 0.4714 | -0.0021 |   19.39 |   0.001 | True            |
| tasa_pea_pct                  | ninguna          | queen   | 467 | 0.56   | -0.0021 |   18.35 |   0.001 | True            |
| tasa_pea_pct                  | ninguna          | knn6    | 467 | 0.5422 | -0.0021 |   21.09 |   0.001 | True            |
| escolaridad_promedio          | ninguna          | queen   | 467 | 0.7765 | -0.0021 |   26.56 |   0.001 | True            |
| escolaridad_promedio          | ninguna          | knn6    | 467 | 0.7572 | -0.0021 |   29.96 |   0.001 | True            |
| densidad_servicios_km2        | log              | queen   | 483 | 0.5401 | -0.0021 |   17.89 |   0.001 | True            |
| densidad_servicios_km2        | log              | knn6    | 483 | 0.4812 | -0.0021 |   19.25 |   0.001 | True            |
| establecimientos_por_1000_hab | log              | queen   | 467 | 0.4474 | -0.0021 |   15.18 |   0.001 | True            |
| establecimientos_por_1000_hab | log              | knn6    | 467 | 0.4289 | -0.0021 |   16.8  |   0.001 | True            |

## LISA (Moran local)

Número de AGEB por tipo de clúster (p < 0.05); `significativas_fdr` = AGEB que siguen significativas con corrección FDR.

| variable                      |   n |   Alto-Alto |   Bajo-Bajo |   Bajo-Alto |   Alto-Bajo |   No significativo |   significativas_fdr |
|:------------------------------|----:|------------:|------------:|------------:|------------:|-------------------:|---------------------:|
| densidad_establecimientos_km2 | 483 |          94 |          36 |           3 |           5 |                345 |                   13 |
| escolaridad_promedio          | 467 |         109 |         101 |           6 |           0 |                251 |                  136 |

## Moran bivariado

I_BV mide la asociación entre x en cada AGEB y el promedio de y en sus vecinas.

| x                      | y_rezago                      |   n |    I_BV |   z_sim |   p_sim |   Alto-Alto |   Bajo-Bajo |   Bajo-Alto |   Alto-Bajo |   No significativo |
|:-----------------------|:------------------------------|----:|--------:|--------:|--------:|------------:|------------:|------------:|------------:|-------------------:|
| escolaridad_promedio   | densidad_servicios_km2        | 467 | -0.0376 |   -0.86 |   0.199 |          55 |          15 |          37 |          25 |                335 |
| densidad_poblacion_km2 | densidad_establecimientos_km2 | 483 |  0.2597 |    6.92 |   0.001 |          71 |          33 |          26 |           8 |                345 |

> **Asociación espacial no implica causalidad.** Estos estadísticos describen coincidencias geográficas;
> no prueban que una variable cause la otra (puede haber variables omitidas, efecto MAUP y desfase temporal
> entre el Censo 2020 y el corte del DENUE).
