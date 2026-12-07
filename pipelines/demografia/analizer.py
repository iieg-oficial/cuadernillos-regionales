from pathlib import Path

from core.constants import ND
from core.pipelines.stage import Stage
from core.settings import DemografiaSettings
from core.utils.logger import Logger
from core.utils.maps import get_draft_path
from core.utils.regions import Region, get_all_regions
from pipelines.demografia.helpers.regional import (
    frase_mayor_intensidad,
    maximo,
    ordinal,
    porcentaje,
    ranking,
    suma,
    variacion,
    variacion_porcentual,
)

MAPA_PLACEHOLDER = Path("templates/assets/mapa_placeholder.png")
MAPS_DIR = Path("assets/maps/geografia")


def _mapa_region(tema: str, region: Region) -> Path:
    """Mapa regional `<tema>/<tema>_<Región>.png`; placeholder si no existe."""
    path = MAPS_DIR / tema / f"{tema}_{region.nombre}.png"
    if not path.is_file():
        return MAPA_PLACEHOLDER
    if DemografiaSettings().DEMOGRAFIA_MAPS_QUALITY == "draft":
        return get_draft_path(path, f"demografia/{region.clave}", tema)
    return path


def _mapa_latex(
    path: Path,
    caption: str,
    fuentes: list[str] | None = None,
    ancho: str = "0.95\\textwidth",
    label: str | None = None,
) -> str:
    bloque = (
        f"\\mapatitulo*{{{caption}}}\n"
        + (f"\\label{{{label}}}\n" if label else "")
        + f"\\mapafijo[{ancho}]{{\\detokenize{{{path.as_posix()}}}}}"
    )
    if fuentes:
        lineas = [f"Fuente: & {fuentes[0]}\\\\"]
        lineas += [f"& {f}\\\\" for f in fuentes[1:]]
        cuerpo = "\n".join(lineas).rstrip("\\")
        comentado = "\n".join(f"%{linea}" for linea in cuerpo.splitlines())
        bloque += f"\n%\\tablefooter{{\n{comentado}\n%}}"
    return bloque


FUENTES_MAPA_BASE = [
    "IIEG. Mapa General del Estado de Jalisco, 2012.",
    "INEGI. Conjunto nacional de información topográfica a escala 1:50\\,000, 2025.",
    "INEGI. Marco Geoestadístico, 2025.",
]


ANIO_CENSO = 2020


def _fmt(value, decimals=2) -> str:
    if value is None:
        return ND
    return f"{round(value, decimals):,.{decimals}f}".replace(",", r"\,")


def _fmt_int(value) -> str:
    if value is None:
        return ND
    return f"{int(value):,}".replace(",", r"\,")


def _grado(value) -> str:
    if value is None:
        return ND
    return value.lower()


# (título del grupo, [(indicador, prefijo de columna)]) de la tabla de pobreza
INDICADORES_POBREZA = [
    (
        "Pobreza multidimensional",
        [
            ("Población en situación de pobreza multidimensional", "pobreza"),
            (
                "Población en situación de pobreza multidimensional moderada",
                "pobreza_mod",
            ),
            (
                "Población en situación de pobreza multidimensional extrema",
                "pobreza_ext",
            ),
            ("Población vulnerable por carencias sociales", "vul_carencia"),
            ("Población vulnerable por ingresos", "vul_ingreso"),
            ("Población no pobre multidimensional y no vulnerable", "no_pobre"),
        ],
    ),
    (
        "Privación social",
        [
            ("Población con al menos una carencia social", "al_1_car"),
            ("Población con al menos tres carencias sociales", "tres_mas_car"),
        ],
    ),
    (
        "Indicadores de carencias sociales",
        [
            ("Rezago educativo", "rez_edu"),
            ("Acceso a los servicios de salud", "car_salud"),
            ("Acceso a la seguridad social", "car_seg_soc"),
            ("Calidad y espacios de la vivienda", "car_viv"),
            ("Acceso a los servicios básicos en la vivienda", "car_sbv"),
            ("Acceso a la alimentación", "car_ali"),
        ],
    ),
    (
        "Bienestar",
        [
            (
                "Población con un ingreso inferior a la línea de bienestar mínimo",
                "lpei",
            ),
            ("Población con un ingreso inferior a la línea de bienestar", "lpi"),
        ],
    ),
]


