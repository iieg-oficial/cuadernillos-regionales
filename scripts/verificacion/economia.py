"""SQL independiente para verificar los valores `ec_*` de una región."""

from core.constants import INCOMPLETE_AGRICOLA, INCOMPLETE_PECUARIA
from core.utils.regions import Region
from scripts.verificacion.comparar import (
    Check,
    check,
    check_suma,
    check_tabla,
    check_texto,
    filas,
    regiones_sql,
)

S = "Economía"
# rango_personal_id (cat_rangos_personal) de cada columna de las tablas DENUE
RANGOS = {
    "r0a5": 1,
    "r6a10": 2,
    "r11a30": 3,
    "r31a50": 4,
    "r51a100": 5,
    "r101a250": 6,
    "r251mas": 7,
}
DENUE_UNIDADES = """
    u AS (
        SELECT l.municipio_id AS mid, s.sector, e.rango_personal_id AS r
        FROM stg_est_jal e
        JOIN cat_localidades l ON l.id = e.localidad_id
        JOIN cat_sectores s ON s.id = e.sector_id
        WHERE e.actualizacion_id = (
            SELECT id FROM cat_actualizaciones ORDER BY fecha_actualizacion DESC LIMIT 1
        )
    )"""
DENUE_COLS = ", ".join(
    [f"COUNT(*) FILTER (WHERE r = {n}) AS {k}" for k, n in RANGOS.items()]
    + ["COUNT(*) AS total", "100.0 * COUNT(*) / SUM(COUNT(*)) OVER () AS pct_total"]
)
# t1 y t2: fin del mismo mes uno y dos años antes del corte t0
IMSS_FECHAS = """
    fe AS (
        SELECT t0,
            (date_trunc('month', t0 - interval '1 year')
                + interval '1 month' - interval '1 day')::date AS t1,
            (date_trunc('month', t0 - interval '2 year')
                + interval '1 month' - interval '1 day')::date AS t2
        FROM (SELECT MAX(fecha_corte) AS t0 FROM stg_asg_imss) x
    )"""


def _sumas(v: str = "") -> str:
    """t* = solo filas con sector_economico_4; t*_todo = todas las filas."""
    return ", ".join(
        f"SUM({v}asegurados) FILTER (WHERE {v}fecha_corte = fe.{t} "
        f"AND {v}sector_economico_4 IS NOT NULL) AS {t}, "
        f"SUM({v}asegurados) FILTER (WHERE {v}fecha_corte = fe.{t}) AS {t}_todo"
        for t in ("t0", "t1", "t2")
    )


def checks(region: Region, ctx: dict) -> list[Check]:
    ids = [int(m["id"]) for m in region.municipios]
    nombres = {int(m["id"]): m["municipio"] for m in region.municipios}
    out = _denue(region, ctx, ids, nombres)
    out += _vacb(ctx, ids)
    out += _imss(ctx, ids, nombres)
    out += _agropecuario(ctx, ids, nombres)
    return out


