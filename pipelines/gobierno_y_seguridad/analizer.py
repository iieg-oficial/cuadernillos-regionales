from pathlib import Path

from core.constants import ND
from core.pipelines.stage import Stage
from core.utils.logger import Logger
from core.utils.regions import Region
from pipelines.demografia.helpers.regional import (
    maximo,
    porcentaje,
    ranking,
    suma,
    variacion_porcentual,
)
from pipelines.gobierno_y_seguridad.charts.incidencia import grafica_carpetas_por_mes
from pipelines.gobierno_y_seguridad.helpers.aggregate import aggregate
from pipelines.gobierno_y_seguridad.helpers.regional import (
    COLUMNAS_ROBO,
    COLUMNAS_SELECCIONADAS,
    acumular_columnas,
    minimo,
    tasa,
    total_columnas,
)

MAPA_PLACEHOLDER = Path("templates/assets/mapa_placeholder.png")
CHARTS_DIR = Path("output/charts")

MESES = {
    1: "enero",
    2: "febrero",
    3: "marzo",
    4: "abril",
    5: "mayo",
    6: "junio",
    7: "julio",
    8: "agosto",
    9: "septiembre",
    10: "octubre",
    11: "noviembre",
    12: "diciembre",
}

CONCEPTOS_PROPIOS = {
    "Impuestos",
    "Cuotas y Aportaciones de Seguridad Social",
    "Contribuciones de Mejoras",
    "Derechos",
    "Productos",
    "Aprovechamientos",
}

# Nombre del subtipo de robo tal como aparece en el texto del template
NOMBRE_ROBO = {
    "casa": "robo a casa habitación",
    "vehiculo": "robo de vehículo automotor",
    "transeunte": "robo a transeúnte",
    "transporte": "robo en transporte",
    "negocio": "robo a negocio",
    "autopartes": "robo de autopartes",
    "transportista": "robo a transportista",
    "bancaria": "robo a institución bancaria",
    "ganado": "robo de ganado",
}

# Columna de la tabla de robos -> clave de la fila en el template
FILA_ROBO = {"bancaria": "banco"}


def _fmt(value, decimals=2) -> str:
    if value is None:
        return ND
    return f"{round(value, decimals):,.{decimals}f}".replace(",", r"\,")


def _fmt_int(value) -> str:
    if value is None:
        return ND
    return f"{int(value):,}".replace(",", r"\,")


def _dato(fila, campo, fmt=_fmt) -> str:
    return fmt(fila[campo]) if fila else ND


def _clave(cve_mun: int) -> str:
    return f"14{cve_mun:03d}"


def _grafica_placeholder(caption: str) -> str:
    return (
        "\\begin{figure}[H]\n"
        "\\refstepcounter{grafica}%\n"
        "{\\color{colorTexto}Gráfica \\thegrafica}\\\\\n"
        f"{{\\color{{colorTexto}}\\textbf{{{caption}}}}}\n"
        "\\vspace{0.3cm}\n\n"
        f"\\centering\n\\includegraphics[width=\\textwidth]{{{MAPA_PLACEHOLDER}}}\n"
        "\\end{figure}"
    )


def _grafica_latex(path, titulo, fuente):
    return (
        "\\begin{figure}[H]\n"
        "\\refstepcounter{grafica}%\n"
        "{\\color{colorTexto}Gráfica \\thegrafica}\\\\\n"
        f"{{\\color{{colorTexto}}\\textbf{{{titulo}}}}}\n"
        "\\vspace{0.3cm}\n\n"
        f"\\includegraphics[width=1.0\\textwidth]{{{path}}}\n\n"
        f"{{\\color{{colorTexto}}\\footnotesize {fuente}}}\n"
        "\\end{figure}"
    )


def _extremos(ctx, filas, campo, nombres, fmt=_fmt):
    """Escribe en ctx los datos del municipio mayor y menor de la región.

    `nombres` = {"mayor": {variable: campo, ...}, "menor": {...}}; el campo
    "municipio" se escribe como texto y los "lugar*" como enteros.
    """
    for lado, fila in (
        ("mayor", maximo(filas, campo)),
        ("menor", minimo(filas, campo)),
    ):
        for variable, c in nombres[lado].items():
            if c == "municipio":
                ctx[variable] = _dato(fila, c, str)
            else:
                ctx[variable] = _dato(
                    fila, c, _fmt_int if c.startswith("lugar") else fmt
                )


# ------------------------------------------------------------ participación


