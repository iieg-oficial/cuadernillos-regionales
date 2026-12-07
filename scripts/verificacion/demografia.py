"""SQL independiente para verificar los valores `de_*` de una región."""

from dataclasses import replace

from core.utils.regions import Region
from scripts.verificacion.comparar import (
    DIFF,
    OK,
    Check,
    check,
    check_suma,
    check_tabla,
    check_texto,
    filas,
    parse_cifra,
    regiones_sql,
)

S = "Demografía"
ORDINALES = [
    "primer", "segundo", "tercer", "cuarto", "quinto", "sexto",
    "septimo", "octavo", "noveno", "decimo", "undecimo", "duodecimo",
]  # fmt: skip

# Prefijos de columna de pobreza, en el orden de los 4 grupos de la tabla
POBREZA = [
    "pobreza", "pobreza_mod", "pobreza_ext", "vul_carencia", "vul_ingreso",
    "no_pobre", "al_1_car", "tres_mas_car", "rez_edu", "car_salud",
    "car_seg_soc", "car_viv", "car_sbv", "car_ali", "lpei", "lpi",
]  # fmt: skip

BASE_POBLACION = """
    base AS (
        SELECT p.municipio_id AS mid, f.fecha AS anio, p.total,
               p.total_hombres AS h, p.total_mujeres AS m
        FROM poblacion p JOIN fuentes f ON f.id = p.fuente_id
        WHERE p.entidad_id = 14 AND p.localidad_id IS NULL
          AND p.municipio_id <> 0 AND f.fecha IN (2010, 2015, 2020)
    )"""


def _mencionados(frase: str, nombres) -> set[str]:
    """Municipios nombrados en la frase (los nombres largos primero: 'San Martín de
    Bolaños' no debe contar como 'Bolaños')."""
    hallados = set()
    for n in sorted(nombres, key=len, reverse=True):
        if n in frase:
            hallados.add(n)
            frase = frase.replace(n, "")
    return hallados


def checks(region: Region, ctx: dict) -> list[Check]:
    ids = [int(m["id"]) for m in region.municipios]
    nombres = {int(m["id"]): m["municipio"] for m in region.municipios}
    out = _poblacion(region, ctx, ids, nombres)
    out += _migracion(ctx, ids, nombres)
    out += _pobreza(ctx, ids, nombres)
    out += _marginacion(ctx, ids, nombres)
    return out


