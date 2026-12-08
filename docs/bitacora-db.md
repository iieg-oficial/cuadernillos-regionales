# Bitácora de cambios en las bases de datos

Registro de cada carga o cambio de datos en las bases que usa el proyecto. La entrada más reciente va primero.

Cada entrada lleva:

- la fecha;
- la base, el esquema y el servidor;
- el archivo que se cargó y el que reemplaza;
- qué cambió;
- el efecto en la verificación (`just verificar`).

---

## 2026-12-08 (2) — `cuadernillos_geo`: ANP sin Ramsar y con ADVC

- **Base:** `cuadernillos_geo`, esquema `cuadernillos_tab`.
- **Servidor:** localhost:5434, contenedor `iieg_postgres`.
- **Archivo cargado:** `geografia_regional_2026.sql` (versión de las 12:32), la entrega que acompaña a #39.
- **Reemplaza a:** la carga anterior del mismo día (entrada siguiente).
- **Cómo se cargó:**
  - con el mismo procedimiento que la entrada siguiente;
  - el conteo de filas de las 31 tablas es igual al del archivo;
  - antes de cargar se sacó un respaldo del esquema y se exportaron las tablas a CSV para comparar.

### Qué cambió

Solo cambiaron las ANP. Las otras 29 tablas son idénticas, celda por celda.

**Columnas nuevas en `ge_regiones`:**

- `ge_anp_sup_advc`
- `ge_anp_pct_advc`
- `ge_anp_sup_ramsar`
- `ge_anp_pct_ramsar`
- `ge_anp_sup_figuras_conservacion`
- `ge_anp_pct_figuras_conservacion`

**Criterio nuevo:**

- los sitios Ramsar ya no se cuentan como ANP;
- las ADVC certificadas se suman a federal.

**Efecto en `ge_regiones` (región con su clave de `cuadernillos_geo`):**

| Región | Número de ANP | Superficie protegida (ha) | Superficie federal (ha) |
|---|---|---|---|
| Centro (01) | = | = | 28,802 → 28,992 |
| Altos Norte (02) | 6 → 5 | 21,873 → 21,665 | 1,096 → 1,250 |
| Ciénega (04) | 3 → 2 | 18,782 → 16,766 | = |
| Costa-Sierra Occidental (05) | = | = | 243,660 → 250,858 |
| Costa Sur (06) | 17 → 9 | 86,213 → 81,350 | 80,851 → 81,350 |
| Lagunas (07) | 4 → 2 | 15,304 → 1,698 | 1,132 → 1,698 |
| Sierra de Amula (09) | = | = | 65,227 → 65,731 |
| Sur (10) | 7 → 5 | 51,731 → 50,230 | = |
| Sureste (11) | 5 → 4 | 15,725 → 13,412 | = |
| Valles (12) | 6 → 5 | 92,557 → 90,734 | = |

**Otros cambios:**

- En Lagunas el ámbito predominante pasa de "ramsar" a "federal".
- `ge_anp_pct_superficie_protegida_estado` baja de 11.31 a 10.97 % en todas las regiones.
- También cambian los porcentajes y municipios extremos que dependen de estas cifras: `ge_anp_pct_*` y `ge_anp_municipio_*`.
- **`ge_anp_municipios`:** cambian 96 celdas. Se reordena el ranking municipal de protección y humedales; por ejemplo, en Lagunas Atoyac deja de ser el primero (24.74 → 0 % protegido) y pasa San Martín Hidalgo (3.88 %).

### Efecto en la verificación

Con el código de `develop`, que ya incluye #37 y #39, la verificación de geografía en las 12 regiones pasó de 73 DIFF (carga anterior y código anterior) a 55. La baja se debe a los datos nuevos y a las comprobaciones nuevas de #37 y #39. Ya no hay DIFF de ANP ni de acuíferos. Siguen pendientes:

- la precipitación anual;
- la cobertura de sequía, erosión y clima;
- la superficie regional contra la geología.

---

## 2026-12-08 (1) — `cuadernillos_geo`: carga de `geografia_regional_2026.sql`

- **Base:** `cuadernillos_geo`, esquema `cuadernillos_tab`.
- **Servidor:** localhost:5434, contenedor `iieg_postgres`.
- **Archivo cargado:** `geografia_regional_2026.sql`.
- **Reemplaza a:** `db-ant/geografia_regional_2026.sql`, del 4 de noviembre de 2026.
- **Cómo se cargó:** con `psql -v ON_ERROR_STOP=1`.
  - El script es una sola transacción: crea las tablas que falten, valida la estructura y hace upsert por (`clave_region`, `orden`).
  - No borra filas.
  - Después de cargar, el conteo de filas de las 31 tablas es igual al del archivo, así que no quedaron filas viejas.
- **Respaldo previo:** `pg_dump -n cuadernillos_tab -Fc` del esquema antes de la carga.

### Qué cambió

Los dos archivos tienen las mismas 31 tablas `ge_*` con las mismas filas: 12 regiones y 125 municipios. 29 tablas son idénticas, celda por celda.

**Columnas nuevas en `ge_regiones`:**

- `ge_ac_pct_sin_informacion_condicion`
- `ge_ac_pct_sin_informacion_disponibilidad`
- `ge_ac_sup_sin_informacion_condicion`
- `ge_ac_sup_sin_informacion_disponibilidad`

Son la superficie de acuíferos sin información. Con ellas, "con + sin disponibilidad" y "sobreexplotado + no sobreexplotado" suman 100 %. El pipeline todavía no las usa.

**Infraestructura energética (`ge_ie_infraestructura` y `ge_ene_*` de `ge_regiones`).** Los porcentajes se recalcularon sobre el total real de unidades. Antes el denominador incluía unidades que no aparecen en ninguna clase. La clave es la de `cuadernillos_geo`, no la de `regiones.json`.

| Región (clave geo) | Total de unidades: antes → ahora | Variable | Antes | Ahora |
|---|---|---|---|---|
| Centro (01) | 775 → 769 | `ge_ene_porcentaje_predominante` | 69.81 | 70.35 |
| | | `ge_ene_porcentaje_segundo` | 14.71 | 14.82 |
| Altos Sur (03) | 152 → 151 | `ge_ene_porcentaje_predominante` | 65.79 | 66.23 |
| | | `ge_ene_porcentaje_segundo` | 25.00 | 25.17 |
| | | `ge_ene_mayor_unidades_municipales` | 58 | 57 |
| Valles (12) | 84 → 83 | `ge_ene_porcentaje_predominante` | 57.14 | 57.83 |
| | | `ge_ene_porcentaje_segundo` | 26.19 | 26.51 |

En `ge_ie_infraestructura` cambian los porcentajes de las 15 filas de esas tres regiones, de la clase 1 a la 6 en Centro, de la 1 a la 4 en Altos Sur y de la 1 a la 5 en Valles. Las unidades no cambian.

**Sin cambios:**

- precipitación;
- ANP;
- cifras de acuíferos;
- sequía, erosión, clima, suelos y geología;
- uso de suelo, NDVI y NDWI;
- temperatura;
- educación y espacios públicos.

### Efecto en la verificación

La verificación de geografía en las 12 regiones pasó de 76 a 73 DIFF. Los 3 que desaparecen son los de infraestructura energética. Siguen pendientes:

- la precipitación anual, que no cuadra con la suma de los 12 meses;
- la cobertura de sequía y erosión;
- los ámbitos de ANP.

El detalle está en [verificacion-valores.md](verificacion-valores.md).