def _participacion(region: Region, participacion: list[dict]) -> dict:
    anios = sorted({r["anio"] for r in participacion}, reverse=True)
    anio_ultimo = anios[0] if len(anios) >= 1 else 2024
    anio_penultimo = anios[1] if len(anios) >= 2 else 2021
    anio_antepenultimo = anios[2] if len(anios) >= 3 else 2018

    by_anio: dict = {}
    for r in participacion:
        by_anio.setdefault(r["anio"], {})[r["municipio_id"]] = r["pct"]
    # Lugar estatal entre los 125 municipios (1 = mayor participación)
    lugares = {a: ranking(by_anio.get(a, {})) for a in by_anio}

    filas = []
    for m in region.municipios:
        mid = int(m["id"])
        fila = {"clave": _clave(mid), "municipio": m["municipio"]}
        for anio, prefijo in (
            (anio_antepenultimo, "antepenultimo"),
            (anio_penultimo, "penultimo"),
            (anio_ultimo, "ultimo"),
        ):
            fila[f"pct_{prefijo}"] = _fmt(by_anio.get(anio, {}).get(mid))
            fila[f"pos_{prefijo}"] = _fmt_int(lugares.get(anio, {}).get(mid))
        filas.append(fila)

    ultimos = [
        {
            "municipio": m["municipio"],
            "pct": by_anio.get(anio_ultimo, {}).get(int(m["id"])),
            "lugar": lugares.get(anio_ultimo, {}).get(int(m["id"])),
        }
        for m in region.municipios
    ]
    ctx = {
        "gs_anio_elecciones": anio_ultimo,
        "gs_penultimo_anio_eleccion": anio_penultimo,
        "gs_antepenultimo_anio_eleccion": anio_antepenultimo,
        "gs_tabla_participacion": filas,
    }
    _extremos(
        ctx,
        ultimos,
        "pct",
        {
            "mayor": {
                "gs_municipio_mayor_participacion_regional": "municipio",
                "gs_porc_municipio_mayor_participacion_regional": "pct",
                "gs_lugar_estatal_mayor_participacion_regional": "lugar",
            },
            "menor": {
                "gs_municipio_menor_participacion_regional": "municipio",
                "gs_porc_municipio_menor_participacion_regional": "pct",
                "gs_lugar_estatal_menor_participacion_regional": "lugar",
            },
        },
    )
    return ctx


# ----------------------------------------------------------------- ingresos


def _ingresos_por_municipio(ingresos_raw: list[dict]) -> dict:
    """{(cve_mun, anio): {"total", "propios"}} desde las filas de EFIPEM."""
    data: dict = {}
    for r in ingresos_raw:
        entry = data.setdefault((r["cve_mun"], r["anio"]), {"total": 0, "propios": 0})
        if r["clasificador"] == "Tema":
            entry["total"] = r["valor"]
        elif r["concepto"] in CONCEPTOS_PROPIOS:
            entry["propios"] += r["valor"]
    return data


def _ingresos(region, ingresos_raw, poblacion, anio, anio_anterior) -> dict:
    pob_map = {(r["cve_mun"], r["anio"]): r["total"] for r in poblacion}
    data = _ingresos_por_municipio(ingresos_raw)

    def metricas(cve_mun, a):
        v = data.get((cve_mun, a))
        if not v or not v["total"]:
            return {"pct": None, "pc": None}
        pob = pob_map.get((cve_mun, a))
        return {
            "pct": porcentaje(v["propios"], v["total"]),
            "pc": v["total"] / pob if pob else None,
        }

    # Lugares estatales entre los 125 municipios (1 = mayor valor)
    cves = {c for c, _ in data}
    lugares = {
        (a, k): ranking({c: metricas(c, a)[k] for c in cves})
        for a in (anio_anterior, anio)
        for k in ("pct", "pc")
    }

    filas = []
    for m in region.municipios:
        mid = int(m["id"])
        fila = {"clave": _clave(mid), "municipio": m["municipio"]}
        for a, sufijo in ((anio_anterior, "ant"), (anio, "act")):
            for k, campo, campo_pos in (
                ("pct", f"pct_ing_{sufijo}", f"pos_ing_{sufijo}"),
                ("pc", f"pc_{sufijo}", f"pos_pc_{sufijo}"),
            ):
                fila[campo] = _fmt(metricas(mid, a)[k])
                fila[campo_pos] = _fmt_int(lugares[(a, k)].get(mid))
        filas.append(fila)

    actuales = [
        {"municipio": m["municipio"], **metricas(int(m["id"]), anio)}
        for m in region.municipios
    ]
    ctx = {
        "gs_anio_efipem": anio or ND,
        "gs_anio_anterior_efipem": anio_anterior or ND,
        "gs_tabla_ingresos": filas,
    }
    _extremos(
        ctx,
        actuales,
        "pct",
        {
            "mayor": {
                "gs_municipio_mayor_ingresos_propios_region": "municipio",
                "gs_porc_mayor_ingresos_propios_region": "pct",
            },
            "menor": {
                "gs_municipio_menor_ingresos_propios_region": "municipio",
                "gs_porc_menor_ingresos_propios_region": "pct",
            },
        },
    )
    _extremos(
        ctx,
        actuales,
        "pc",
        {
            "mayor": {"gs_municipio_mayor_ingresos_per_capita_region": "municipio"},
            "menor": {"gs_municipio_menor_ingresos_per_capita_region": "municipio"},
        },
    )
    return ctx