def _poblacion(region, ctx, ids, nombres) -> list[Check]:
    db, out = "censo_poblacion", []
    r = filas(
        db,
        f"""
        WITH {BASE_POBLACION},
        a AS (
            SELECT SUM(total) FILTER (WHERE anio = 2010) AS p10,
                   SUM(total) FILTER (WHERE anio = 2015) AS p15,
                   SUM(total) FILTER (WHERE anio = 2020) AS p20,
                   SUM(h) FILTER (WHERE anio = 2020) AS h20,
                   SUM(m) FILTER (WHERE anio = 2020) AS m20
            FROM base WHERE mid = ANY(:ids)
        ),
        e AS (SELECT SUM(total) AS est FROM base WHERE anio = 2020)
        SELECT p10, p15, p20, 100.0 * h20 / p20 AS ph, 100.0 * m20 / p20 AS pm,
               100.0 * p20 / est AS peso, p20 - p15 AS v1, 100.0 * (p20 - p15) / p15 AS vp1,
               p20 - p10 AS v2, 100.0 * (p20 - p10) / p10 AS vp2
        FROM a, e""",
        ids=ids,
    )[0]
    for var, clave in (
        ("de_poblacion_region", "p20"),
        ("de_poblacion_region_2010", "p10"),
        ("de_porc_hombres_region", "ph"),
        ("de_porc_mujeres_region", "pm"),
        ("de_peso_porcentual", "peso"),
        ("de_variacion_2015_2020", "v1"),
        ("de_variacion_porc_2015_2020", "vp1"),
        ("de_variacion_2010_2020", "v2"),
        ("de_variacion_porc_2010_2020", "vp2"),
    ):
        out.append(check(S, var, ctx[var], r[clave]))

    cte, params = regiones_sql()
    lugar = filas(
        db,
        f"""
        WITH {BASE_POBLACION}, {cte},
        t AS (
            SELECT reg.clave, SUM(total) AS tot
            FROM base JOIN reg ON reg.mid = base.mid WHERE anio = 2020
            GROUP BY reg.clave
        )
        SELECT lugar FROM (
            SELECT clave, RANK() OVER (ORDER BY tot DESC) AS lugar FROM t
        ) x WHERE clave = :clave""",
        clave=region.clave,
        **params,
    )[0]["lugar"]
    palabra = ctx["de_rank_poblacion"]
    n = ORDINALES.index(palabra.lower().replace("é", "e").replace("í", "i")) + 1
    c = check(S, "de_rank_poblacion", n, lugar)
    out.append(replace(c, cuadernillo=palabra))

    muns = filas(
        db,
        f"""
        WITH {BASE_POBLACION},
        m AS (
            SELECT mid, SUM(total) FILTER (WHERE anio = 2010) AS p10,
                   SUM(total) FILTER (WHERE anio = 2020) AS p20
            FROM base WHERE mid = ANY(:ids) GROUP BY mid
        )
        SELECT mid, p10, p20, 100.0 * p20 / SUM(p20) OVER () AS dist,
               100.0 * (p20 - p10) / p10 AS var
        FROM m ORDER BY p20 DESC""",
        ids=ids,
    )
    for i, m in enumerate(muns[:3], 1):
        out.append(
            check_texto(
                S, f"de_municipio{i}", ctx[f"de_municipio{i}"], nombres[m["mid"]]
            )
        )
        out.append(
            check(S, f"de_porc_municipio{i}", ctx[f"de_porc_municipio{i}"], m["dist"])
        )
    out += check_tabla(
        S,
        "de_tabla_municipios_poblacion",
        ctx["de_tabla_municipios_poblacion"],
        {
            nombres[m["mid"]]: {
                "poblacion_2010": m["p10"],
                "poblacion_2020": m["p20"],
                "distribucion_regional_2020": m["dist"],
                "variacion_2010_2020": m["var"],
            }
            for m in muns
        },
    )

    sexo = filas(
        db,
        f"""
        WITH {BASE_POBLACION},
        s AS (
            SELECT anio, SUM(total) AS t, SUM(h) AS h, SUM(m) AS m
            FROM base WHERE mid = ANY(:ids) GROUP BY anio
        ),
        g AS (
            SELECT x.grupo,
                   MAX(x.v) FILTER (WHERE s.anio = 2010) AS total_2010,
                   MAX(x.v) FILTER (WHERE s.anio = 2015) AS total_2015,
                   MAX(x.v) FILTER (WHERE s.anio = 2020) AS total_2020
            FROM s, LATERAL (VALUES ('Mujeres', s.m), ('Hombres', s.h), ('Total', s.t))
                 AS x(grupo, v)
            GROUP BY x.grupo
        )
        SELECT *, 100.0 * (total_2015 - total_2010) / total_2010 AS var_pct_2010_2015,
               100.0 * (total_2020 - total_2015) / total_2015 AS var_pct_2015_2020
        FROM g""",
        ids=ids,
    )
    out += check_tabla(
        S,
        "de_tabla_poblacion_sexo",
        ctx["de_tabla_poblacion_sexo"],
        {g["grupo"]: {k: v for k, v in g.items() if k != "grupo"} for g in sexo},
        clave="grupo",
    )

    # sanidad: el total estatal (municipio 0) es la suma de los 125 municipios
    for r in filas(
        db,
        """
        SELECT f.fecha, SUM(p.total) FILTER (WHERE p.municipio_id <> 0) AS suma,
               SUM(p.total) FILTER (WHERE p.municipio_id = 0) AS estatal
        FROM poblacion p JOIN fuentes f ON f.id = p.fuente_id
        WHERE p.entidad_id = 14 AND p.localidad_id IS NULL AND f.fecha IN (2010, 2020)
        GROUP BY f.fecha ORDER BY f.fecha""",
    ):
        out.append(
            check(
                S,
                f"sanidad: total estatal {r['fecha']} (municipio 0) = suma de municipios",
                f"{r['estatal']:.0f}",
                r["suma"],
            )
        )

    # consistencia interna del cuadernillo
    out.append(
        check_suma(
            S,
            "de_tabla_municipios_poblacion: suma de distribución regional = 100",
            [
                f["distribucion_regional_2020"]
                for f in ctx["de_tabla_municipios_poblacion"]
            ],
            100,
            0.005 * len(ids),
        )
    )
    mh = {f["grupo"]: f for f in ctx["de_tabla_poblacion_sexo"]}
    out.append(
        check_suma(
            S,
            "de_tabla_poblacion_sexo: mujeres + hombres 2020 = de_poblacion_region",
            [mh["Mujeres"]["total_2020"], mh["Hombres"]["total_2020"]],
            parse_cifra(ctx["de_poblacion_region"]),
            0,
        )
    )
    return out