def _denue(region, ctx, ids, nombres) -> list[Check]:
    db, out = "denue", []
    cte, params = regiones_sql()
    r = filas(
        db,
        f"""
        WITH {DENUE_UNIDADES}, {cte},
        t AS (
            SELECT reg.clave, COUNT(*) AS n
            FROM u JOIN reg ON reg.mid = u.mid GROUP BY reg.clave
        )
        SELECT * FROM (
            SELECT clave, n, 100.0 * n / SUM(n) OVER () AS pct,
                   RANK() OVER (ORDER BY n DESC) AS lugar
            FROM t
        ) x WHERE clave = :clave""",
        clave=region.clave,
        **params,
    )[0]
    out.append(check(S, "ec_numero_ue_region", ctx["ec_numero_ue_region"], r["n"]))
    out.append(
        check(S, "ec_unidades_economicas", ctx["ec_unidades_economicas"], r["n"])
    )
    out.append(check(S, "ec_porc_ue_region", ctx["ec_porc_ue_region"], r["pct"]))
    out.append(check(S, "ec_rank_ue_region", ctx["ec_rank_ue_region"], r["lugar"]))

    sectores = filas(
        db,
        f"""
        WITH {DENUE_UNIDADES}
        SELECT sector, {DENUE_COLS} FROM u WHERE mid = ANY(:ids)
        GROUP BY sector ORDER BY total DESC""",
        ids=ids,
    )
    for nombre, s in zip(("mayor", "segundo", "tercero"), sectores):
        out.append(
            check_texto(
                S, f"ec_sector_{nombre}", ctx[f"ec_sector_{nombre}"], s["sector"]
            )
        )
        var = f"ec_porc_sector_{nombre}_region"
        out.append(check(S, var, ctx[var], s["pct_total"]))
    out += check_tabla(
        S,
        "ec_tabla_denue",
        ctx["ec_tabla_denue"],
        {s["sector"]: {k: v for k, v in s.items() if k != "sector"} for s in sectores},
        clave="sector",
    )
    for k in RANGOS:
        out.append(
            check(
                S,
                f"ec_denue_total_{k}",
                ctx[f"ec_denue_total_{k}"],
                sum(s[k] for s in sectores),
            )
        )

    muns = filas(
        db,
        f"""
        WITH {DENUE_UNIDADES}
        SELECT mid, {DENUE_COLS} FROM u WHERE mid = ANY(:ids)
        GROUP BY mid ORDER BY total DESC""",
        ids=ids,
    )
    mayor = muns[0]
    out.append(
        check_texto(
            S,
            "ec_municipio_mayor_ue",
            ctx["ec_municipio_mayor_ue"],
            nombres[mayor["mid"]],
        )
    )
    out.append(
        check(S, "ec_ue_municipio_mayor", ctx["ec_ue_municipio_mayor"], mayor["total"])
    )
    out.append(
        check(
            S,
            "ec_porc_municipio_mayor_ue",
            ctx["ec_porc_municipio_mayor_ue"],
            mayor["pct_total"],
        )
    )
    vacio = dict.fromkeys(RANGOS, 0) | {"total": 0, "pct_total": 0}
    esperado = {nombres[i]: vacio for i in ids}  # municipios sin unidades: ceros
    for m in muns:
        esperado[nombres[m["mid"]]] = {k: v for k, v in m.items() if k != "mid"}
    out += check_tabla(
        S, "ec_tabla_denue_municipios", ctx["ec_tabla_denue_municipios"], esperado
    )
    return out


def _vacb(ctx, ids) -> list[Check]:
    """VACB: Jalisco no está en los censos económicos (#24), el cuadernillo debe dar N/D."""
    total = {}
    for clave, vista in (("actual", "2023"), ("anterior", "2018")):
        total[clave] = filas(
            "censos_economicos",
            f"""
            SELECT SUM(valor_agregado_censal_bruto_mdp) AS vacb
            FROM vw_economico_municipal_{vista}
            WHERE cve_ent = 14 AND cve_mun = ANY(:ids)
              AND estrato_id = 1 AND actividad_codigo IS NULL""",
            ids=ids,
        )[0]["vacb"]
    out = [
        check(S, f"ec_vacb_total_{k}", ctx[f"ec_vacb_total_{k}"], v)
        for k, v in total.items()
    ]
    if any(v is not None for v in total.values()):
        return out  # hay datos: solo se comparan los totales
    for var in (
        "ec_vacb_total_real",
        "ec_variacion_vacb_total",
        "ec_variacion_porc_vacb_region",
        "ec_monto_suma_3_subsectores",
        "ec_porc_suma_3_subsectores",
        "ec_valor_anterior_subsector_crecimiento",
        "ec_valor_actual_subsector_crecimiento",
        "ec_variacion_porc_subsector_crecimiento",
    ):
        out.append(check(S, var, ctx[var], None))
    for var in (
        "ec_subsector_vacb_1",
        "ec_subsector_vacb_2",
        "ec_subsector_vacb_3",
        "ec_subsector_mayor_crecimiento",
    ):
        out.append(check_texto(S, var, ctx[var], None))
    for fila in ctx["ec_tabla_vacb"]:
        for campo in (
            "vacb_anterior",
            "vacb_actual",
            "vacb_real",
            "pct_part",
            "var_pct",
        ):
            out.append(check(S, f"ec_tabla_vacb[Total].{campo}", fila[campo], None))
    for fila in ctx["ec_tabla_vacb_municipios"]:
        for campo in (
            "vacb_anterior",
            "vacb_actual",
            "vacb_real",
            "distribucion",
            "var_pct",
        ):
            out.append(
                check(
                    S,
                    f"ec_tabla_vacb_municipios[{fila['municipio']}].{campo}",
                    fila[campo],
                    None,
                )
            )
    return out


