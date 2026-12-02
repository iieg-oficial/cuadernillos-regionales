# Variables de demografía por región

Cómo se calcula cada variable que `pipelines/demografia/analizer.py` entrega al template `templates/sections/demografia.tex.j2`. Las funciones de agregación están en `pipelines/demografia/helpers/regional.py`.

## Flujo

1. `extract.py` trae de las bases los datos de **los 125 municipios** de Jalisco.
2. `Analizer(region)` filtra los municipios de la región según `assets/catalogs/regiones.json`.
3. Cada base identifica al municipio de forma distinta:

| Base | Clave | Ejemplo (Bolaños) |
|---|---|---|
| `censo_poblacion` | `int(id)` | `19` |
| `intensidad_migratoria`, `marginacion` | `14000 + id` | `14019` |
| `pobreza_multidimensional` | `"14%03d"` | `"14019"` |

## Reglas generales

| Concepto | Regla | Función |
|---|---|---|
| Conteo regional | Suma de los municipios de la región; los `None` se ignoran | `suma` |
| Porcentaje | Σ parte / Σ total × 100. Nunca se promedian porcentajes municipales | `porcentaje` |
| Variación absoluta | actual − anterior | `variacion` |
| Variación porcentual | (actual − anterior) / anterior × 100 | `variacion_porcentual` |
| Lugar | Empates comparten lugar; valores `None` quedan fuera (la celda muestra `\ND`) | `ranking` |
| Ordinal | 1–12 → `primer`, `segundo`, … `duodécimo` | `ordinal` |

Formato: porcentajes y decimales con `_fmt` (2 decimales, sin `%`: el template agrega `\%`); enteros con `_fmt_int`; grados en minúsculas con `_grado`. Dato faltante → `\ND`.

## Generales

| Variable | Cálculo |
|---|---|
| `de_region_nombre` | `region.nombre` |
| `de_clave_region` | `region.clave` |

## Población

Fuente: INEGI, censos 2010 y 2020, Encuesta Intercensal 2015 (`get_totales_municipios`, `get_total_estatal`).

| Variable | Cálculo |
|---|---|
| `de_poblacion_region` | Σ población 2020 de los municipios |
| `de_poblacion_region_2010` | Σ población 2010 |
| `de_porc_hombres_region` | Σ hombres 2020 / `de_poblacion_region` × 100 |
| `de_porc_mujeres_region` | Σ mujeres 2020 / `de_poblacion_region` × 100 |
| `de_peso_porcentual` | `de_poblacion_region` / población estatal 2020 × 100 |
| `de_rank_poblacion` | Σ población 2020 de cada una de las 12 regiones, orden descendente; posición de la región en palabra |
| `de_variacion_2015_2020` | Σ 2020 − Σ 2015 |
| `de_variacion_porc_2015_2020` | (Σ 2020 − Σ 2015) / Σ 2015 × 100 |
| `de_variacion_2010_2020` | Σ 2020 − Σ 2010 |
| `de_variacion_porc_2010_2020` | (Σ 2020 − Σ 2010) / Σ 2010 × 100 |
| `de_municipio1..3` | Los 3 municipios con mayor población 2020 |
| `de_porc_municipio1..3` | Población 2020 del municipio / `de_poblacion_region` × 100 |

**`de_tabla_poblacion_sexo`** — filas Mujeres, Hombres y Total (`es_total`):

| Campo | Cálculo |
|---|---|
| `total_2010`, `total_2015`, `total_2020` | Σ del grupo en la región |
| `var_pct_2010_2015`, `var_pct_2015_2020` | Variación porcentual de las sumas |

**`de_tabla_municipios_poblacion`** — un renglón por municipio, orden por población 2020 descendente:

| Campo | Cálculo |
|---|---|
| `clave` | `14XXX` |
| `poblacion_2010`, `poblacion_2020` | Valor del municipio |
| `distribucion_regional_2020` | Población 2020 del municipio / `de_poblacion_region` × 100 |
| `variacion_2010_2020` | Variación porcentual del municipio |