def _migracion(ctx, ids, nombres) -> list[Check]:
    cte, params = regiones_sql()
    out = []
    # 2020: iim_dp2 menor = mayor intensidad; 2010: iaim mayor = mayor intensidad
    for anio, idx, grado, orden in (
        (2020, "iim_dp2", "gim_dp2", "ASC"),
        (2010, "iaim", "gaim", "DESC"),
    ):
        rows = filas(
            "intensidad_migratoria",
            f"""
            WITH {cte}
            SELECT i.municipio_id - 14000 AS mid, i.viv_totales, i.por_viv_remesas,
                   i.por_viv_emigrantes, i.por_viv_circ, i.por_viv_reto, i.{grado} AS grado,
                   RANK() OVER (ORDER BY i.{idx} {orden}) AS pos_entidad,
                   RANK() OVER (PARTITION BY reg.clave ORDER BY i.{idx} {orden}) AS pos_region
            FROM iim_municipal i JOIN reg ON reg.mid = i.municipio_id - 14000
            WHERE i.fecha = :anio""",
            anio=anio,
            **params,
        )
        reg = {r["mid"]: r for r in rows if r["mid"] in ids}
        t = f"de_tabla_intensidad_migratoria_{anio}"
        out += check_tabla(
            S,
            f"{t}_p1",
            ctx[f"{t}_p1"],
            {
                nombres[mid]: {
                    "grado": r["grado"],
                    "total_viviendas": r["viv_totales"],
                    "pct_remesas": r["por_viv_remesas"],
                    "pct_emigrantes": r["por_viv_emigrantes"],
                }
                for mid, r in reg.items()
            },
            textos=("grado",),
        )
        out += check_tabla(
            S,
            f"{t}_p2",
            ctx[f"{t}_p2"],
            {
                nombres[mid]: {
                    "pct_circulares": r["por_viv_circ"],
                    "pct_retorno": r["por_viv_reto"],
                    "pos_region": r["pos_region"],
                    "pos_entidad": r["pos_entidad"],
                }
                for mid, r in reg.items()
            },
        )
        if anio != 2020:
            continue
        for sufijo, campo in (
            ("remesas", "por_viv_remesas"),
            ("migrantes", "por_viv_emigrantes"),
            ("mcirculares", "por_viv_circ"),
            ("mretorno", "por_viv_reto"),
        ):
            mayor = max(
                (r for r in reg.values() if r[campo] is not None),
                key=lambda r: r[campo],
            )
            out.append(
                check_texto(
                    S,
                    f"de_municipio_mayor_porc_{sufijo}",
                    ctx[f"de_municipio_mayor_porc_{sufijo}"],
                    nombres[mayor["mid"]],
                )
            )
            out.append(
                check(
                    S,
                    f"de_mayor_porc_{sufijo}",
                    ctx[f"de_mayor_porc_{sufijo}"],
                    mayor[campo],
                )
            )
        # docs/variables-demografia.md: el de pos_region 1 y todos los de su mismo grado
        grado_top = next(r["grado"] for r in reg.values() if r["pos_region"] == 1)
        esperado = {nombres[mid] for mid, r in reg.items() if r["grado"] == grado_top}
        frase = ctx["de_frase_mayor_intensidad"]
        iguales = _mencionados(frase, nombres.values()) == esperado
        out.append(
            Check(
                S,
                "de_frase_mayor_intensidad (municipios nombrados)",
                frase,
                ", ".join(sorted(esperado)),
                OK if iguales else DIFF,
                "",
            )
        )
    return out