class Analizer(Stage):
    def __init__(self, region: Region):
        self.region = region
        # Catálogo: id "19" -> nombre. Las BD usan otras claves:
        # población int(id), IIM y marginación 14000 + id, pobreza "14019".
        self.municipios = [(int(m["id"]), m["municipio"]) for m in region.municipios]

    def execute(self, input_data: dict) -> dict:
        Logger.info("Demografía: procesando indicadores")
        ctx = {
            "de_region_nombre": self.region.nombre,
            "de_clave_region": self.region.clave,
        }
        ctx.update(self._poblacion(input_data))
        ctx.update(self._migracion(input_data))
        ctx.update(self._pobreza(input_data))
        ctx.update(self._marginacion(input_data))
        Logger.info("Demografía: análisis completo")
        return ctx

    def _poblacion(self, d: dict) -> dict:
        totales = d["totales_poblacion"]

        def valor(mid: int, anio: int, campo: str = "total"):
            return totales.get(mid, {}).get(anio, {}).get(campo)

        def region(anio: int, campo: str = "total"):
            return suma(valor(mid, anio, campo) for mid, _ in self.municipios)

        total = {a: region(a) for a in (2010, 2015, 2020)}

        # lugar de la región entre las 12 por población 2020
        por_region = {
            r.clave: suma(valor(int(m["id"]), 2020) for m in r.municipios)
            for r in get_all_regions()
        }
        rank = ranking(por_region).get(self.region.clave)

        filas_mun = sorted(
            (
                {
                    "mid": mid,
                    "nombre": nombre,
                    "p2010": valor(mid, 2010),
                    "p2020": valor(mid, 2020),
                }
                for mid, nombre in self.municipios
            ),
            key=lambda m: m["p2020"] or 0,
            reverse=True,
        )

        ctx = {
            "de_poblacion_region": _fmt_int(total[2020]),
            "de_poblacion_region_2010": _fmt_int(total[2010]),
            "de_porc_hombres_region": _fmt(
                porcentaje(region(2020, "hombres"), total[2020])
            ),
            "de_porc_mujeres_region": _fmt(
                porcentaje(region(2020, "mujeres"), total[2020])
            ),
            "de_peso_porcentual": _fmt(
                porcentaje(total[2020], d.get("total_estatal_2020"))
            ),
            "de_rank_poblacion": ordinal(rank) or ND,
            "de_variacion_2015_2020": _fmt_int(variacion(total[2020], total[2015])),
            "de_variacion_porc_2015_2020": _fmt(
                variacion_porcentual(total[2020], total[2015])
            ),
            "de_variacion_2010_2020": _fmt_int(variacion(total[2020], total[2010])),
            "de_variacion_porc_2010_2020": _fmt(
                variacion_porcentual(total[2020], total[2010])
            ),
        }
        for i in range(3):
            m = filas_mun[i] if i < len(filas_mun) else None
            ctx[f"de_municipio{i + 1}"] = m["nombre"] if m else ND
            ctx[f"de_porc_municipio{i + 1}"] = _fmt(
                porcentaje(m["p2020"], total[2020]) if m else None
            )

        ctx["de_tabla_poblacion_sexo"] = [
            {
                "grupo": grupo,
                "total_2010": _fmt_int(sx[2010]),
                "total_2015": _fmt_int(sx[2015]),
                "total_2020": _fmt_int(sx[2020]),
                "var_pct_2010_2015": _fmt(variacion_porcentual(sx[2015], sx[2010])),
                "var_pct_2015_2020": _fmt(variacion_porcentual(sx[2020], sx[2015])),
                "es_total": es_total,
            }
            for grupo, campo, es_total in (
                ("Mujeres", "mujeres", False),
                ("Hombres", "hombres", False),
                ("Total", "total", True),
            )
            for sx in [{a: region(a, campo) for a in (2010, 2015, 2020)}]
        ]
        ctx["de_tabla_municipios_poblacion"] = [
            {
                "clave": f"14{m['mid']:03d}",
                "municipio": m["nombre"],
                "poblacion_2010": _fmt_int(m["p2010"]),
                "poblacion_2020": _fmt_int(m["p2020"]),
                "distribucion_regional_2020": _fmt(porcentaje(m["p2020"], total[2020])),
                "variacion_2010_2020": _fmt(
                    variacion_porcentual(m["p2020"], m["p2010"])
                ),
            }
            for m in filas_mun
        ]
        return ctx

    def _migracion(self, d: dict) -> dict:
        def filas_region(iim: list[dict]) -> list[dict]:
            por_id = {r["municipio_id"]: r for r in iim}
            return [
                {"municipio": nombre, **por_id.get(14000 + mid, {})}
                for mid, nombre in self.municipios
            ]

        r2020 = filas_region(d["iim_municipios_2020"])
        r2010 = filas_region(d["iim_municipios_2010"])

        # lugar_entidad (1 = mayor intensidad) es comparable entre 2010 y 2020;
        # el iim_dp2 de 2020 va en sentido inverso al iaim de 2010
        con_lugar = [r for r in r2020 if r.get("lugar_entidad") is not None]
        top = min(con_lugar, key=lambda r: r["lugar_entidad"], default=None)
        con_top = [r for r in con_lugar if top and r.get("grado") == top["grado"]]
        con_top.sort(key=lambda r: r["lugar_entidad"])
        jal = next(
            (e for e in d.get("iim_estados_2020") or [] if e["entidad_id"] == 14), {}
        )
        ctx = {
            "de_frase_mayor_intensidad": frase_mayor_intensidad(
                [r["municipio"] for r in con_top]
            ),
            "de_jal_grado_migracion": _grado(jal.get("grado")),
            "de_jal_lugar_migracion": jal.get("lugar_contexto_nacional") or ND,
            "de_jal_porc_remesas": _fmt(jal.get("por_viv_remesas")),
            "de_jal_porc_emigrantes": _fmt(jal.get("por_viv_emigrantes")),
            "de_jal_porc_circulares": _fmt(jal.get("por_viv_circ")),
            "de_jal_porc_retorno": _fmt(jal.get("por_viv_reto")),
        }
        for sufijo, campo in (
            ("remesas", "por_viv_remesas"),
            ("migrantes", "por_viv_emigrantes"),
            ("mcirculares", "por_viv_circ"),
            ("mretorno", "por_viv_reto"),
        ):
            m = maximo(r2020, campo)
            ctx[f"de_municipio_mayor_porc_{sufijo}"] = m["municipio"] if m else ND
            ctx[f"de_mayor_porc_{sufijo}"] = _fmt(m[campo] if m else None)

        for anio, filas in ((2020, r2020), (2010, r2010)):
            pos_region = ranking(
                {r["municipio"]: r.get("lugar_entidad") for r in filas},
                descendente=False,
            )
            ctx[f"de_tabla_intensidad_migratoria_{anio}_p1"] = [
                {
                    "municipio": r["municipio"],
                    "grado": _grado(r.get("grado")),
                    "total_viviendas": _fmt_int(r.get("viv_totales")),
                    "pct_remesas": _fmt(r.get("por_viv_remesas")),
                    "pct_emigrantes": _fmt(r.get("por_viv_emigrantes")),
                }
                for r in filas
            ]
            ctx[f"de_tabla_intensidad_migratoria_{anio}_p2"] = [
                {
                    "municipio": r["municipio"],
                    "pct_circulares": _fmt(r.get("por_viv_circ")),
                    "pct_retorno": _fmt(r.get("por_viv_reto")),
                    "pos_region": pos_region.get(r["municipio"], ND),
                    "pos_entidad": r.get("lugar_entidad") or ND,
                }
                for r in filas
            ]

        ctx["de_mapa_grado_intensidad_migratoria"] = _mapa_latex(
            _mapa_region("migracion", self.region),
            "Grado de Intensidad Migratoria a Estados Unidos en la región"
            f" {self.region.nombre} y el resto de municipios de Jalisco,"
            f" {ANIO_CENSO}",
            [
                "CONAPO. Índice de Intensidad Migratoria, 2020.",
                *FUENTES_MAPA_BASE,
            ],
        )
        return ctx

    def _pobreza(self, d: dict) -> dict:
        p2020, p2015 = d["pobreza_jalisco_2020"], d["pobreza_jalisco_2015"]

        def de_region(filas: list[dict]) -> list[dict]:
            por_cve = {r["cve_mun"]: r for r in filas}
            return [
                por_cve[f"14{mid:03d}"]
                for mid, _ in self.municipios
                if f"14{mid:03d}" in por_cve
            ]

        reg = {2020: de_region(p2020), 2015: de_region(p2015)}

        def pct(anio: int, prefijo: str):
            filas = reg[anio]
            return porcentaje(
                suma(r.get(f"{prefijo}_personas") for r in filas),
                suma(r.get("poblacion") for r in filas),
            )

        def personas(anio: int, prefijo: str):
            return suma(r.get(f"{prefijo}_personas") for r in reg[anio])

        ctx = {
            "de_porc_pobreza_region": _fmt(pct(2020, "pobreza")),
            "de_porc_vulnerables_carencias": _fmt(pct(2020, "vul_carencia")),
            "de_porc_vulnerables_ingresos": _fmt(pct(2020, "vul_ingreso")),
            "de_porc_nopobre_novulnerable": _fmt(pct(2020, "no_pobre")),
            "de_porc_pobreza_extrema_2020": _fmt(pct(2020, "pobreza_ext")),
            "de_porc_pobreza_extrema_2015": _fmt(pct(2015, "pobreza_ext")),
            "de_porc_pobreza_moderada_2020": _fmt(pct(2020, "pobreza_mod")),
            "de_porc_pobreza_moderada_2015": _fmt(pct(2015, "pobreza_mod")),
            "de_pobreza_region_pct_2015": _fmt(pct(2015, "pobreza")),
            "de_pobreza_region_pct_2020": _fmt(pct(2020, "pobreza")),
            "de_pobreza_region_var_pp": _fmt(
                variacion(pct(2020, "pobreza"), pct(2015, "pobreza"))
            ),
        }

        ctx["de_tabla_indicadores_pobreza"] = [
            {
                "titulo": titulo,
                "filas": [
                    {
                        "indicador": nombre,
                        "pct_2015": _fmt(pct(2015, prefijo)),
                        "pct_2020": _fmt(pct(2020, prefijo)),
                        "personas_2015": _fmt_int(personas(2015, prefijo)),
                        "personas_2020": _fmt_int(personas(2020, prefijo)),
                    }
                    for nombre, prefijo in indicadores
                ],
            }
            for titulo, indicadores in INDICADORES_POBREZA
        ]

        # lugar dentro de la región por porcentaje de pobreza (1 = mayor)
        lugar = {
            anio: ranking({r["cve_mun"]: r.get("pobreza_porcentaje") for r in filas})
            for anio, filas in reg.items()
        }
        por_cve = {
            anio: {r["cve_mun"]: r for r in filas}
            for anio, filas in ((2020, p2020), (2015, p2015))
        }
        tabla = []
        for mid, nombre in self.municipios:
            cve = f"14{mid:03d}"
            v15 = por_cve[2015].get(cve, {}).get("pobreza_porcentaje")
            v20 = por_cve[2020].get(cve, {}).get("pobreza_porcentaje")
            tabla.append(
                {
                    "clave": cve,
                    "municipio": nombre,
                    "pct_2015": _fmt(v15),
                    "lugar_2015": lugar[2015].get(cve, ND),
                    "pct_2020": _fmt(v20),
                    "lugar_2020": lugar[2020].get(cve, ND),
                    "var_pp": _fmt(variacion(v20, v15)),
                }
            )
        ctx["de_tabla_pobreza_municipios"] = tabla

        ctx["de_mapa_porcentaje_pobreza_multidimensional"] = _mapa_latex(
            _mapa_region("pobreza", self.region),
            "Porcentaje de población en situación de pobreza multidimensional"
            f" en la región {self.region.nombre} y el resto de municipios de"
            f" Jalisco, {ANIO_CENSO}",
            [
                "CONEVAL. Medición de la pobreza a nivel municipal, 2020.",
                *FUENTES_MAPA_BASE,
            ],
            label="mapa_pobreza_multidimensional",
        )
        return ctx

    def _marginacion(self, d: dict) -> dict:
        filas = d["marginacion_jalisco_2020"]
        por_id = {r["municipio_id"]: r for r in filas}
        # lugar entre los 125 municipios (1 = mayor marginación); en el índice
        # de CONAPO 2020 un valor menor indica más marginación
        pos_entidad = ranking(
            {r["municipio_id"]: r.get("indice_marginacion") for r in filas},
            descendente=False,
        )

        p1, b1, b2 = [], [], []
        for mid, nombre in self.municipios:
            cvegeo = 14000 + mid
            r = por_id.get(cvegeo, {})
            base = {"clave": f"14{mid:03d}", "municipio": nombre}
            p1.append(
                {
                    **base,
                    "indice": _fmt(r.get("indice_marginacion")),
                    "pos_entidad": pos_entidad.get(cvegeo, ND),
                    "pos_nacional": r.get("lugar_contexto_nacional") or ND,
                    "grado": _grado(r.get("grado_marginacion")),
                }
            )
            b1.append(
                {
                    **base,
                    "pct_analfabeta": _fmt(r.get("porc_pob15_analfabeta")),
                    "pct_sin_educacion_basica": _fmt(r.get("pob15_sin_educ_bas")),
                    "pct_sin_drenaje": _fmt(r.get("porc_viv_sin_drenaje_ni_excusado")),
                    "pct_sin_energia_electrica": _fmt(r.get("porc_viv_sin_energia")),
                }
            )
            b2.append(
                {
                    **base,
                    "pct_sin_agua": _fmt(r.get("porc_viv_sin_agua_entubada")),
                    "pct_piso_tierra": _fmt(r.get("porc_viv_piso_tierra")),
                    "pct_hacinamiento": _fmt(r.get("prom_ocup_por_cuarto")),
                    "pct_sin_refrigerador": _fmt(r.get("porc_viv_sin_refrigerador")),
                }
            )
        jal = d.get("marginacion_estatal_2020") or {}
        return {
            "de_jal_marg_grado": _grado(jal.get("grado_marginacion")),
            "de_jal_marg_analfabeta": _fmt(jal.get("porc_pob15_analfabeta")),
            "de_jal_marg_sin_educ_bas": _fmt(jal.get("pob15_sin_educ_bas")),
            "de_jal_marg_sin_drenaje": _fmt(
                jal.get("porc_viv_sin_drenaje_ni_excusado")
            ),
            "de_jal_marg_sin_energia": _fmt(jal.get("porc_viv_sin_energia")),
            "de_jal_marg_sin_agua": _fmt(jal.get("porc_viv_sin_agua_entubada")),
            "de_jal_marg_piso_tierra": _fmt(jal.get("porc_viv_piso_tierra")),
            "de_jal_marg_hacinamiento": _fmt(jal.get("porc_viv_con_hacinamiento")),
            "de_jal_marg_sin_refrigerador": _fmt(jal.get("porc_viv_sin_refrigerador")),
            "de_tabla_marginacion_p1": p1,
            "de_tabla_marginacion_p2_b1": b1,
            "de_tabla_marginacion_p2_b2": b2,
            "de_mapa_indice_marginacion_municipio": _mapa_latex(
                _mapa_region("marginacion", self.region),
                f"Grado de marginación en la región {self.region.nombre}"
                f" y el resto de municipios de Jalisco, {ANIO_CENSO}",
                [
                    "CONAPO. Grado de Marginación, 2020.",
                    *FUENTES_MAPA_BASE,
                ],
            ),
        }
