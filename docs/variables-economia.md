# Variables de economía por región

Cómo se calcula cada variable que `pipelines/economia/analizer.py` entrega al template `templates/sections/economia.tex.j2`. Las funciones de agregación (`suma`, `porcentaje`, `variacion`, `variacion_porcentual`, `ranking`, `maximo`) son las de `pipelines/demografia/helpers/regional.py`; las propias de economía están en `pipelines/economia/helpers/regional.py`.

## Flujo

1. `extract.py` trae DENUE, IMSS y SIAP (agrícola y ganadero) de **los 125 municipios**; censos económicos solo de los municipios de la región (`= ANY(:ids)`).
2. `Analizer(region)` filtra la región según `assets/catalogs/regiones.json`, suma por región y calcula lugares y totales estatales.
3. Cada base identifica al municipio de forma distinta:

| Base | Clave | Ejemplo (Bolaños) |
|---|---|---|
| DENUE (`cat_localidades.municipio_id`) | `int(id)` | `19` |
| Censos económicos (`cve_ent = 14`, `cve_mun`) | `int(id)` | `19` |
| SIAP agrícola y ganadero (`municipio_id`) | `int(id)` | `19` |
| IMSS (`cvegeo`) | `14000 + id` | `14019` |

## Reglas generales

| Concepto | Regla |
|---|---|
| Conteo regional | Suma de los municipios de la región; los `None` se ignoran (`\ND` si todos faltan) |
| Porcentaje | Σ parte / Σ total × 100. Nunca se promedian porcentajes municipales |
| Distribución en tablas por municipio | Valor del municipio / total **de la región** |
| Tablas por municipio | En el orden del catálogo (`region.municipios`) |
| Municipio mayor | Máximo dentro de la región (`maximo`); en empate gana el primero del catálogo |
| Lugar | `ranking` entre las 12 regiones; empates comparten lugar |

Formato: números con `_fmt` (2 decimales) o `_fmt_int`, sin `%` (el template agrega `\%`). Dato faltante → `\ND`.

## Generales

| Variable | Cálculo |
|---|---|
| `ec_region_nombre` | `region.nombre` |

## DENUE

Fuente: última actualización de `cat_actualizaciones`.

| Variable | Cálculo |
|---|---|
| `ec_anio_denue`, `ec_anio_pasado_denue` | Año de la actualización y el anterior |
| `ec_numero_ue_region`, `ec_unidades_economicas` | Σ unidades económicas de la región |
| `ec_porc_ue_region` | Unidades de la región / unidades de Jalisco × 100 |
| `ec_rank_ue_region` | Lugar de la región entre las 12 por unidades (1 = más) |
| `ec_sector_mayor`, `_segundo`, `_tercero` | Los 3 sectores con más unidades en la región (minúsculas) |
| `ec_porc_sector_*_region` | Unidades del sector / unidades de la región × 100 |
| `ec_municipio_mayor_ue`, `ec_ue_municipio_mayor`, `ec_porc_municipio_mayor_ue` | Municipio con más unidades, sus unidades y su porcentaje de la región |
| `ec_denue_total_r0a5` … `r251mas` | Σ unidades de la región por rango de personal |

`ec_tabla_denue` (por sector, orden alfabético) y `ec_tabla_denue_municipios` (por municipio): `r0a5` … `r251mas`, `total`, `pct_total` = total / total de la región.

## Valor agregado censal bruto (VACB)

Fuente: vistas `vw_economico_municipal_{año-1}` de censos económicos 2019 y 2024, estrato 1, subsectores de 3 dígitos. Deflactación sin cambios: factor = 100 / INPC promedio de `ec_anio_ce`; VACB real = VACB actual × factor y se compara contra el VACB del censo anterior.