def _pobreza(ctx, ids, nombres) -> list[Check]:
    db, out = "pobreza_multidimensional", []
    cols = ", ".join(
        f"SUM({p}_personas) AS p_{p}, 100.0 * SUM({p}_personas) / SUM(poblacion) AS c_{p}"
        for p in POBREZA
    )
    reg = {
        r["anio"]: r
        for r in filas(
            db,
            f"""SELECT anio, {cols} FROM stg_pobreza_multidimensional_datos
                WHERE cve_mun = ANY(:cves) AND anio IN (2015, 2020) GROUP BY anio""",
            cves=[f"14{i:03d}" for i in ids],
        )
    }
    for var, anio, p in (
        ("de_porc_pobreza_region", 2020, "pobreza"),
        ("de_porc_vulnerables_carencias", 2020, "vul_carencia"),
        ("de_porc_vulnerables_ingresos", 2020, "vul_ingreso"),
        ("de_porc_nopobre_novulnerable", 2020, "no_pobre"),
        ("de_porc_pobreza_extrema_2020", 2020, "pobreza_ext"),
        ("de_porc_pobreza_extrema_2015", 2015, "pobreza_ext"),
        ("de_porc_pobreza_moderada_2020", 2020, "pobreza_mod"),
        ("de_porc_pobreza_moderada_2015", 2015, "pobreza_mod"),
        ("de_pobreza_region_pct_2015", 2015, "pobreza"),
        ("de_pobreza_region_pct_2020", 2020, "pobreza"),
    ):
        out.append(check(S, var, ctx[var], reg[anio][f"c_{p}"]))
    var_pp = reg[2020]["c_pobreza"] - reg[2015]["c_pobreza"]
    out.append(
        check(S, "de_pobreza_region_var_pp", ctx["de_pobreza_region_var_pp"], var_pp)
    )

    filas_ctx = [f for g in ctx["de_tabla_indicadores_pobreza"] for f in g["filas"]]
    if len(filas_ctx) != len(POBREZA):
        out.append(
            Check(
                S,
                "de_tabla_indicadores_pobreza",
                str(len(filas_ctx)),
                str(len(POBREZA)),
                DIFF,
                "número de filas",
            )
        )
    for fila, p in zip(filas_ctx, POBREZA):
        for campo, clave, anio in (
            ("pct_2015", "c_", 2015),
            ("pct_2020", "c_", 2020),
            ("personas_2015", "p_", 2015),
            ("personas_2020", "p_", 2020),
        ):
            var = f"de_tabla_indicadores_pobreza[{fila['indicador']}].{campo}"
            out.append(check(S, var, fila[campo], reg[anio][f"{clave}{p}"]))

    rows = filas(
        db,
        """
        WITH p AS (
            SELECT cve_mun, anio, pobreza_porcentaje AS pct,
                   RANK() OVER (PARTITION BY anio ORDER BY pobreza_porcentaje DESC) AS lugar
            FROM stg_pobreza_multidimensional_datos
            WHERE cve_mun LIKE '14%' AND anio IN (2015, 2020)
              AND substr(cve_mun, 3)::int = ANY(:ids)
        )
        SELECT cve_mun,
               MAX(pct) FILTER (WHERE anio = 2015) AS pct_2015,
               MAX(lugar) FILTER (WHERE anio = 2015) AS lugar_2015,
               MAX(pct) FILTER (WHERE anio = 2020) AS pct_2020,
               MAX(lugar) FILTER (WHERE anio = 2020) AS lugar_2020,
               MAX(pct) FILTER (WHERE anio = 2020) - MAX(pct) FILTER (WHERE anio = 2015) AS var_pp
        FROM p GROUP BY cve_mun""",
        ids=list(ids),
    )
    out += check_tabla(
        S,
        "de_tabla_pobreza_municipios",
        ctx["de_tabla_pobreza_municipios"],
        {
            nombres[int(r["cve_mun"][2:])]: {
                k: v for k, v in r.items() if k != "cve_mun"
            }
            for r in rows
            if int(r["cve_mun"][2:]) in ids
        },
        nota="lugar: RANK dentro de la región (encabezado «Lugar regional»)",
    )
    return out


def _marginacion(ctx, ids, nombres) -> list[Check]:
    # mayor índice_marginacion = mayor marginación; el rank 1 es el índice más bajo
    rows = filas(
        "marginacion",
        """
        SELECT m.municipio_id - 14000 AS mid, m.indice_marginacion,
               RANK() OVER (ORDER BY m.indice_marginacion ASC) AS pos_entidad,
               m.lugar_contexto_nacional, g.grado_marginacion,
               m.porc_pob15_analfabeta, m.pob15_sin_educ_bas,
               m.porc_viv_sin_drenaje_ni_excusado, m.porc_viv_sin_energia,
               m.porc_viv_sin_agua_entubada, m.porc_viv_piso_tierra,
               m.prom_ocup_por_cuarto, m.porc_viv_sin_refrigerador
        FROM marginaciones_municipales m
        LEFT JOIN grados_marginacion g ON g.id = m.grado_marginacion_id
        WHERE m.municipio_id BETWEEN 14001 AND 14125
          AND EXTRACT(YEAR FROM m.fecha_actualizacion) = 2020""",
    )
    rows = {r["mid"]: r for r in rows if r["mid"] in ids}
    p1 = {
        "indice": "indice_marginacion",
        "pos_entidad": "pos_entidad",
        "pos_nacional": "lugar_contexto_nacional",
        "grado": "grado_marginacion",
    }
    b1 = {
        "pct_analfabeta": "porc_pob15_analfabeta",
        "pct_sin_educacion_basica": "pob15_sin_educ_bas",
        "pct_sin_drenaje": "porc_viv_sin_drenaje_ni_excusado",
        "pct_sin_energia_electrica": "porc_viv_sin_energia",
    }
    b2 = {
        "pct_sin_agua": "porc_viv_sin_agua_entubada",
        "pct_piso_tierra": "porc_viv_piso_tierra",
        "pct_hacinamiento": "prom_ocup_por_cuarto",
        "pct_sin_refrigerador": "porc_viv_sin_refrigerador",
    }
    out = []
    for tabla, campos in (("p1", p1), ("p2_b1", b1), ("p2_b2", b2)):
        out += check_tabla(
            S,
            f"de_tabla_marginacion_{tabla}",
            ctx[f"de_tabla_marginacion_{tabla}"],
            {
                nombres[mid]: {c: r[col] for c, col in campos.items()}
                for mid, r in rows.items()
            },
            textos=("grado",),
        )
    return out