# ------------------------------------------------------------------ delitos


def _delitos(region, conteo, pob_map, anio_anterior, anio) -> dict:
    # Tasa y lugar estatal de cada municipio (1 = menor tasa, como hasta ahora)
    munis = {
        int(m["cvegeo"][2:]): m for m in aggregate(conteo, anio_anterior, anio, pob_map)
    }
    for campo, campo_lugar in (
        ("valor_anterior", "lugar_anterior"),
        ("valor_actual", "lugar_actual"),
        ("variacion", "lugar_variacion"),
    ):
        lugares = ranking({c: m[campo] for c, m in munis.items()}, descendente=False)
        for c, m in munis.items():
            m[campo_lugar] = lugares.get(c)

    filas = []
    for m in region.municipios:
        mid = int(m["id"])
        d = munis.get(mid, {})
        filas.append(
            {
                "clave": _clave(mid),
                "municipio": m["municipio"],
                **{
                    k: (_fmt_int if k.startswith("lugar") else _fmt)(d.get(k))
                    for k in (
                        "valor_anterior",
                        "lugar_anterior",
                        "valor_actual",
                        "lugar_actual",
                        "variacion",
                        "lugar_variacion",
                    )
                },
            }
        )

    # Tasa regional: Σ carpetas / Σ población (nunca promedio de tasas)
    cve_muns = [int(m["id"]) for m in region.municipios]
    carpetas: dict = {}
    for r in conteo:
        carpetas.setdefault(int(r["anio"]), {})[int(r["cvegeo"][2:])] = r["total"]

    def tasa_regional(a):
        return tasa(
            suma(carpetas.get(a, {}).get(c) for c in cve_muns),
            suma(pob_map.get((c, a)) for c in cve_muns),
        )

    actual = tasa_regional(anio)
    ctx = {
        "gs_anio_seguridad": anio,
        "gs_anio_anterior_seguridad": anio_anterior,
        "gs_tasa_delitos_regional": _fmt(actual),
        "gs_variacion_porc_tasa_regional": _fmt(
            variacion_porcentual(actual, tasa_regional(anio_anterior))
        ),
        "gs_tabla_delitos": filas,
    }
    en_region = [
        {"municipio": m["municipio"], **munis[int(m["id"])]}
        for m in region.municipios
        if int(m["id"]) in munis
    ]
    _extremos(
        ctx,
        en_region,
        "valor_actual",
        {
            "mayor": {
                "gs_municipio_mayor_tasa_delitos": "municipio",
                "gs_lugar_estatal_mayor_tasa": "lugar_actual",
            },
            "menor": {
                "gs_municipio_menor_tasa_delitos": "municipio",
                "gs_tasa_municipio_menor": "valor_actual",
                "gs_lugar_estatal_menor_tasa": "lugar_actual",
            },
        },
    )
    return ctx


# ------------------------------------------------- robos y delitos selecc.


