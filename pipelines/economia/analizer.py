from pathlib import Path

from core.constants import INCOMPLETE_AGRICOLA, INCOMPLETE_PECUARIA, ND
from core.pipelines.stage import Stage
from core.utils.logger import Logger
from core.utils.regions import Region, get_all_regions
from pipelines.demografia.helpers.regional import (
    maximo,
    porcentaje,
    ranking,
    suma,
    variacion,
    variacion_porcentual,
)
from pipelines.economia.charts.produccion import grafica_produccion
from pipelines.economia.helpers.regional import (
    serie_anual,
    suma_por,
    valores_en_anio,
)

MAPA_PLACEHOLDER = (
    "\\includegraphics[width=\\textwidth]{templates/assets/mapa_placeholder.png}"
)

CHARTS_DIR = Path("output/charts")

ANIO_CE = 2024
ANIO_CE_ANTERIOR = 2019

MESES = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]

RANGOS_ORDEN = [
    "0 a 5 personas",
    "6 a 10 personas",
    "11 a 30 personas",
    "31 a 50 personas",
    "51 a 100 personas",
    "101 a 250 personas",
    "251 y más personas",
]

RANGO_KEYS = ["r0a5", "r6a10", "r11a30", "r31a50", "r51a100", "r101a250", "r251mas"]

NOTA_PECUARIA = (
    "Se presenta el valor total de la producción de carne en canal, leche, "
    "huevo para plato, miel, cera y lana. No se contempla el valor de "
    "producción de ganado en pie."
)

TOP_SUBSECTORES_TABLA = 9


def _fmt(value, decimals=2) -> str:
    if value is None:
        return ND
    return f"{round(value, decimals):,.{decimals}f}".replace(",", r"\,")


def _fmt_int(value) -> str:
    if value is None:
        return ND
    return f"{int(value):,}".replace(",", r"\,")


def _grafica_latex(path, region, tipo, datos, nota=None):
    n = min(6, len(datos))
    ultimos = datos[-n:]
    anio_ini = ultimos[0]["anio"]
    anio_fin = ultimos[-1]["anio"]
    titulo = (
        f"Valor de la producción {tipo} de la región "
        f"{region}, {anio_ini}-{anio_fin} (millones de pesos)"
    )
    return (
        "\\begin{figure}[H]\n"
        "\\refstepcounter{grafica}%\n"
        "{\\color{colorTexto}Gráfica \\thegrafica}\\\\\n"
        f"{{\\color{{colorTexto}}\\textbf{{{titulo}}}}}\n"
        "\\vspace{0.3cm}\n\n"
        f"\\includegraphics[width=0.95\\textwidth]{{{path}}}\n"
        "\\end{figure}\n"
        "\\tablefooter{"
        + (f"Nota: & {nota}\\\\\n" if nota else "")
        + "Fuente: & SADER. "
        f"Datos abiertos de la DGSIAP, {anio_ini}--{anio_fin}.}}"
    )


# ---------------------------------------------------------------- DENUE


def _clave_rango(rango: str) -> str | None:
    for desc, key in zip(RANGOS_ORDEN, RANGO_KEYS):
        if desc.lower() in rango.lower() or rango.lower() in desc.lower():
            return key
    return None


def _acumular_denue(filas: list[dict], campo: str) -> dict:
    """{valor de `campo`: {rango: unidades, "total": unidades}}."""
    acc: dict = {}
    for f in filas:
        d = acc.setdefault(f[campo], dict.fromkeys([*RANGO_KEYS, "total"], 0))
        if (key := _clave_rango(f["rango_personal"])) is not None:
            d[key] += f["total"]
        d["total"] += f["total"]
    return acc


def _fila_denue(campo: str, etiqueta: str, datos: dict, total_region: int) -> dict:
    return {
        campo: etiqueta,
        **{k: _fmt_int(datos[k]) for k in RANGO_KEYS},
        "total": _fmt_int(datos["total"]),
        "pct_total": _fmt(porcentaje(datos["total"], total_region)),
    }


# ----------------------------------------------------------------- VACB