def _imss(ctx, ids, nombres) -> list[Check]:
    db, out = "asg_imss", []
    cvegeos = [14000 + i for i in ids]
    sumas = _sumas()
    muns = filas(
        db,
        f"""
        WITH {IMSS_FECHAS},
        m AS (
            SELECT cvegeo, {sumas}
            FROM vw_asg_imss v, fe
            WHERE v.fecha_corte IN (fe.t0, fe.t1, fe.t2) GROUP BY cvegeo
        ),
        w AS (
            SELECT *, SUM(t0) OVER () AS est,
                   SUM(t0) FILTER (WHERE cvegeo = ANY(:cv)) OVER () AS rt0,
                   SUM(t1) FILTER (WHERE cvegeo = ANY(:cv)) OVER () AS rt1,
                   SUM(t2) FILTER (WHERE cvegeo = ANY(:cv)) OVER () AS rt2,
                   SUM(t0_todo) FILTER (WHERE cvegeo = ANY(:cv)) OVER () AS rt0_todo
            FROM m
        )
        SELECT w.*, 100.0 * t0 / rt0 AS pct_part, t0 - t1 AS var_nominal,
               100.0 * (t0 - t1) / t1 AS var_pct
        FROM w WHERE cvegeo = ANY(:cv) ORDER BY t0 DESC NULLS LAST""",
        cv=cvegeos,
    )
    r = muns[0]
    rt0, rt1, rt2 = r["rt0"], r["rt1"], r["rt2"]
    pct_estatal = 100.0 * rt0 / r["est"]
    var = rt0 - rt1
    var_pct = 100.0 * var / rt1
    for nombre, esp in (
        ("ec_total_trabajadores_imss", rt0),
        ("ec_trabajadores_imss_t1", rt1),
        ("ec_porcentaje_trabajadores_asegurados_jalisco", pct_estatal),
        ("ec_porcentaje_variacion_asegurados", var_pct),
        ("ec_var_nominal_imss", var),
        ("ec_var_pct_imss_tabla", var_pct),
    ):
        out.append(check(S, nombre, ctx[nombre], esp))
    out.append(
        check(
            S,
            "ec_total_trabajadores_imss vs total sin filtro sector_economico_4",
            ctx["ec_total_trabajadores_imss"],
            r["rt0_todo"],
            "el total del pipeline excluye filas con sector_economico_4 NULL",
        )
    )

    top = [m for m in muns if m["t0"] is not None][:3]
    for i, m in enumerate(top, 1):
        out.append(
            check_texto(
                S,
                f"ec_municipio_mayor_imss_{i}",
                ctx[f"ec_municipio_mayor_imss_{i}"],
                nombres[m["cvegeo"] - 14000],
            )
        )
        var_p = f"ec_porc_municipio_mayor_imss_{i}"
        out.append(check(S, var_p, ctx[var_p], m["pct_part"]))
    campos = ("t1", "total", "pct_part", "var_nominal", "var_pct")
    esperado = {nombres[i]: dict.fromkeys(campos) for i in ids}
    for m in muns:
        esperado[nombres[m["cvegeo"] - 14000]] = {
            "t1": m["t1"],
            "total": m["t0"],
            "pct_part": m["pct_part"],
            "var_nominal": m["var_nominal"],
            "var_pct": m["var_pct"],
        }
    out += check_tabla(S, "ec_tabla_imss_region", ctx["ec_tabla_imss_region"], esperado)

    # Por grupo (sector_economico_1). Se calculan con y sin filtro de sector_4
    grupos = filas(
        db,
        f"""
        WITH {IMSS_FECHAS}
        SELECT REPLACE(s1.descripcion, 'Div-', '') AS grupo,
               {_sumas("v.")}
        FROM vw_asg_imss v
        JOIN cat_sector_1 s1 ON s1.clave = v.sector_economico_1, fe
        WHERE v.cvegeo = ANY(:cv) AND v.fecha_corte IN (fe.t0, fe.t1, fe.t2)
        GROUP BY s1.descripcion ORDER BY t0 DESC""",
        cv=cvegeos,
    )
    mayor = grupos[0]
    out.append(
        check_texto(
            S,
            "ec_grupo_ec_con_mas_empleos",
            ctx["ec_grupo_ec_con_mas_empleos"],
            mayor["grupo"],
        )
    )
    out.append(
        check(
            S,
            "ec_num_trabajadores_grupo_mayor",
            ctx["ec_num_trabajadores_grupo_mayor"],
            mayor["t0"],
        )
    )
    out.append(
        check(
            S,
            "ec_porcentaje_trabajadores_grupo_mayor",
            ctx["ec_porcentaje_trabajadores_grupo_mayor"],
            100.0 * mayor["t0"] / rt0,
        )
    )
    tabla = [f for f in ctx["ec_tabla_imss_grupos"] if not f.get("es_total")]
    total = next(f for f in ctx["ec_tabla_imss_grupos"] if f.get("es_total"))
    out += check_tabla(
        S,
        "ec_tabla_imss_grupos",
        tabla,
        {
            g["grupo"]: {
                "t2": g["t2"],
                "t1": g["t1"],
                "t0": g["t0"],
                "pct_part": 100.0 * g["t0"] / rt0,
                "var_nominal": g["t0"] - g["t1"],
                "var_pct": 100.0 * (g["t0"] - g["t1"]) / g["t1"] if g["t1"] else None,
            }
            for g in grupos
        },
        clave="grupo",
    )
    for campo, esp in (
        ("t2", rt2),
        ("t1", rt1),
        ("t0", rt0),
        ("pct_part", 100.0),
        ("var_nominal", var),
        ("var_pct", var_pct),
    ):
        out.append(check(S, f"ec_tabla_imss_grupos[Total].{campo}", total[campo], esp))
    # el total de la tabla por grupos debe cuadrar con el total regional; el join con
    # cat_sector_1 ya descarta las filas sin sector_economico_4
    for t, esp in (("t0", rt0), ("t1", rt1), ("t2", rt2)):
        out.append(
            check_suma(
                S,
                f"ec_tabla_imss_grupos: suma de grupos {t} = total regional",
                [g[t] for g in tabla],
                esp,
                0,
                "la consulta por grupos y la de municipios filtran distinto",
            )
        )
    return out