## Intensidad migratoria

Fuente: CONAPO, Índice de Intensidad Migratoria 2010 y 2020 (`get_iim_jalisco`). No hay índice regional: todo se toma de los municipios.

> El `iim_dp2` de 2020 crece cuando la intensidad **baja** (al revés que el `iaim` de 2010). Por eso los órdenes usan `lugar_entidad` (1 = mayor intensidad), comparable entre ambos años.

| Variable | Cálculo |
|---|---|
| `de_frase_mayor_intensidad` | Municipio de la región con menor `lugar_entidad` (2020) y todos los de la región con su mismo grado. Frase completa en singular ("el municipio de X es el que presenta") o plural ("los municipios de X, Y y Z son los que presentan") — `frase_mayor_intensidad` |
| `de_municipio_mayor_porc_remesas`, `de_mayor_porc_remesas` | Municipio con mayor `por_viv_remesas` (2020) y su valor |
| `de_municipio_mayor_porc_migrantes`, `de_mayor_porc_migrantes` | Ídem con `por_viv_emigrantes` |
| `de_municipio_mayor_porc_mcirculares`, `de_mayor_porc_mcirculares` | Ídem con `por_viv_circ` |
| `de_municipio_mayor_porc_mretorno`, `de_mayor_porc_mretorno` | Ídem con `por_viv_reto` |
| `de_mapa_grado_intensidad_migratoria` | Placeholder (`templates/assets/mapa_placeholder.png`) |
| `de_jal_grado_migracion` | Grado de Jalisco 2020 (`get_iim_estados`, `entidad_id = 14`) |
| `de_jal_lugar_migracion` | `lugar_contexto_nacional` de Jalisco |
| `de_jal_porc_remesas`, `de_jal_porc_emigrantes`, `de_jal_porc_circulares`, `de_jal_porc_retorno` | `por_viv_remesas`, `por_viv_emigrantes`, `por_viv_circ`, `por_viv_reto` de Jalisco |

**`de_tabla_intensidad_migratoria_{2020,2010}_p1`** — por municipio, orden del catálogo:

| Campo | Columna |
|---|---|
| `grado` | `grado` |
| `total_viviendas` | `viv_totales` |
| `pct_remesas` | `por_viv_remesas` |
| `pct_emigrantes` | `por_viv_emigrantes` |

**`de_tabla_intensidad_migratoria_{2020,2010}_p2`**:

| Campo | Cálculo |
|---|---|
| `pct_circulares` | `por_viv_circ` |
| `pct_retorno` | `por_viv_reto` |
| `pos_region` | Orden ascendente de `lugar_entidad` entre los municipios de la región |
| `pos_entidad` | `lugar_entidad` |

## Pobreza multidimensional

Fuente: CONEVAL, medición municipal 2015 y 2020 (`get_pobreza_jalisco`). Para un indicador con prefijo `X`:

- **% regional** = Σ `X_personas` / Σ `poblacion` × 100 (población calibrada por CONEVAL).
- **Personas regionales** = Σ `X_personas`.

| Variable | Prefijo | Año |
|---|---|---|
| `de_porc_pobreza_region` | `pobreza` | 2020 |
| `de_porc_vulnerables_carencias` | `vul_carencia` | 2020 |
| `de_porc_vulnerables_ingresos` | `vul_ingreso` | 2020 |
| `de_porc_nopobre_novulnerable` | `no_pobre` | 2020 |
| `de_porc_pobreza_extrema_2020` / `_2015` | `pobreza_ext` | 2020 / 2015 |
| `de_porc_pobreza_moderada_2020` / `_2015` | `pobreza_mod` | 2020 / 2015 |
| `de_pobreza_region_pct_2020` / `_2015` | `pobreza` | 2020 / 2015 |
| `de_pobreza_region_var_pp` | `pobreza` | % 2020 − % 2015 (puntos porcentuales) |
| `de_mapa_porcentaje_pobreza_multidimensional` | — | Placeholder |