def _vacb_por_codigo(filas: list[dict]) -> dict:
    """{codigo: {"subsector", "vacb"}} con el VACB sumado en la región."""
    nombres = {f["codigo"]: f["subsector"] for f in filas}
    sumas = suma_por(filas, "codigo", "vacb")
    return {c: {"subsector": nombres[c], "vacb": v} for c, v in sumas.items()}


def _a_real(valor, factor):
    return valor * factor if valor is not None and factor else None


def _valores_vacb(anterior, actual, total_actual, factor, campo_pct) -> dict:
    real = _a_real(actual, factor)
    return {
        "vacb_anterior": _fmt(anterior),
        "vacb_actual": _fmt(actual),
        "vacb_real": _fmt(real),
        campo_pct: _fmt(porcentaje(actual, total_actual)),
        "var_pct": _fmt(variacion_porcentual(real, anterior)),
    }


# ----------------------------------------------------------------- IMSS


def _norm_grupo(nombre):
    return nombre.lower().replace("ind eléctrica", "ind. eléctrica")


def _cap_grupo(nombre):
    s = _norm_grupo(nombre)
    return s[:1].upper() + s[1:]


def _valores_imss(t0, t1, total_t0) -> dict:
    return {
        "pct_part": _fmt(porcentaje(t0, total_t0)),
        "var_nominal": _fmt_int(variacion(t0, t1)),
        "var_pct": _fmt(variacion_porcentual(t0, t1)),
    }


# ---------------------------------------------------------- agropecuario


def _tabla_agro(region, actual: dict, anterior: dict, total_actual) -> list[dict]:
    filas = []
    for m in region.municipios:
        cve = int(m["id"])
        act, ant = actual.get(cve), anterior.get(cve)
        filas.append(
            {
                "municipio": m["municipio"],
                "anterior": _fmt(ant),
                "actual": _fmt(act),
                "distribucion": _fmt(porcentaje(act, total_actual)),
                "var_nominal": _fmt(variacion(act, ant)),
                "var_pct": _fmt(variacion_porcentual(act, ant)),
            }
        )
    return filas