def _agropecuario(ctx, ids, nombres) -> list[Check]:
    out = []
    for clave, sufijo, db, fuente, factor, excluidos in (
        (
            "agricola",
            "agricola",
            "agropecuario_siap",
            "public.stg_agricola g",
            "1000000.0",
            INCOMPLETE_AGRICOLA,
        ),
        (
            "pecuaria",
            "ganado",
            "produccion_ganadera",
            "public.stg_ganadera g JOIN public.cat_productos p ON p.id = g.producto_id"
            " AND p.producto <> 'Ganado En Pie'",
            "1000.0",
            INCOMPLETE_PECUARIA,
        ),
    ):
        incluidos = [i for i in ids if i not in excluidos]
        tabla = "agricola" if clave == "agricola" else "ganadera"
        rows = filas(
            db,
            f"""
            WITH y AS (SELECT MAX(anio) AS a FROM public.stg_{tabla} WHERE entidad_id = 14),
            m AS (
                SELECT g.municipio_id AS mid, g.anio, SUM(g.valor_produccion) / {factor} AS v
                FROM {fuente}, y
                WHERE g.entidad_id = 14 AND g.valor_produccion IS NOT NULL
                  AND g.anio IN (y.a, y.a - 1)
                GROUP BY g.municipio_id, g.anio
            ),
            p AS (
                SELECT m.mid,
                       MAX(m.v) FILTER (WHERE m.anio = y.a) AS a,
                       MAX(m.v) FILTER (WHERE m.anio = y.a - 1) AS p
                FROM m, y GROUP BY m.mid
            ),
            w AS (
                SELECT *, SUM(a) OVER () AS est,
                       SUM(a) FILTER (WHERE mid = ANY(:inc)) OVER () AS ra,
                       SUM(p) FILTER (WHERE mid = ANY(:inc)) OVER () AS rp
                FROM p
            )
            SELECT * FROM w""",
            inc=incluidos,
        )
        r = rows[0]
        ra, rp = r["ra"], r["rp"]
        for var, esp in (
            (f"ec_valor_produccion_{sufijo}", ra),
            (f"ec_porcentaje_respecto_al_estado_{sufijo}", 100.0 * ra / r["est"]),
            (f"ec_{clave}_total_anterior", rp),
            (f"ec_{clave}_total_var_nominal", ra - rp),
            (f"ec_{clave}_total_var_pct", 100.0 * (ra - rp) / rp),
        ):
            out.append(check(S, var, ctx[var], esp))
        por_mid = {m["mid"]: m for m in rows}
        esperado = {}
        for i in ids:
            m = por_mid.get(i) if i in incluidos else None  # excluidos: N/D
            a, p = (m["a"], m["p"]) if m else (None, None)
            esperado[nombres[i]] = {
                "anterior": p,
                "actual": a,
                "distribucion": None if a is None else 100.0 * a / ra,
                "var_nominal": None if a is None or p is None else a - p,
                "var_pct": None if a is None or not p else 100.0 * (a - p) / p,
            }
        out += check_tabla(
            S,
            f"ec_tabla_{clave}_municipios",
            ctx[f"ec_tabla_{clave}_municipios"],
            esperado,
        )
    return out