**`de_tabla_indicadores_pobreza`** — grupos `{titulo, filas}`; cada fila `{indicador, pct_2015, pct_2020, personas_2015, personas_2020}` con las fórmulas de arriba. Indicadores (`INDICADORES_POBREZA`):

| Grupo | Indicadores (prefijo) |
|---|---|
| Pobreza multidimensional | `pobreza`, `pobreza_mod`, `pobreza_ext`, `vul_carencia`, `vul_ingreso`, `no_pobre` |
| Privación social | `al_1_car`, `tres_mas_car` |
| Indicadores de carencias sociales | `rez_edu`, `car_salud`, `car_seg_soc`, `car_viv`, `car_sbv`, `car_ali` |
| Bienestar | `lpei`, `lpi` |

**`de_tabla_pobreza_municipios`** — por municipio:

| Campo | Cálculo |
|---|---|
| `pct_2015`, `pct_2020` | `pobreza_porcentaje` del municipio |
| `lugar_2015`, `lugar_2020` | Posición entre los municipios de la región, `pobreza_porcentaje` descendente (1 = más pobreza) |
| `var_pp` | `pct_2020` − `pct_2015` |

## Marginación

Fuente: CONAPO, Índice de Marginación municipal 2020 (`get_marginacion_jalisco`). No hay índice regional: las tablas muestran a los municipios.

> En el índice 2020 un valor **menor** indica más marginación.

**`de_tabla_marginacion_p1`**:

| Campo | Cálculo |
|---|---|
| `indice` | `indice_marginacion` |
| `pos_entidad` | Posición entre los 125 municipios, `indice_marginacion` ascendente (1 = más marginado) |
| `pos_nacional` | `lugar_contexto_nacional` |
| `grado` | `grado_marginacion` |

**`de_tabla_marginacion_p2_b1`** / **`_p2_b2`**:

| Campo | Columna |
|---|---|
| `pct_analfabeta` | `porc_pob15_analfabeta` |
| `pct_sin_educacion_basica` | `pob15_sin_educ_bas` ⚠️ sin confirmar que sea porcentaje |
| `pct_sin_drenaje` | `porc_viv_sin_drenaje_ni_excusado` |
| `pct_sin_energia_electrica` | `porc_viv_sin_energia` |
| `pct_sin_agua` | `porc_viv_sin_agua_entubada` |
| `pct_piso_tierra` | `porc_viv_piso_tierra` |
| `pct_hacinamiento` | `prom_ocup_por_cuarto` ⚠️ el nombre sugiere promedio, los valores parecen porcentaje |
| `pct_sin_refrigerador` | `porc_viv_sin_refrigerador` |

`de_mapa_indice_marginacion_municipio`: placeholder.

**Jalisco** (`get_marginacion_estatal(session, 14, 2020)`), fila "Jalisco" de los bloques 1 y 2 y texto:

| Variable | Columna |
|---|---|
| `de_jal_marg_grado` | `grado_marginacion` |
| `de_jal_marg_analfabeta` | `porc_pob15_analfabeta` |
| `de_jal_marg_sin_educ_bas` | `pob15_sin_educ_bas` |
| `de_jal_marg_sin_drenaje` | `porc_viv_sin_drenaje_ni_excusado` |
| `de_jal_marg_sin_energia` | `porc_viv_sin_energia` |
| `de_jal_marg_sin_agua` | `porc_viv_sin_agua_entubada` |
| `de_jal_marg_piso_tierra` | `porc_viv_piso_tierra` |
| `de_jal_marg_hacinamiento` | `porc_viv_con_hacinamiento` |
| `de_jal_marg_sin_refrigerador` | `porc_viv_sin_refrigerador` |

## Pendientes

- Confirmar que `pob15_sin_educ_bas` y `prom_ocup_por_cuarto` (municipal) son porcentajes.
