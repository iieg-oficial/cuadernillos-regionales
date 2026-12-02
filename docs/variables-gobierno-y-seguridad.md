# Variables de gobierno y seguridad por región

Cómo se calcula cada variable que `pipelines/gobierno_y_seguridad/analizer.py` entrega al template `templates/sections/gobierno_y_seguridad.tex.j2`. Las funciones de agregación (`suma`, `porcentaje`, `variacion_porcentual`, `ranking`, `maximo`) son las de `pipelines/demografia/helpers/regional.py`; las propias de la sección (`minimo`, `tasa`, mapa de subtipos de delito) están en `pipelines/gobierno_y_seguridad/helpers/regional.py`.

## Flujo

1. `extract.py` trae de **los 125 municipios** los delitos (totales por año y por subtipo), la participación, EFIPEM y la población CONAPO; las carpetas por mes solo de los municipios de la región (`cve_municipio = ANY(:cvegeos)`).
2. `Analizer(region)` filtra la región según `assets/catalogs/regiones.json`, suma por región y calcula lugares y totales estatales.
3. Cada base identifica al municipio de forma distinta:

| Base | Clave | Ejemplo (Bolaños) |
|---|---|---|
| Delitos (`cve_municipio`) | `14000 + id` (texto) | `14019` |
| Participación (`municipio_id`) | `int(id)` | `19` |
| EFIPEM (`cve_mun`) | `int(id)` | `19` |
| CONAPO (`cve_mun`) | `int(id)` | `19` |

## Reglas generales

| Concepto | Regla |
|---|---|
| Conteo regional | Suma de los municipios de la región (`0` si no hay carpetas; `\ND` si no hubo datos de la base) |
| Porcentaje | Σ parte / Σ total × 100. Nunca se promedian porcentajes ni tasas municipales |
| Tablas por municipio | Una fila por municipio de la región, en el orden del catálogo (`region.municipios`), sin municipio objetivo |
| Mayor / menor | Máximo y mínimo dentro de la región (`maximo`, `minimo`); en empate gana el primero del catálogo |
| Lugar estatal | Posición entre los 125 municipios; empates comparten lugar. Participación, ingresos propios (%) e ingresos per cápita: 1 = mayor valor. Tasa de delitos (y su variación): **1 = menor valor** (así ya funcionaba a nivel municipal) |

Formato: números con `_fmt` (2 decimales) o `_fmt_int`, sin `%` (el template agrega `\%`). Dato faltante → `\ND`.

## Generales

| Variable | Cálculo |
|---|---|
| `gs_region_nombre` | `region.nombre` |

## Participación electoral

Fuente: `stg_participacion`; se usan las 3 elecciones más recientes.

| Variable | Cálculo |
|---|---|
| `gs_anio_elecciones`, `gs_penultimo_anio_eleccion`, `gs_antepenultimo_anio_eleccion` | Últimos 3 años con elección |
| `gs_municipio_mayor_participacion_regional`, `gs_porc_municipio_mayor_participacion_regional`, `gs_lugar_estatal_mayor_participacion_regional` | Municipio de la región con mayor participación en la última elección, su porcentaje y su lugar entre los 125 |
| `gs_municipio_menor_participacion_regional`, `gs_porc_municipio_menor_participacion_regional`, `gs_lugar_estatal_menor_participacion_regional` | Ídem con el mínimo |

`gs_tabla_participacion`: `pct_*` y `pos_*` (lugar estatal) de cada elección (`antepenultimo`, `penultimo`, `ultimo`).

## Ingresos (EFIPEM)

Fuente: `vw_efipem`, los 2 años más recientes. Ingresos propios = Impuestos + Cuotas y aportaciones de seguridad social + Contribuciones de mejoras + Derechos + Productos + Aprovechamientos. Per cápita = total de ingresos / población CONAPO del mismo año.

| Variable | Cálculo |
|---|---|
| `gs_anio_efipem`, `gs_anio_anterior_efipem` | Último año EFIPEM y el anterior |
| `gs_municipio_mayor_ingresos_propios_region`, `gs_porc_mayor_ingresos_propios_region` | Municipio de la región con mayor % de ingresos propios (propios / total) y ese porcentaje |
| `gs_municipio_menor_ingresos_propios_region`, `gs_porc_menor_ingresos_propios_region` | Ídem con el mínimo |
| `gs_municipio_mayor_ingresos_per_capita_region`, `gs_municipio_menor_ingresos_per_capita_region` | Municipios de la región con mayor y menor ingreso per cápita |

