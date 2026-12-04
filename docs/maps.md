# Mapas

Referencia única para los mapas de los cuadernillos: de dónde salen, cómo se resuelven, cómo se
insertan en el template y qué gobierna su tamaño.

## Los mapas no se insertan con `\includegraphics`

A diferencia de las gráficas, el template **no** referencia el archivo del mapa. El analizer arma el
bloque LaTeX completo y lo pasa como variable de contexto:

```latex
\clearpage
\mapatitulo*{Título del mapa de << ge_municipio >>, << ge_anio_mapa.tema >>}
<< ge_tema_mapa >>
```

La variable trae la llamada a `\mapageo`, que resuelve tamaño y alineación. El título va con la
forma estrellada: `\mapatitulo*` no imprime nada, solo guarda el texto para que lo dibuje `\mapageo`
alineado con el mapa.

## De dónde salen

Todos los mapas son regionales, un PNG por región, en `assets/maps/geografia/` (en `.gitignore`):

| Sección | Variable | Archivo |
|---|---|---|
| Geografía | `ge_<clave>_mapa` | `<tema>/<tema>_<Región>.png` (también `.jpg`, `.jpeg`, `.pdf`) |
| Demografía | `de_mapa_grado_intensidad_migratoria` | `migracion/migracion_<Región>.png` |
| Demografía | `de_mapa_porcentaje_pobreza_multidimensional` | `pobreza/pobreza_<Región>.png` |
| Demografía | `de_mapa_indice_marginacion_municipio` | `marginacion/marginacion_<Región>.png` |
| Historia | `hi_mapa_localizacion` | `mapas_regionales/<slug>.png` |

`<Región>` es el nombre del catálogo tal cual, con espacios y acentos: `Altos Norte`, `Ciénega`,
`Costa-Sierra Occidental`. Por los espacios, la ruta va dentro de `\detokenize`.

Historia usa otro nombre de archivo (`norte`, `altos_n`, `costa_sierra`…): la tabla está en
`REGION_MAP_FILES` de `pipelines/historia/extract.py`.

### Temas de geografía

`TOPIC_FILES` en `pipelines/geografia/helpers/maps.py` mapea la clave corta al tema: `base` →
`mapa_base`, `geo` → `geologia`, `ed` → `edafologia`, y así con los 21 temas.

### Si falta un mapa

Se usa `templates/assets/mapa_placeholder.png`. En geografía, además, `ge_<clave>_mapa_activo` queda
en falso para que el template pueda omitir la sección.

## Versión ligera

De cada mapa se guarda una versión comprimida en `output/maps/<seccion>/.../<clave>.jpg`:

| Parámetro | Valor |
|---|---|
| Alto máximo | 2000 px |
| Calidad JPEG | 82 |
| Transparencia | aplanada sobre blanco |

Se activa con `*_MAPS_QUALITY=draft` en el `.env` de cada sección; con `full` se usa el PNG original.

**El caché se invalida por fecha**: si el original es más reciente que el `.jpg`, se regenera solo.
Antes bastaba con que el `.jpg` existiera, y eso hacía que al recibir mapas nuevos se siguieran
sirviendo los viejos en silencio.

## Tamaño y posición

Dos longitudes de `templates/base.tex.j2` gobiernan la geometría:

| Longitud | Valor | Para qué |
|---|---|---|
| `\mapbleed` | 0.9 cm | Cuánto se extiende el mapa más allá del margen de texto, por lado |
| `\mapheadroom` | 1.6 cm | Espacio reservado para el título sobre el mapa |

El analizer solo emite `\mapageo{<ruta>}`. El macro, en `templates/base.tex.j2`, limita el mapa
**por ancho y por alto**:

```latex
\sbox\mapa@box{\adjustbox{max width=\dimexpr\textwidth+2\mapbleed\relax,
  max height=\dimexpr\textheight-\mapheadroom\relax}{\includegraphics{#1}}}%
\noindent\hspace*{-\mapbleed}%
\makebox[\dimexpr\textwidth+2\mapbleed\relax][c]{%
  \begin{minipage}{\wd\mapa@box}\mapa@titulo\par\usebox\mapa@box\end{minipage}}
```

El límite de altura no es adorno: **la proporción de los mapas varía por municipio**. Los alargados
son más altos y, sin ese tope, no caben junto a su título y se brincan a la página siguiente. Con
Cuautitlán de García Barragán, con relación alto/ancho de 1.2945 contra 1.2063 de Guadalajara, el mapa
resultaba más alto que la caja de página completa: no cabía ni sin título.

El `\makebox` centra el mapa sobre el ancho con sangrado, para que no se recorra cuando se encoge.

**El título va dentro del mismo bloque**, en un `minipage` del ancho real del mapa. Es la razón de
ser del `\sbox`: cuando al mapa lo limita la altura sale más angosto que el recuadro con sangrado, y
un título impreso por su cuenta quedaría alineado al recuadro y no al mapa. Midiéndolo primero, los
dos arrancan en el mismo punto.

Los mapas de demografía usan `\mapafijo[ancho]{ruta}`, que es el mismo `\mapabloque` sin sangrado y
con ancho fijo (`0.95\textwidth` por omisión). También llevan el título dentro del bloque: al ir
centrados a 0.95 del ancho, un título impreso aparte arrancaba en el margen, medio hueco a la
izquierda del mapa.

## Título

`\mapatitulo[sangrado]{texto}` lleva su propio contador, así que la numeración es automática. Lo usa
historia, cuyo mapa ocupa el ancho completo del texto: imprime el título en su lugar.

`\mapatitulo*{texto}` **no imprime nada**: solo avanza el contador y guarda el texto para que lo
dibuje `\mapabloque` (`\mapageo` en geografía, `\mapafijo` en demografía). El `\refstepcounter` corre
igual, así que un `\label` puesto justo después sigue capturando el número.

El título **se parte en dos líneas** cuando no cabe; no se encoge. Por eso `\mapheadroom` reserva
altura para dos renglones. Antes se encogía con `\resizebox`, lo que dejaba los títulos largos de
demografía visiblemente más chicos que los cortos de geografía.

El texto va en `colorTexto` y sin negritas.

## El contador es global

`\themapa` es un solo contador para todo el cuadernillo. El **Mapa 1** es el de localización de
Historia, que también usa `\mapatitulo`; los mapas de Geografía van del 2 al 22 y los de Demografía
del 23 al 25.

Historia arma su bloque en `pipelines/historia/analizer.py` y no aplica sangrado, así que su mapa
arranca en el margen de texto y no 0.9 cm a la izquierda como los de geografía.

## Pie de mapa

Se usa `\tablefooter`, la versión suelta del pie de tabla, sin `\vspace` extra, para que quede a ras de la
imagen. Ver [docs/tables.md](tables.md#pie-de-tabla) para el orden y el formato.

En geografía los pies de mapa están comentados en el template (`%\mapafuente{...}`) porque la fuente
ya aparece en el pie del cuadro correspondiente. Si se reactivan, deben migrarse a las variables
`ge_fuente.<tema>` del catálogo de fuentes, en vez de escribirse a mano.

## Años del título

Los años que aparecen en los títulos de mapa viven en `ANIO_MAPA`, dentro de
`pipelines/geografia/fuentes.py`, y se exponen como `ge_anio_mapa.<mapa>`. Cada entrada apunta a una
cita del catálogo, para que el año siga una sola fuente de verdad; solo el mapa base y el de
temperatura llevan el año como literal, porque el que indicó el área no corresponde a ninguna fuente
declarada.