class Analizer(Stage):
    def __init__(self, region: Region):
        self.region = region

    def execute(self, input_data: dict) -> dict:
        Logger.info("Economía: procesando indicadores")
        region = self.region
        cve_muns = {int(m["id"]) for m in region.municipios}
        ctx = {"ec_region_nombre": region.nombre}

        self._denue(ctx, input_data, cve_muns)
        self._vacb(ctx, input_data)
        self._imss(ctx, input_data)
        self._agropecuario(ctx, input_data, cve_muns)

        Logger.info("Economía: análisis completo")
        return ctx

    def _denue(self, ctx, datos, cve_muns):
        region = self.region
        filas = datos.get("denue_filas", [])
        ultima_act = datos.get("ultima_actualizacion_denue")
        ctx["ec_anio_denue"] = ultima_act.year if ultima_act else ND
        ctx["ec_anio_pasado_denue"] = ultima_act.year - 1 if ultima_act else ND

        # Lugar entre las 12 regiones y total estatal con los 125 municipios
        total_mun = suma_por(filas, "cve_mun", "total")
        total_regiones = {
            r.clave: suma(total_mun.get(int(m["id"])) for m in r.municipios)
            for r in get_all_regions()
        }
        total_estatal = suma(total_regiones.values())

        filas_region = [f for f in filas if f["cve_mun"] in cve_muns]
        por_sector = _acumular_denue(filas_region, "sector")
        por_mun = _acumular_denue(filas_region, "cve_mun")
        total_region = total_regiones[region.clave]

        ctx["ec_numero_ue_region"] = _fmt_int(total_region)
        ctx["ec_unidades_economicas"] = _fmt_int(total_region)
        ctx["ec_porc_ue_region"] = _fmt(porcentaje(total_region, total_estatal))
        rank = ranking(total_regiones).get(region.clave)
        ctx["ec_rank_ue_region"] = str(rank) if rank else ND

        ctx["ec_tabla_denue"] = [
            _fila_denue("sector", sector, d, total_region)
            for sector, d in sorted(por_sector.items())
        ]
        vacio = dict.fromkeys([*RANGO_KEYS, "total"], 0)
        ctx["ec_tabla_denue_municipios"] = [
            _fila_denue(
                "municipio",
                m["municipio"],
                por_mun.get(int(m["id"]), vacio),
                total_region,
            )
            for m in region.municipios
        ]
        for k in RANGO_KEYS:
            ctx[f"ec_denue_total_{k}"] = _fmt_int(
                suma(d[k] for d in por_sector.values())
            )

        top = sorted(por_sector.items(), key=lambda x: x[1]["total"], reverse=True)[:3]
        top += [(ND, None)] * (3 - len(top))
        for nombre, (sector, d) in zip(("mayor", "segundo", "tercero"), top):
            ctx[f"ec_sector_{nombre}"] = sector.lower() if d else ND
            ctx[f"ec_porc_sector_{nombre}_region"] = _fmt(
                porcentaje(d and d["total"], total_region)
            )

        filas_mun = [
            {"municipio": m["municipio"], "total": total_mun.get(int(m["id"]))}
            for m in region.municipios
        ]
        mayor = maximo(filas_mun, "total")
        ctx["ec_municipio_mayor_ue"] = mayor["municipio"] if mayor else ND
        ctx["ec_ue_municipio_mayor"] = _fmt_int(mayor and mayor["total"])
        ctx["ec_porc_municipio_mayor_ue"] = _fmt(
            porcentaje(mayor and mayor["total"], total_region)
        )

    def _vacb(self, ctx, datos):
        region = self.region
        anio_ce = datos.get("anio_ce", ANIO_CE)
        anio_ant = datos.get("anio_ce_anterior", ANIO_CE_ANTERIOR)
        ctx["ec_anio_ce"] = anio_ce - 1
        ctx["ec_anio_ce_anterior"] = anio_ant - 1
        ctx["ec_anio_publicacion_ce"] = anio_ce
        ctx["ec_anio_publicacion_ce_anterior"] = anio_ant

        inpc = datos.get("inpc_promedio_actual")
        factor = 100 / inpc if inpc else None

        # Los municipios con dato confidencial (None) no suman a la región
        tot_act = datos.get("vacb_total_actual", {})
        tot_ant = datos.get("vacb_total_anterior", {})
        total_actual = suma(tot_act.values())
        total_anterior = suma(tot_ant.values())
        total_real = _a_real(total_actual, factor)

        ctx["ec_vacb_total_actual"] = _fmt(total_actual)
        ctx["ec_vacb_total_anterior"] = _fmt(total_anterior)
        ctx["ec_vacb_total_real"] = _fmt(total_real)
        var_total = variacion_porcentual(total_real, total_anterior)
        ctx["ec_variacion_vacb_total"] = _fmt(var_total)
        ctx["ec_variacion_porc_vacb_region"] = _fmt(var_total)

        actual = _vacb_por_codigo(datos.get("vacb_actual", []))
        anterior = _vacb_por_codigo(datos.get("vacb_anterior", []))
        ordenados = sorted(
            actual.items(), key=lambda x: x[1]["vacb"] or 0, reverse=True
        )

        top3 = ordenados[:3]
        suma_top3_real = _a_real(suma(s["vacb"] for _, s in top3), factor)
        for i in range(3):
            ctx[f"ec_subsector_vacb_{i + 1}"] = (
                top3[i][1]["subsector"].lower() if i < len(top3) else ND
            )
        ctx["ec_monto_suma_3_subsectores"] = _fmt(suma_top3_real)
        ctx["ec_porc_suma_3_subsectores"] = _fmt(porcentaje(suma_top3_real, total_real))

        # Mayor crecimiento real entre subsectores presentes en ambos censos
        tasas = {
            c: variacion_porcentual(_a_real(s["vacb"], factor), anterior[c]["vacb"])
            for c, s in actual.items()
            if c in anterior
        }
        tasas = {c: t for c, t in tasas.items() if t is not None}
        if tasas:
            c = max(tasas, key=tasas.get)
            ctx["ec_subsector_mayor_crecimiento"] = actual[c]["subsector"].lower()
            ctx["ec_valor_anterior_subsector_crecimiento"] = _fmt(anterior[c]["vacb"])
            ctx["ec_valor_actual_subsector_crecimiento"] = _fmt(
                _a_real(actual[c]["vacb"], factor)
            )
            ctx["ec_variacion_porc_subsector_crecimiento"] = _fmt(tasas[c])
        else:
            Logger.warning(f"Economía: región {region.clave} sin subsector comparable")
            for k in (
                "ec_subsector_mayor_crecimiento",
                "ec_valor_anterior_subsector_crecimiento",
                "ec_valor_actual_subsector_crecimiento",
                "ec_variacion_porc_subsector_crecimiento",
            ):
                ctx[k] = ND

        # Tabla por subsector: 9 principales, "Otros" (resto del total) y total
        tabla = []
        for c, s in ordenados[:TOP_SUBSECTORES_TABLA]:
            ant = anterior.get(c, {}).get("vacb")
            tabla.append(
                {
                    "subsector": s["subsector"],
                    **_valores_vacb(ant, s["vacb"], total_actual, factor, "pct_part"),
                }
            )
        if len(ordenados) > TOP_SUBSECTORES_TABLA:
            top = ordenados[:TOP_SUBSECTORES_TABLA]
            top_act = suma(s["vacb"] for _, s in top) or 0
            top_ant = suma(anterior.get(c, {}).get("vacb") for c, _ in top) or 0
            otros_act = variacion(total_actual, top_act)
            otros_ant = variacion(total_anterior, top_ant)
            tabla.append(
                {
                    "subsector": "Otros",
                    **_valores_vacb(
                        otros_ant, otros_act, total_actual, factor, "pct_part"
                    ),
                }
            )
        tabla.append(
            {
                "es_total": True,
                **_valores_vacb(
                    total_anterior, total_actual, total_actual, factor, "pct_part"
                ),
            }
        )
        ctx["ec_tabla_vacb"] = tabla

        ctx["ec_tabla_vacb_municipios"] = [
            {
                "municipio": m["municipio"],
                **_valores_vacb(
                    tot_ant.get(int(m["id"])),
                    tot_act.get(int(m["id"])),
                    total_actual,
                    factor,
                    "distribucion",
                ),
            }
            for m in region.municipios
        ]

    def _imss(self, ctx, datos):
        region = self.region
        fecha = datos.get("imss_fecha_corte")
        todos = datos.get("imss_municipios", [])
        divisiones = datos.get("imss_divisiones", [])

        ctx["ec_mes_corte_imss"] = MESES[fecha.month - 1] if fecha else ND
        ctx["ec_anio_corte_imss"] = fecha.year if fecha else ND
        ctx["ec_anio_anterior_corte_imss"] = fecha.year - 1 if fecha else ND
        ctx["ec_dos_anios_atras_corte_imss"] = fecha.year - 2 if fecha else ND

        por_cvegeo = {m["cvegeo"]: m for m in todos}
        en_region = [
            por_cvegeo[14000 + int(m["id"])]
            for m in region.municipios
            if 14000 + int(m["id"]) in por_cvegeo
        ]
        t0, t1, t2 = (suma(m[k] for m in en_region) for k in ("t0", "t1", "t2"))
        estatal = suma(m["t0"] for m in todos)

        ctx["ec_total_trabajadores_imss"] = _fmt_int(t0)
        ctx["ec_trabajadores_imss_t1"] = _fmt_int(t1)
        ctx["ec_porcentaje_trabajadores_asegurados_jalisco"] = _fmt(
            porcentaje(t0, estatal)
        )
        ctx["ec_porcentaje_variacion_asegurados"] = _fmt(variacion_porcentual(t0, t1))
        ctx["ec_var_nominal_imss"] = _fmt_int(variacion(t0, t1))
        ctx["ec_var_pct_imss_tabla"] = _fmt(variacion_porcentual(t0, t1))

        mayor_grupo = maximo(divisiones, "t0")
        ctx["ec_grupo_ec_con_mas_empleos"] = (
            _norm_grupo(mayor_grupo["division"]) if mayor_grupo else ND
        )
        ctx["ec_num_trabajadores_grupo_mayor"] = _fmt_int(
            mayor_grupo and mayor_grupo["t0"]
        )
        ctx["ec_porcentaje_trabajadores_grupo_mayor"] = _fmt(
            porcentaje(mayor_grupo and mayor_grupo["t0"], t0)
        )

        ctx["ec_tabla_imss_grupos"] = [
            {
                "grupo": _cap_grupo(d["division"]),
                "t2": _fmt_int(d["t2"]),
                "t1": _fmt_int(d["t1"]),
                "t0": _fmt_int(d["t0"]),
                **_valores_imss(d["t0"], d["t1"], t0),
            }
            for d in divisiones
        ] + [
            {
                "es_total": True,
                "t2": _fmt_int(t2),
                "t1": _fmt_int(t1),
                "t0": _fmt_int(t0),
                **_valores_imss(t0, t1, t0),
            }
        ]

        ctx["ec_tabla_imss_region"] = []
        filas_mun = []
        for m in region.municipios:
            d = por_cvegeo.get(14000 + int(m["id"]), {})
            ctx["ec_tabla_imss_region"].append(
                {
                    "municipio": m["municipio"],
                    "t1": _fmt_int(d.get("t1")),
                    "total": _fmt_int(d.get("t0")),
                    **_valores_imss(d.get("t0"), d.get("t1"), t0),
                }
            )
            filas_mun.append({"municipio": m["municipio"], "t0": d.get("t0")})

        top3 = sorted(
            (f for f in filas_mun if f["t0"] is not None),
            key=lambda f: f["t0"],
            reverse=True,
        )[:3]
        for i in range(3):
            f = top3[i] if i < len(top3) else None
            ctx[f"ec_municipio_mayor_imss_{i + 1}"] = f["municipio"] if f else ND
            ctx[f"ec_porc_municipio_mayor_imss_{i + 1}"] = _fmt(
                porcentaje(f and f["t0"], t0)
            )

    def _agropecuario(self, ctx, datos, cve_muns):
        region = self.region
        anio_agr = datos.get("anio_agricola")
        anio_gan = datos.get("anio_ganadero")
        anio_corte = anio_agr or anio_gan
        ctx["ec_anio_corte_sagarpa"] = anio_corte or ND
        ctx["ec_anio_anterior_corte_sagarpa"] = anio_corte - 1 if anio_corte else ND

        for clave, tipo, filas, anio, excluidos, nota in (
            (
                "agricola",
                "agrícola",
                datos.get("agricola", []),
                anio_agr,
                INCOMPLETE_AGRICOLA,
                None,
            ),
            (
                "pecuaria",
                "pecuaria",
                datos.get("ganadera", []),
                anio_gan,
                INCOMPLETE_PECUARIA,
                NOTA_PECUARIA,
            ),
        ):
            # Municipios con datos incompletos quedan fuera de la región (ND)
            actual = valores_en_anio(
                [f for f in filas if f["cve_mun"] in cve_muns], anio, excluidos
            )
            anterior = valores_en_anio(
                [f for f in filas if f["cve_mun"] in cve_muns],
                anio and anio - 1,
                excluidos,
            )
            total_actual = suma(actual.values())
            total_anterior = suma(anterior.values())
            estatal = suma(valores_en_anio(filas, anio).values())

            sufijo = "agricola" if clave == "agricola" else "ganado"
            ctx[f"ec_valor_produccion_{sufijo}"] = _fmt(total_actual)
            ctx[f"ec_porcentaje_respecto_al_estado_{sufijo}"] = _fmt(
                porcentaje(total_actual, estatal)
            )
            ctx[f"ec_{clave}_total_anterior"] = _fmt(total_anterior)
            ctx[f"ec_{clave}_total_var_nominal"] = _fmt(
                variacion(total_actual, total_anterior)
            )
            ctx[f"ec_{clave}_total_var_pct"] = _fmt(
                variacion_porcentual(total_actual, total_anterior)
            )
            ctx[f"ec_tabla_{clave}_municipios"] = _tabla_agro(
                region, actual, anterior, total_actual
            )

            serie = serie_anual(filas, cve_muns, excluidos)
            if len(serie) >= 2:
                ruta = CHARTS_DIR / region.clave / f"ec_{clave}.png"
                grafica_produccion(serie, region.nombre, tipo, ruta)
                grafica = _grafica_latex(ruta, region.nombre, tipo, serie, nota)
            else:
                grafica = MAPA_PLACEHOLDER
            ctx[
                "ec_grafica_agricultura"
                if clave == "agricola"
                else "ec_grafica_ganaderia"
            ] = grafica
