# Verificación de valores contra la base de datos

Reporte de la verificación del 7 de diciembre de 2026 (#32, #33). Compara los valores que genera el pipeline de cada sección contra consultas SQL independientes: las sumas, porcentajes y lugares se calculan en la base, sin usar las queries ni los analizers del pipeline.

Geografía se volvió a verificar el 8 de diciembre de 2026, después de cargar la versión nueva de `geografia_regional_2026.sql` en `cuadernillos_geo` y con los cambios de #37 y #39 (#40). Los cambios de datos están en [bitacora-db.md](bitacora-db.md).

## Cómo correrlo

```bash
just verificar 01                      # las cuatro secciones de una región
uv run python -m scripts.verificar_region --region 01 --seccion geografia
```

Necesita la VPN. Imprime una tabla por variable con el valor del cuadernillo, el de la BD y el estado:

- **OK**: coinciden con la precisión que muestra el cuadernillo.
- **DIFF**: no coinciden.
- **N/D-consistente**: no hay dato ni en el cuadernillo ni en la BD.

Sale con código 1 si hay algún DIFF. El código vive en `scripts/verificar_region.py` y `scripts/verificacion/`.

Historia y directorio municipal no se verifican porque no usan base de datos.

## Resultado general

El pipeline no tiene errores de cálculo. Las diferencias que quedan son inconsistencias de los datos fuente o empates por redondeo.

| Sección | Valores revisados (12 regiones) | DIFF | Causa de los DIFF |
|---|---|---|---|
| Demografía | 6,053 | 0 | — |
| Economía | 7,219 | 0 | — |
| Gobierno y seguridad | 5,244 | 2 | Empates por redondeo |
| Geografía | 16,883 | 55 | Inconsistencias en `cuadernillos_geo` |

Los N/D-consistente tienen causas conocidas:

- **Economía:** VACB, porque los censos económicos no tienen datos de Jalisco (#24).
- **Gobierno:** ingresos EFIPEM 2025 (#28).
- **Geografía:** falta el archivo de vientos `viento_era5_2025.json`.

### Qué se revisa

- **Demografía:**
  - población 2010, 2015 y 2020;
  - sexo, peso estatal y lugar entre regiones;
  - variaciones y municipios más poblados;
  - intensidad migratoria 2010 y 2020;
  - pobreza: escalares, los 15 indicadores y la tabla municipal con lugar regional;
  - marginación.
- **Economía:**
  - DENUE: total, sectores, lugar entre regiones y tablas;
  - IMSS: totales, municipios y grupos;
  - producción agrícola y pecuaria.
- **Gobierno y seguridad:**
  - participación electoral con lugares estatales;
  - ingresos EFIPEM: propios y per cápita;
  - tasas de delitos con población CONAPO;
  - robos y delitos seleccionados;
  - carpetas.
- **Geografía:**
  - que los municipios de cada región en la BD sean los de `regiones.json`;
  - que cada valor de `ge_regiones` y de las tablas de detalle pase igual al cuadernillo;
  - que lo regional cuadre con el detalle municipal.

## Pendientes que requieren decisión

1. **EFIPEM toma 2025 como año actual con solo 40 de 125 municipios.**

   | Año | Municipios con "Total de ingresos" |
   |---|---|
   | 2022 | 122 |
   | 2023 | 116 |
   | 2024 | 112 |
   | 2025 | 40 |

   Por eso la mayor parte de `gs_tabla_ingresos` sale N/D y los lugares estatales se calculan entre 40 municipios. La documentación menciona un filtro `INCOMPLETE_INGRESOS_PROPIOS` que no está en el código. Propuesta: usar 2024 y 2023 (#28).

2. **La precipitación anual no cuadra con la suma de los 12 meses.** Pasa en las 12 regiones: `ge_p_acumulada_anual` (igual a `ge_pp_media_anual`) es de 3 a 11 % menor que la suma de `ge_pp_med_ene..dic`. En Centro la suma mensual incluso supera `ge_pp_max_anual`. La tabla de precipitación muestra la fila "Anual" junto a meses que suman otra cifra. Lo debe corregir quien prepara `cuadernillos_geo`. Las dos cargas del 8 de diciembre no lo corrigieron: las cifras siguen iguales.

   | Región | Anual | Suma mensual | Máximo anual |
   |---|---|---|---|
   | Altos Norte | 567.72 | 592.05 | 677.76 |
   | Altos Sur | 679.20 | 739.47 | 749.89 |
   | Centro | 747.52 | 813.64 | 792.49 |
   | Ciénega | 705.89 | 791.06 | 774.60 |
   | Costa-Sierra Occidental | 1,116.67 | 1,157.33 | 1,340.39 |
   | Costa Sur | 1,001.69 | 1,024.19 | 1,109.73 |
   | Lagunas | 751.58 | 819.15 | 829.32 |
   | Norte | 681.21 | 744.64 | 882.15 |
   | Sierra de Amula | 851.63 | 892.00 | 1,021.85 |
   | Sur | 808.42 | 854.63 | 1,006.51 |
   | Sureste | 754.46 | 822.07 | 819.20 |
   | Valles | 822.76 | 896.06 | 931.72 |

## Detalles de los datos (no son errores del pipeline)

- **Cobertura de superficies.** Las categorías de sequía (`ge_ds_categorias`, 12 regiones), erosión efectiva (`ge_er_categorias`) y erosión potencial (`ge_ee_categorias`, 7 regiones cada una) suman entre 0.1 y 3.1 % menos que el área de la región, por la cobertura del ráster. Sus porcentajes están calculados sobre el área regional completa, así que no suman 100.
- **Clasificaciones climáticas.** En Costa Sur y Costa-Sierra Occidental, `ge_cl_clasificaciones` suma alrededor de 0.15 % menos que el área de la región, también por la cobertura del ráster.
- **Acuíferos.** La superficie sin información viene en `ge_ac_{pct,sup}_sin_informacion_{disponibilidad,condicion}` y el cuadernillo la muestra (#37). Con ella las categorías suman 100 %.
- **ANP.** Desde la carga del 8 de diciembre, los sitios Ramsar no cuentan como ANP y las ADVC certificadas entran en federal (`ge_anp_{sup,pct}_{advc,ramsar,figuras_conservacion}`, #39). Federal + estatal + municipal puede superar `ge_anp_superficie_protegida_ha` porque las áreas se traslapan; ambas superficies son uniones geométricas. La verificación comprueba relaciones válidas (ADVC ≤ federal, ANP ≤ suma de ámbitos, ANP y Ramsar ≤ figuras de conservación ≤ ANP + Ramsar, y ninguna unión supera la superficie regional) en lugar de exigir una suma exacta.
- **Infraestructura energética.** Corregida en la carga del 8 de diciembre: los porcentajes de Centro, Altos Sur y Valles ya se calculan sobre las unidades de la tabla.
- **Superficie regional.** `ge_dg_superficie_region_km2` difiere en torno al 0.01 % de la suma de la capa de geología; por ejemplo, Altos Norte da 8,554.24 contra 8,553.37 km².
- **Lugares de delitos en Costa Sur.** La Huerta (8.48) y Villa Purificación (7.99) empatan con otro municipio cuando la variación se redondea a 2 decimales. El pipeline les da el mismo lugar y el SQL sin redondear los separa por uno. En la tabla se ven iguales.
- **Asegurados IMSS sin sector.** Los registros sin `sector_economico_4` son todos `no_trabajadores` (`ta = 0`): 633,798 de 2,692,241 en Jalisco al corte del 30 de septiembre de 2026. El pipeline hace bien en excluirlos; el total de trabajadores asegurados es la suma de `ta`.

## Puntos a revisar en el código

- **Hacinamiento en marginación.** `pct_hacinamiento` lee `prom_ocup_por_cuarto`. Por el nombre sería un promedio de ocupantes, pero el valor parece porcentaje (41.58 en Bolaños). Hay que confirmar qué contiene la columna.
- **Variación de delitos.** Cuando la tasa anterior es 0 o falta, `aggregate()` pone 0.00 y la regla documentada dice N/D. Hoy no ocurre en ningún municipio.
- **Errores de conexión silenciosos.** Los `Extract` de economía y gobierno capturan cualquier error de conexión y continúan con datos vacíos. Si se cae la VPN, el cuadernillo sale con N/D sin error; el script de verificación sí lo detecta como DIFF.
- **Participación electoral.** Filtra solo por `municipio_id`, sin `entidad_id`. Hoy no afecta porque `stg_participacion` solo tiene Jalisco.

## Lo que no cubre la verificación

- **Geografía:**
  - los valores estatales (`*_estado`, `ge_dg_porcentaje_superficie_estatal`);
  - los municipios extremos de superficie, altitud, educación, salud, energía, cuencas y acuíferos, porque la BD no tiene detalle municipal para ellos.
- Las gráficas, los mapas y los textos estatales `de_jal_*`.
- Las listas de municipios excluidos en agrícola y pecuaria (`INCOMPLETE_AGRICOLA`, `INCOMPLETE_PECUARIA`), que el script toma de `core.constants`.
- Las etiquetas de la serie mensual de carpetas: solo se verifican el periodo y el total.