`gs_tabla_ingresos`: `pct_ing_*`, `pc_*` y sus lugares `pos_*`, para el año anterior (`ant`) y el último (`act`). Los municipios sin total de ingresos (p. ej. los de `INCOMPLETE_INGRESOS_PROPIOS`) salen con `\ND` y no participan en mayor/menor ni en los lugares.

## Delitos

Fuente: `vw_delitos_comparables_general`, los 2 últimos años con 12 meses completos. Delitos = Σ `conteo` de todos los tipos.

| Variable | Cálculo |
|---|---|
| `gs_anio_seguridad`, `gs_anio_anterior_seguridad` | Último año completo y el anterior |
| `gs_tasa_delitos_regional` | Σ carpetas de la región / Σ población CONAPO de la región × 100 000 |
| `gs_variacion_porc_tasa_regional` | (tasa regional actual − anterior) / anterior × 100 |
| `gs_municipio_mayor_tasa_delitos`, `gs_lugar_estatal_mayor_tasa` | Municipio de la región con mayor tasa y su lugar estatal (1 = menor tasa, por eso suele ser un lugar alto) |
| `gs_municipio_menor_tasa_delitos`, `gs_tasa_municipio_menor`, `gs_lugar_estatal_menor_tasa` | Ídem con la menor tasa |

`gs_tabla_delitos`: tasa municipal (`valor_*`), variación porcentual y sus lugares estatales (`lugar_*`).

## Carpetas de investigación

| Variable | Cálculo |
|---|---|
| `gs_periodo_carpetas_inicio`, `gs_periodo_carpetas_fin` | Primer y último mes de la ventana de 12 meses más recientes (`octubre de 2025`) |
| `gs_carpetas_region_periodo` | Σ carpetas de la región en esa ventana |
| `gs_grafica_carpetas_de_investigacion_por_mes` | Serie mensual de la Σ regional; sin datos se usa el placeholder |

### Robos

Año `gs_anio_seguridad`. Cada `subtipo_delito` se asigna a una columna (`COLUMNA_POR_SUBTIPO`); los robos que no aparecen en la lista son `otros`.

| Columna (`gs_robos_total_*`, fila `robo_*`) | `subtipo_delito` |
|---|---|
| `casa` | Robo a casa habitación |
| `vehiculo` | Robo de vehículo automotor |
| `transeunte` | Robo a transeúnte en vía pública; Robo a transeúnte en espacio abierto al público |
| `transporte` | Robo en transporte individual; Robo en transporte público colectivo; Robo en transporte público individual |
| `negocio` | Robo a negocio |
| `autopartes` | Robo de autopartes |
| `transportista` | Robo a transportista |
| `bancaria` (fila `robo_banco`) | Robo a institución bancaria |
| `ganado` | Robo de ganado |
| `otros` | Otros robos; Robo de maquinaria (todo `tipo_delito = 'Robo'` restante) |

| Variable | Cálculo |
|---|---|
| `gs_robos_total_region` | Σ de las 10 columnas en la región |
| `gs_porc_robos_region_entidad` | Robos de la región / robos de Jalisco × 100 |
| `gs_subtipo_robo_mayor_1..3`, `gs_subtipo_robo_mayor_1..3_total` | Las 3 columnas con más carpetas en la región, sin contar `otros` (no es un subtipo) |

`gs_tabla_robos_p1` (casa, vehículo, transeúnte, transporte, negocio) y `gs_tabla_robos_p2` (autopartes, transportista, banco, ganado, otros): conteo por municipio.

### Delitos seleccionados

| Columna (`gs_delitos_total_*`, fila) | `subtipo_delito` |
|---|---|
| `homicidio` | Homicidio doloso |
| `feminicidio` | Feminicidio |
| `lesiones` | Lesiones dolosas; Lesiones culposas |
| `violencia` | Violencia familiar |
| `violacion` | Violación simple; Violación equiparada |
| `abuso` | Abuso sexual; Acoso sexual |

| Variable | Cálculo |
|---|---|
| `gs_homicidios_region`, `gs_feminicidios_region`, `gs_lesiones_region`, `gs_violencia_familiar_region` | Σ regional de la columna (igual a `gs_delitos_total_*`) |
| `gs_porc_homicidios_region_estatal`, `gs_porc_feminicidios_region_estatal`, `gs_porc_lesiones_region_estatal`, `gs_porc_violencia_familiar_region_estatal` | Σ regional / Σ de Jalisco × 100 |

`gs_tabla_delitos_seleccionados`: conteo por municipio de las 6 columnas.