| Variable | Cálculo |
|---|---|
| `ec_anio_ce`, `ec_anio_ce_anterior` | Año de referencia del censo (publicación − 1) |
| `ec_anio_publicacion_ce`, `ec_anio_publicacion_ce_anterior` | Año de publicación (2024 y 2019) |
| `ec_vacb_total_actual`, `ec_vacb_total_anterior` | Σ de los totales municipales de la región |
| `ec_vacb_total_real` | `ec_vacb_total_actual` × factor |
| `ec_variacion_vacb_total`, `ec_variacion_porc_vacb_region` | (total real − total anterior) / total anterior × 100 |
| `ec_subsector_vacb_1..3` | Subsectores con mayor VACB regional (Σ de los municipios) |
| `ec_monto_suma_3_subsectores` | Σ VACB real de esos 3 subsectores (millones de pesos) |
| `ec_porc_suma_3_subsectores` | Esa suma / total real × 100 |
| `ec_subsector_mayor_crecimiento` | Subsector presente en ambos censos con mayor variación real regional |
| `ec_valor_anterior_subsector_crecimiento`, `ec_valor_actual_subsector_crecimiento`, `ec_variacion_porc_subsector_crecimiento` | VACB anterior, VACB real actual y su variación |

`ec_tabla_vacb`: 9 subsectores principales, fila "Otros" (total − suma de los 9, si hay más de 9) y fila `es_total`. `pct_part` = VACB actual / total actual. `ec_tabla_vacb_municipios`: total municipal; `distribucion` = total municipal / total regional.

Valores confidenciales (NULL en INEGI) se tratan como faltantes: no suman a la región y su fila muestra `\ND`.

## IMSS

Fuente: último corte (`fecha_corte`) y mismo mes de 1 y 2 años atrás, vista `vw_asg_imss`.

| Variable | Cálculo |
|---|---|
| `ec_mes_corte_imss`, `ec_anio_corte_imss`, `ec_anio_anterior_corte_imss`, `ec_dos_anios_atras_corte_imss` | Fechas del corte |
| `ec_total_trabajadores_imss` | Σ asegurados del corte en la región |
| `ec_trabajadores_imss_t1` | Σ asegurados un año antes |
| `ec_porcentaje_trabajadores_asegurados_jalisco` | Total regional / total de Jalisco × 100 |
| `ec_porcentaje_variacion_asegurados`, `ec_var_pct_imss_tabla` | (t0 − t1) / t1 × 100 |
| `ec_var_nominal_imss` | t0 − t1 |
| `ec_grupo_ec_con_mas_empleos`, `ec_num_trabajadores_grupo_mayor`, `ec_porcentaje_trabajadores_grupo_mayor` | División con más asegurados en la región, su total y su porcentaje del total regional |
| `ec_municipio_mayor_imss_1..3`, `ec_porc_municipio_mayor_imss_1..3` | 3 municipios con más asegurados y su porcentaje de la región |

`ec_tabla_imss_grupos`: una fila por división (sumada en la región) y fila `es_total`; `pct_part` = división / total regional. `ec_tabla_imss_region`: por municipio, `pct_part` = municipio / total regional.

## Agricultura y ganadería

Fuente: SIAP agrícola (millones de pesos) y producción ganadera sin ganado en pie (miles → millones).

| Variable | Cálculo |
|---|---|
| `ec_anio_corte_sagarpa`, `ec_anio_anterior_corte_sagarpa` | Último año con datos y el anterior |
| `ec_valor_produccion_agricola` / `_ganado` | Σ valor del año de corte en la región |
| `ec_porcentaje_respecto_al_estado_agricola` / `_ganado` | Valor regional / valor de Jalisco × 100 |
| `ec_agricola_total_anterior` / `ec_pecuaria_total_anterior` | Σ regional del año anterior |
| `ec_agricola_total_var_nominal` / `ec_pecuaria_...` | Actual − anterior |
| `ec_agricola_total_var_pct` / `ec_pecuaria_...` | (actual − anterior) / anterior × 100 |
| `ec_grafica_agricultura`, `ec_grafica_ganaderia` | Barras con la Σ regional de los últimos 6 años; sin al menos 2 años se usa el placeholder |

`ec_tabla_agricola_municipios` y `ec_tabla_pecuaria_municipios`: `anterior`, `actual`, `distribucion` = actual / total regional, `var_nominal`, `var_pct`.

Los municipios de `INCOMPLETE_AGRICOLA` e `INCOMPLETE_PECUARIA` (`core/constants.py`) se tratan como sin dato en la región: salen de las sumas, la serie de la gráfica y las tablas (`\ND`), pero no del total estatal.
