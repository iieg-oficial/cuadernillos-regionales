# Variables por región

Los templates de `demografia`, `economia` y `gobierno_y_seguridad` redactan los indicadores a nivel región (antes municipio). Este documento relaciona cada variable nueva con la variable municipal que reemplaza y cómo debe calcularse en el `Analizer`.

> Ninguna de las variables nuevas la genera todavía su pipeline (#15).

## Reglas de cálculo

- **Conteos** (población, unidades económicas, asegurados, carpetas, valor de producción): suma de los municipios de la región (`get_municipios_by_region`).
- **Porcentajes**: se recalculan con las sumas (suma de la parte / suma del total). No se promedian porcentajes municipales.
- **Lugar / rank**: posición entre las 12 regiones.
- **Municipio mayor / menor**: máximo o mínimo dentro de la región; el "lugar estatal" es su posición entre los 125 municipios.

## Común a todas las secciones

| Región (nueva) | Municipio (anterior) | Cálculo |
|---|---|---|
| `de_region_nombre`, `ec_region_nombre`, `gs_region_nombre` | `nombre_region` | Mismo valor; basta un alias en el contexto. |
| `de_clave_region` | `de_clave_municipio` | Clave de la región. |

## Demografía

### Población

| Región (nueva) | Municipio (anterior) | Cálculo |
|---|---|---|
| `de_poblacion_region` | `de_poblacion_total_censo` | Suma de población 2020. |
| `de_porc_hombres_region`, `de_porc_mujeres_region` | `de_porcentaje_hombres`, `de_porcentaje_mujeres` | Hombres o mujeres de la región / población de la región. |
| `de_peso_porcentual` | `de_porcentaje_habitantes_jalisco` | Población de la región / población de Jalisco. |
| `de_rank_poblacion` | — | Lugar por población entre las 12 regiones. |
| `de_variacion_2015_2020`, `de_variacion_porc_2015_2020` | `de_variacion_poblacion_quinquenio_anterior`, `de_variacion_porcentual_poblacion_quinquenio_anterior` | Diferencia de sumas 2020 − 2015. |
| `de_variacion_2010_2020`, `de_variacion_porc_2010_2020` | `de_variacion_poblacion_quinquenio`, `de_variacion_porcentual_poblacion_quinquenio` | Diferencia de sumas 2020 − 2010. |
| `de_poblacion_region_2010` | `de_tabla_pob_total_2010` | Suma de población 2010. |
| `de_municipio1..3`, `de_porc_municipio1..3` | `de_loc_mas_poblada`, `de_porcentaje_habitantes_loc_mas_poblada` | Los 3 municipios más poblados y su porcentaje de la región (antes, la localidad más poblada). |
| `de_tabla_pob_*` (se conservan) | `de_tabla_pob_*` | Recalcular como suma regional. |

### Intensidad migratoria

Ya no hay grado ni lugar de la región; todo se toma de los municipios.

| Región (nueva) | Municipio (anterior) | Cálculo |
|---|---|---|
| `de_listado_municipios_mayor_indice` | `de_grado_intensidad_migratoria_mun`, `de_ranking_mun_migracion` | Municipios de la región con mayor índice. |
| `de_municipio_mayor_porc_remesas`, `de_mayor_porc_remesas` | `de_porcentaje_viviendas_remesas_mun` | Municipio con el máximo y su valor. |
| `de_municipio_mayor_porc_migrantes`, `de_mayor_porc_migrantes` | `de_porcentaje_emigrantes_mun` | Ídem. |
| `de_municipio_mayor_porc_mcirculares`, `de_mayor_porc_mcirculares` | `de_porcentaje_migrantes_circulares_mun` | Ídem. |
| `de_municipio_mayor_porc_mretorno`, `de_mayor_porc_mretorno` | `de_porcentaje_migrantes_retorno_mun` | Ídem. |

### Pobreza multidimensional (CONEVAL)

Cálculo regional: suma de personas en cada condición / suma de la población CONEVAL de la región.

| Región (nueva) | Municipio (anterior) |
|---|---|
| `de_porc_pobreza_region` | `de_porcentaje_pobreza` |
| `de_porc_vulnerables_carencias` | `de_porcentaje_vulnerabilidad_carencias` |
| `de_porc_vulnerables_ingresos` | `de_porcentaje_vulnerabilidad_ingresos` |
| `de_porc_nopobre_novulnerable` | `de_porcentaje_no_pobre_no_vulnerable` |
| `de_porc_pobreza_extrema_2020`, `de_porc_pobreza_extrema_2015` | `de_porcentaje_pobreza_extrema`, `de_porcentaje_pobreza_extrema_intercensal` |
| `de_porc_pobreza_moderada_2020`, `de_porc_pobreza_moderada_2015` | `de_porcentaje_pobreza_moderada`, `de_porcentaje_pobreza_moderada_intercensal` |
| `de_pobreza_region_pct_2015`, `de_pobreza_region_pct_2020`, `de_pobreza_region_var_pp` | `de_pobreza_pct_2015`, `de_pobreza_pct_2020` (la variación en puntos porcentuales es nueva) |

### Marginación

No hay índice regional: solo tablas por municipio. Se eliminan el texto de Jalisco y el grado de la región (`de_marg_*`, `de_jal_marg_*`).

### Tablas (ciclos `for`)

| Iterable nuevo | Reemplaza a |
|---|---|
| `de_tabla_poblacion_sexo` | filas fijas `de_tabla_pob_*` (se usan como respaldo si viene vacía) |
| `de_tabla_municipios_poblacion` | `de_localidades` |
| `de_tabla_intensidad_migratoria_2020_p1`, `_2020_p2`, `_2010_p1`, `_2010_p2` | tabla de dos columnas `de_*_mun_2010/2020` |
| `de_tabla_pobreza_municipios` | — |
| `de_tabla_marginacion_p1`, `_p2_b1`, `_p2_b2` | `de_localidades_marginacion` |

## Economía

### DENUE

| Región (nueva) | Municipio (anterior) | Cálculo |
|---|---|---|
| `ec_numero_ue_region` | `ec_unidades_economicas` | Suma de unidades económicas (`ec_unidades_economicas` sigue en el total de la tabla). |
| `ec_porc_ue_region` | `ec_porcentaje_unidades_economicas` | Unidades de la región / unidades del estado. |
| `ec_rank_ue_region` | `ec_posicion_municipio_establecimientos` | Lugar entre las 12 regiones. |
| `ec_sector_mayor`, `ec_sector_segundo`, `ec_sector_tercero` | `ec_sector_mayor_unidades`, `ec_sector_segundo_unidades`, `ec_sector_tercer_unidades` | Los 3 sectores principales de la región. |
| `ec_porc_sector_mayor_region`, `_segundo_region`, `_tercero_region` | `ec_porcentaje_sector_*_unidades` | Unidades del sector / total de la región. |
| `ec_municipio_mayor_ue`, `ec_ue_municipio_mayor`, `ec_porc_municipio_mayor_ue` | — | Municipio con más unidades y su porcentaje de la región. |

### Valor agregado censal bruto (VACB)

| Región (nueva) | Municipio (anterior) | Cálculo |
|---|---|---|
| `ec_variacion_porc_vacb_region` | `ec_variacion_valor_agregado_censal` | VACB real de la región, año actual vs. anterior. |
| `ec_subsector_vacb_1..3`, `ec_monto_suma_3_subsectores`, `ec_porc_suma_3_subsectores` | `ec_texto_subsectores_vacb` (texto armado por helper) | Los 3 subsectores principales, su suma y su porcentaje. |
| `ec_subsector_mayor_crecimiento`, `ec_valor_anterior_subsector_crecimiento`, `ec_valor_actual_subsector_crecimiento`, `ec_variacion_porc_subsector_crecimiento` | `ec_texto_mayor_crecimiento_vacb` | Subsector de la región que más creció. |

### IMSS

| Región (nueva) | Municipio (anterior) | Cálculo |
|---|---|---|
| `ec_municipio_mayor_imss_1..3`, `ec_porc_municipio_mayor_imss_1..3` | `ec_posicion_municipio_region`, `ec_porcentaje_asegurados_region` | Los 3 municipios con más asegurados y su porcentaje de la región. |
| — (se eliminan) | `ec_total_trabajadores_imss_t1`, `_t2`, `ec_total_var_nominal_imss`, `ec_var_pct_total_imss`, `ec_pct_asegurados_region_tabla` | Los sustituye la fila "Total regional" de la tabla. |

### Agricultura y ganadería

| Región (nueva) | Municipio (anterior) | Cálculo |
|---|---|---|
| `ec_anio_anterior_corte_sagarpa` | — | Año anterior al corte. |
| `ec_agricola_total_anterior`, `ec_agricola_total_var_nominal`, `ec_agricola_total_var_pct` | — | Suma regional del valor agrícola del año anterior y su variación. |
| `ec_pecuaria_total_anterior`, `ec_pecuaria_total_var_nominal`, `ec_pecuaria_total_var_pct` | — | Ídem para el valor pecuario. |

### Se conservan pero deben recalcularse por región

`ec_total_trabajadores_imss`, `ec_porcentaje_trabajadores_asegurados_jalisco`, `ec_grupo_ec_con_mas_empleos`, `ec_valor_produccion_agricola`, `ec_valor_produccion_ganado`, `ec_porcentaje_respecto_al_estado_agricola`, `ec_porcentaje_respecto_al_estado_ganado`, `ec_denue_total_*`, `ec_vacb_total_*`.

### Tablas (ciclos `for`)

Nuevas: `ec_tabla_denue_municipios`, `ec_tabla_vacb_municipios`, `ec_tabla_agricola_municipios`, `ec_tabla_pecuaria_municipios`.
Existentes: `ec_tabla_denue`, `ec_tabla_vacb`, `ec_tabla_imss_grupos`, `ec_tabla_imss_region`.

## Gobierno y seguridad

### Participación electoral

| Región (nueva) | Municipio (anterior) | Cálculo |
|---|---|---|
| `gs_municipio_mayor_participacion_regional`, `gs_porc_municipio_mayor_participacion_regional`, `gs_lugar_estatal_mayor_participacion_regional` | `gs_porcentaje_participacion_electoral`, `gs_posicion_eleccion` | Municipio de la región con mayor participación, su porcentaje y su lugar entre los 125. |
| `gs_municipio_menor_participacion_regional`, `gs_porc_municipio_menor_participacion_regional`, `gs_lugar_estatal_menor_participacion_regional` | ídem | Ídem con el mínimo. |
| — (se eliminan del texto) | `gs_*_penultimo_*`, `gs_*_antepenultimo_*` | Solo quedan en la tabla. |

### Ingresos (EFIPEM)

| Región (nueva) | Municipio (anterior) | Cálculo |
|---|---|---|
| `gs_municipio_mayor_ingresos_propios_region`, `gs_porc_mayor_ingresos_propios_region` | `gs_porcentaje_ingresos_propios_respecto_total`, `gs_posicion_nivel_estado_ingresos_per_capita_porcentaje` | Máximo dentro de la región. |
| `gs_municipio_menor_ingresos_propios_region`, `gs_porc_menor_ingresos_propios_region` | ídem | Mínimo dentro de la región. |
| `gs_municipio_mayor_ingresos_per_capita_region`, `gs_municipio_menor_ingresos_per_capita_region` | `gs_valor_ingresos_per_capita`, `gs_posicion_estatal_ingreso_per_capita` | Máximo y mínimo dentro de la región. |

### Delitos

| Región (nueva) | Municipio (anterior) | Cálculo |
|---|---|---|
| `gs_tasa_delitos_regional` | `gs_tasa_delitos` | Carpetas de la región / población de la región × 100 000. |
| `gs_variacion_porc_tasa_regional` | `gs_variacion_porcentual_seguridad` | Tasa regional actual vs. año anterior. |
| `gs_anio_anterior_seguridad` | `gs_anio_anterior_acumulado_seguridad`, `gs_anio_pasado_seguridad` | Año anterior. |
| `gs_municipio_mayor_tasa_delitos`, `gs_lugar_estatal_mayor_tasa` | `gs_posicion_estado_delitos` | Municipio de la región con mayor tasa y su lugar estatal. |
| `gs_municipio_menor_tasa_delitos`, `gs_tasa_municipio_menor`, `gs_lugar_estatal_menor_tasa` | ídem | Ídem con la menor tasa. |

### Carpetas de investigación

| Región (nueva) | Municipio (anterior) | Cálculo |
|---|---|---|
| `gs_periodo_carpetas_inicio`, `gs_periodo_carpetas_fin`, `gs_carpetas_region_periodo` | `gs_texto_carpetas_investigacion` (texto armado por helper) | Suma de carpetas de la región en el periodo. |
| `gs_robos_total_region`, `gs_porc_robos_region_entidad` | `gs_texto_bienes_juridicos_afectados` | Robos de la región y su porcentaje estatal. |
| `gs_subtipo_robo_mayor_1..3`, `gs_subtipo_robo_mayor_1..3_total` | `gs_texto_principales_delitos` | Los 3 subtipos de robo principales de la región. |
| `gs_robos_total_casa`, `_vehiculo`, `_transeunte`, `_transporte`, `_negocio`, `_autopartes`, `_transportista`, `_bancaria`, `_ganado`, `_otros` | — | Suma regional por subtipo (fila "Total regional"). |
| `gs_homicidios_region`, `gs_feminicidios_region`, `gs_lesiones_region`, `gs_violencia_familiar_region` y sus `gs_porc_*_region_estatal` | — | Suma regional y su porcentaje estatal. |
| `gs_delitos_total_homicidio`, `_feminicidio`, `_lesiones`, `_violencia`, `_violacion`, `_abuso` | — | Fila "Total regional"; se puede reutilizar el cálculo de la fila anterior. |

Salen del template: `gs_grafica_distribucion_porcentual_bienes_juridicos_afectados` y `gs_grafica_carpetas_cinco_principales_delitos`.

### Tablas (ciclos `for`)

Nuevas: `gs_tabla_robos_p1`, `gs_tabla_robos_p2`, `gs_tabla_delitos_seleccionados`.
Existentes: `gs_tabla_participacion`, `gs_tabla_ingresos`, `gs_tabla_delitos` (ya no usan `row.es_objetivo`; revisar que no se marque un municipio objetivo).

## Pendientes en los templates

- `demografia.tex.j2`: "El cuadro X presenta…" sin número.
- `demografia.tex.j2`: la tabla "Indicadores de pobreza multidimensional en la región" tiene valores fijos en lugar de variables.