def _robos_y_seleccionados(region, conteo_subtipo) -> dict:
    por_mun = acumular_columnas(conteo_subtipo)
    cve_muns = [int(m["id"]) for m in region.municipios]
    todos = list(por_mun)
    columnas = COLUMNAS_ROBO + COLUMNAS_SELECCIONADAS
    region_tot = total_columnas(por_mun, cve_muns, columnas)
    estatal_tot = total_columnas(por_mun, todos, columnas)
    hay_datos = bool(conteo_subtipo)

    def fmt_n(valor):
        return _fmt_int(valor) if hay_datos else ND

    def tabla(cols, claves_fila):
        return [
            {
                "clave": _clave(int(m["id"])),
                "municipio": m["municipio"],
                **{
                    clave: fmt_n(por_mun.get(int(m["id"]), {}).get(col, 0))
                    for col, clave in zip(cols, claves_fila)
                },
            }
            for m in region.municipios
        ]

    robos_region = sum(region_tot[c] for c in COLUMNAS_ROBO)
    robos_estatal = sum(estatal_tot[c] for c in COLUMNAS_ROBO)
    principales = sorted(NOMBRE_ROBO, key=lambda c: -region_tot[c])[:3]

    ctx = {
        "gs_robos_total_region": fmt_n(robos_region),
        "gs_porc_robos_region_entidad": _fmt(
            porcentaje(robos_region, robos_estatal) if hay_datos else None
        ),
        "gs_tabla_robos_p1": tabla(
            COLUMNAS_ROBO[:5], ["robo_" + c for c in COLUMNAS_ROBO[:5]]
        ),
        "gs_tabla_robos_p2": tabla(
            COLUMNAS_ROBO[5:],
            ["robo_" + FILA_ROBO.get(c, c) for c in COLUMNAS_ROBO[5:]],
        ),
        "gs_tabla_delitos_seleccionados": tabla(
            COLUMNAS_SELECCIONADAS, COLUMNAS_SELECCIONADAS
        ),
    }
    for i, col in enumerate(principales, start=1):
        ctx[f"gs_subtipo_robo_mayor_{i}"] = NOMBRE_ROBO[col] if hay_datos else ND
        ctx[f"gs_subtipo_robo_mayor_{i}_total"] = fmt_n(region_tot[col])
    for col in COLUMNAS_ROBO:
        ctx[f"gs_robos_total_{col}"] = fmt_n(region_tot[col])
    for col in COLUMNAS_SELECCIONADAS:
        ctx[f"gs_delitos_total_{col}"] = fmt_n(region_tot[col])
    for col, nombre in (
        ("homicidio", "homicidios"),
        ("feminicidio", "feminicidios"),
        ("lesiones", "lesiones"),
        ("violencia", "violencia_familiar"),
    ):
        ctx[f"gs_{nombre}_region"] = fmt_n(region_tot[col])
        ctx[f"gs_porc_{nombre}_region_estatal"] = _fmt(
            porcentaje(region_tot[col], estatal_tot[col]) if hay_datos else None
        )
    return ctx


# ---------------------------------------------------------------- carpetas


def _etiqueta_mes(fila) -> str:
    return f"{MESES[int(fila['mes'])]} de {int(fila['anio'])}"


def _carpetas(region, carpetas_por_mes) -> dict:
    if not carpetas_por_mes:
        Logger.warning(
            f"Gobierno y Seguridad: región {region.clave} sin carpetas de "
            "investigación registradas"
        )
        return {
            "gs_periodo_carpetas_inicio": ND,
            "gs_periodo_carpetas_fin": ND,
            "gs_carpetas_region_periodo": ND,
            "gs_grafica_carpetas_de_investigacion_por_mes": _grafica_placeholder(
                f"Carpetas de investigación abiertas por mes. {region.nombre}"
            ),
        }

    serie = sorted(carpetas_por_mes, key=lambda r: (r["anio"], r["mes"]))
    inicio, fin = _etiqueta_mes(serie[0]), _etiqueta_mes(serie[-1])
    ruta = CHARTS_DIR / region.clave / "gs_carpetas_mes.png"
    grafica_carpetas_por_mes(serie, ruta)
    return {
        "gs_periodo_carpetas_inicio": inicio,
        "gs_periodo_carpetas_fin": fin,
        "gs_carpetas_region_periodo": _fmt_int(suma(r["total"] for r in serie)),
        "gs_grafica_carpetas_de_investigacion_por_mes": _grafica_latex(
            ruta,
            "Cantidad de carpetas de investigación por mes, en la región "
            f"{region.nombre} de {inicio} a {fin}",
            "Fuente: SESNSP. Incidencia delictiva del fuero común "
            f"de {inicio} a {fin}.",
        ),
    }


class Analizer(Stage):
    def __init__(self, region: Region):
        self.region = region

    def execute(self, input_data: dict) -> dict:
        Logger.info("Gobierno y Seguridad: procesando indicadores")
        region = self.region
        anio_actual = input_data.get("anio_actual", 2024)
        anio_anterior = input_data.get("anio_anterior", 2023)
        poblacion = input_data.get("poblacion", [])
        pob_map = {(r["cve_mun"], r["anio"]): r["total"] for r in poblacion}

        ctx = {"gs_region_nombre": region.nombre}
        ctx.update(_participacion(region, input_data.get("participacion", [])))
        ctx.update(
            _ingresos(
                region,
                input_data.get("ingresos_raw", []),
                poblacion,
                input_data.get("anio_efipem"),
                input_data.get("anio_anterior_efipem"),
            )
        )
        ctx.update(
            _delitos(
                region,
                input_data.get("conteo_municipio_anio", []),
                pob_map,
                anio_anterior,
                anio_actual,
            )
        )
        ctx.update(_robos_y_seleccionados(region, input_data.get("conteo_subtipo", [])))
        ctx.update(_carpetas(region, input_data.get("carpetas_por_mes", [])))

        Logger.info("Gobierno y Seguridad: análisis completo")
        return ctx
