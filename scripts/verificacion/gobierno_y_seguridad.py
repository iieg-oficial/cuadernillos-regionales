"""SQL independiente para verificar los valores `gs_*` de una región."""

from core.utils.regions import Region
from scripts.verificacion.comparar import (
    Check,
    check,
    check_tabla,
    check_texto,
    filas,
)

S = "Gobierno y seguridad"
MESES = (
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre "
    "noviembre diciembre"
).split()
PROPIOS = [
    "Impuestos",
    "Cuotas y Aportaciones de Seguridad Social",
    "Contribuciones de Mejoras",
    "Derechos",
    "Productos",
    "Aprovechamientos",
]
# subtipo_delito -> columna de las tablas (docs/variables-gobierno-y-seguridad.md);
# los robos fuera de la lista son "otros"
COLUMNAS = {
    "casa": ["Robo a casa habitación"],
    "vehiculo": ["Robo de vehículo automotor"],
    "transeunte": [
        "Robo a transeúnte en vía pública",
        "Robo a transeúnte en espacio abierto al público",
    ],
    "transporte": [
        "Robo en transporte individual",
        "Robo en transporte público colectivo",
        "Robo en transporte público individual",
    ],
    "negocio": ["Robo a negocio"],
    "autopartes": ["Robo de autopartes"],
    "transportista": ["Robo a transportista"],
    "bancaria": ["Robo a institución bancaria"],
    "ganado": ["Robo de ganado"],
    "homicidio": ["Homicidio doloso"],
    "feminicidio": ["Feminicidio"],
    "lesiones": ["Lesiones dolosas", "Lesiones culposas"],
    "violencia": ["Violencia familiar"],
    "violacion": ["Violación simple", "Violación equiparada"],
    "abuso": ["Abuso sexual", "Acoso sexual"],
}
ROBOS = [*list(COLUMNAS)[:9], "otros"]
SELECCIONADAS = list(COLUMNAS)[9:]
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
DELITOS = "delitos_fuero_comun"
# número de mes (1-12) a partir del nombre en español de la vista
MES_NUM = (
    "array_position(ARRAY['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio',"
    "'Agosto','Septiembre','Octubre','Noviembre','Diciembre'], mes)"
)
POB = (
    "pob AS (SELECT * FROM unnest(CAST(:pm AS int[]), CAST(:pa AS int[]), "
    "CAST(:pv AS float8[])) AS p(mid, anio, pob))"
)


def _pob(anios) -> dict:
    """Población CONAPO (mid, anio, pob) como parámetros para el CTE `pob`."""
    r = filas(
        "conapo",
        """
        SELECT c.cve_mun AS mid, v.anio, v.pob_mit_mun AS pob
        FROM view_indicadores_demograficos v
        JOIN cvegeo_municipalities c ON c.nomgeo = v.municipio AND c.nom_ent = v.entidad
        WHERE v.entidad = 'Jalisco' AND v.anio = ANY(:anios)""",
        anios=list(anios),
    )
    return {
        "pm": [x["mid"] for x in r],
        "pa": [x["anio"] for x in r],
        "pv": [x["pob"] for x in r],
    }


def checks(region: Region, ctx: dict) -> list[Check]:
    ids = [int(m["id"]) for m in region.municipios]
    nombres = {int(m["id"]): m["municipio"] for m in region.municipios}
    out = [check_texto(S, "gs_region_nombre", ctx["gs_region_nombre"], region.nombre)]
    out += _participacion(ctx, ids, nombres)
    out += _ingresos(ctx, ids, nombres)
    anio = _delitos(ctx, ids, nombres, out)
    out += _robos(ctx, ids, nombres, anio)
    out += _carpetas(ctx, ids)
    return out


def _extremos(out, ctx, filas_, campo, vars_mayor, vars_menor, valor_lugar=None):
    """Mayor y menor de `campo` entre `filas_` (empate: gana el primero del catálogo)."""
    con = [f for f in filas_ if f[campo] is not None]
    for variables, fila in (
        (vars_mayor, max(con, key=lambda f: f[campo], default=None)),
        (vars_menor, min(con, key=lambda f: f[campo], default=None)),
    ):
        for var, c in variables.items():
            esp = fila[c] if fila else None
            if c == "municipio":
                out.append(check_texto(S, var, ctx[var], esp))
            else:
                out.append(check(S, var, ctx[var], esp))


def _participacion(ctx, ids, nombres) -> list[Check]:
    db, out = "participacion_ciudadana", []
    anios = [
        r["anio"]
        for r in filas(
            db,
            "SELECT DISTINCT anio FROM stg_participacion WHERE entidad_id = 14 "
            "ORDER BY anio DESC LIMIT 3",
        )
    ]
    for var, a in zip(
        (
            "gs_anio_elecciones",
            "gs_penultimo_anio_eleccion",
            "gs_antepenultimo_anio_eleccion",
        ),
        anios,
    ):
        out.append(check(S, var, ctx[var], a))
    rows = filas(
        db,
        """
        SELECT municipio_id AS mid, anio, porc_participacion AS pct,
               RANK() OVER (PARTITION BY anio ORDER BY porc_participacion DESC) AS lugar
        FROM stg_participacion
        WHERE entidad_id = 14 AND anio = ANY(:anios) AND porc_participacion IS NOT NULL""",
        anios=anios,
    )
    por = {(r["mid"], r["anio"]): r for r in rows}
    ultimo = [
        {
            "municipio": nombres[i],
            "pct": (por.get((i, anios[0])) or {}).get("pct"),
            "lugar": (por.get((i, anios[0])) or {}).get("lugar"),
        }
        for i in ids
    ]
    _extremos(
        out,
        ctx,
        ultimo,
        "pct",
        {
            "gs_municipio_mayor_participacion_regional": "municipio",
            "gs_porc_municipio_mayor_participacion_regional": "pct",
            "gs_lugar_estatal_mayor_participacion_regional": "lugar",
        },
        {
            "gs_municipio_menor_participacion_regional": "municipio",
            "gs_porc_municipio_menor_participacion_regional": "pct",
            "gs_lugar_estatal_menor_participacion_regional": "lugar",
        },
    )
    esperado = {}
    for i in ids:
        e = {}
        for a, p in zip(anios[::-1], ("antepenultimo", "penultimo", "ultimo")):
            r = por.get((i, a)) or {}
            e[f"pct_{p}"], e[f"pos_{p}"] = r.get("pct"), r.get("lugar")
        esperado[nombres[i]] = e
    out += check_tabla(
        S, "gs_tabla_participacion", ctx["gs_tabla_participacion"], esperado
    )
    return out


def _ingresos(ctx, ids, nombres) -> list[Check]:
    db, out = "efipem", []
    anios = [
        r["anio"]
        for r in filas(
            db,
            """
            SELECT DISTINCT anio FROM vw_efipem
            WHERE cve_ent = 14 AND tema = 'Ingresos' AND clasificador = 'Tema'
              AND concepto = 'Total de ingresos' ORDER BY anio DESC LIMIT 2""",
        )
    ]
    out.append(check(S, "gs_anio_efipem", ctx["gs_anio_efipem"], anios[0]))
    out.append(
        check(S, "gs_anio_anterior_efipem", ctx["gs_anio_anterior_efipem"], anios[1])
    )
    rows = filas(
        db,
        f"""
        WITH {POB},
        t AS (
            SELECT cve_mun AS mid, anio,
                MAX(valor) FILTER (WHERE clasificador = 'Tema'
                    AND concepto = 'Total de ingresos') AS total,
                SUM(valor) FILTER (WHERE clasificador = 'Capítulo'
                    AND concepto = ANY(:propios)) AS propios
            FROM vw_efipem
            WHERE cve_ent = 14 AND tema = 'Ingresos' AND anio = ANY(:anios)
            GROUP BY cve_mun, anio
        ),
        m AS (
            SELECT t.mid, t.anio, 100.0 * COALESCE(propios, 0) / total AS pct,
                   total / NULLIF(pob.pob, 0) AS pc
            FROM t LEFT JOIN pob ON pob.mid = t.mid AND pob.anio = t.anio
            WHERE total > 0
        )
        SELECT *,
            RANK() OVER (PARTITION BY anio ORDER BY pct DESC) AS lugar_pct,
            CASE WHEN pc IS NOT NULL THEN
                RANK() OVER (PARTITION BY anio, pc IS NULL ORDER BY pc DESC) END
                AS lugar_pc
        FROM m""",
        anios=anios,
        propios=PROPIOS,
        **_pob(anios),
    )
    por = {(r["mid"], r["anio"]): r for r in rows}
    actuales = [
        {
            "municipio": nombres[i],
            **(por.get((i, anios[0])) or {"pct": None, "pc": None}),
        }
        for i in ids
    ]
    _extremos(
        out,
        ctx,
        actuales,
        "pct",
        {
            "gs_municipio_mayor_ingresos_propios_region": "municipio",
            "gs_porc_mayor_ingresos_propios_region": "pct",
        },
        {
            "gs_municipio_menor_ingresos_propios_region": "municipio",
            "gs_porc_menor_ingresos_propios_region": "pct",
        },
    )
    _extremos(
        out,
        ctx,
        actuales,
        "pc",
        {"gs_municipio_mayor_ingresos_per_capita_region": "municipio"},
        {"gs_municipio_menor_ingresos_per_capita_region": "municipio"},
    )
    esperado = {}
    for i in ids:
        e = {}
        for a, s in ((anios[1], "ant"), (anios[0], "act")):
            r = por.get((i, a)) or {}
            e[f"pct_ing_{s}"], e[f"pos_ing_{s}"] = r.get("pct"), r.get("lugar_pct")
            e[f"pc_{s}"], e[f"pos_pc_{s}"] = r.get("pc"), r.get("lugar_pc")
        esperado[nombres[i]] = e
    out += check_tabla(S, "gs_tabla_ingresos", ctx["gs_tabla_ingresos"], esperado)
    return out


def _delitos(ctx, ids, nombres, out) -> int:
    """Agrega los checks de tasas a `out`; devuelve el año de seguridad."""
    anios = [
        r["anio"]
        for r in filas(
            DELITOS,
            """
            SELECT anio FROM vw_delitos_comparables_general WHERE clave_ent = '14'
            GROUP BY anio HAVING COUNT(DISTINCT mes) = 12 ORDER BY anio DESC LIMIT 2""",
        )
    ]
    act, ant = anios
    out.append(check(S, "gs_anio_seguridad", ctx["gs_anio_seguridad"], act))
    out.append(
        check(S, "gs_anio_anterior_seguridad", ctx["gs_anio_anterior_seguridad"], ant)
    )
    pob = _pob(anios)
    rows = filas(
        DELITOS,
        f"""
        WITH {POB},
        c AS (
            SELECT substr(cve_municipio, 3)::int AS mid, anio, SUM(conteo) AS n
            FROM vw_delitos_comparables_general
            WHERE clave_ent = '14' AND anio = ANY(:anios) GROUP BY 1, 2
        ),
        t AS (
            SELECT p.mid,
                1e5 * COALESCE(MAX(c.n) FILTER (WHERE c.anio = :ant), 0)
                    / NULLIF(MAX(p.pob) FILTER (WHERE p.anio = :ant), 0) AS ta,
                1e5 * COALESCE(MAX(c.n) FILTER (WHERE c.anio = :act), 0)
                    / NULLIF(MAX(p.pob) FILTER (WHERE p.anio = :act), 0) AS tc
            FROM pob p LEFT JOIN c ON c.mid = p.mid AND c.anio = p.anio
            WHERE p.anio = ANY(:anios) GROUP BY p.mid
        ),
        v AS (SELECT *, 100.0 * (tc - ta) / NULLIF(ta, 0) AS var FROM t)
        SELECT mid, ta AS valor_anterior, tc AS valor_actual, var AS variacion,
            RANK() OVER (ORDER BY ta) AS lugar_anterior,
            RANK() OVER (ORDER BY tc) AS lugar_actual,
            RANK() OVER (ORDER BY var) AS lugar_variacion
        FROM v""",
        anios=anios,
        ant=ant,
        act=act,
        **pob,
    )
    por = {r["mid"]: r for r in rows}
    campos = (
        "valor_anterior",
        "lugar_anterior",
        "valor_actual",
        "lugar_actual",
        "variacion",
        "lugar_variacion",
    )
    nota = "variación 0.00 cuando la tasa anterior es 0/N/D (la regla es N/D)"
    out += check_tabla(
        S,
        "gs_tabla_delitos",
        ctx["gs_tabla_delitos"],
        {nombres[i]: {c: (por.get(i) or {}).get(c) for c in campos} for i in ids},
        nota=nota,
    )
    # tasa regional: Σ carpetas / Σ población × 100 000 (año a año)
    reg = filas(
        DELITOS,
        f"""
        WITH {POB}
        SELECT p.anio,
            1e5 * (SELECT COALESCE(SUM(conteo), 0) FROM vw_delitos_comparables_general
                   WHERE clave_ent = '14' AND anio = p.anio
                     AND substr(cve_municipio, 3)::int = ANY(:ids))
                / SUM(p.pob) AS tasa
        FROM pob p WHERE p.mid = ANY(:ids) AND p.anio = ANY(:anios) GROUP BY p.anio""",
        ids=ids,
        anios=anios,
        **pob,
    )
    t = {r["anio"]: r["tasa"] for r in reg}
    out.append(
        check(S, "gs_tasa_delitos_regional", ctx["gs_tasa_delitos_regional"], t[act])
    )
    out.append(
        check(
            S,
            "gs_variacion_porc_tasa_regional",
            ctx["gs_variacion_porc_tasa_regional"],
            100.0 * (t[act] - t[ant]) / t[ant],
        )
    )
    en_region = [{"municipio": nombres[i], **por[i]} for i in ids if i in por]
    _extremos(
        out,
        ctx,
        en_region,
        "valor_actual",
        {
            "gs_municipio_mayor_tasa_delitos": "municipio",
            "gs_lugar_estatal_mayor_tasa": "lugar_actual",
        },
        {
            "gs_municipio_menor_tasa_delitos": "municipio",
            "gs_tasa_municipio_menor": "valor_actual",
            "gs_lugar_estatal_menor_tasa": "lugar_actual",
        },
    )
    return act


def _robos(ctx, ids, nombres, anio) -> list[Check]:
    pares = [(s, c) for c, ss in COLUMNAS.items() for s in ss]
    cls = ", ".join(f"('{s}', '{c}')" for s, c in pares)
    base = f"""
        WITH cls(subtipo, col) AS (VALUES {cls}),
        d AS (
            SELECT substr(v.cve_municipio, 3)::int AS mid,
                   COALESCE(c.col, CASE WHEN v.tipo_delito = 'Robo' THEN 'otros' END) AS col,
                   SUM(v.conteo) AS n
            FROM vw_delitos_comparables_general v
            LEFT JOIN cls c ON c.subtipo = v.subtipo_delito
            WHERE v.clave_ent = '14' AND v.anio = :anio GROUP BY 1, 2
        )"""
    tot = {
        r["col"]: r
        for r in filas(
            DELITOS,
            base
            + """
            SELECT col, SUM(n) FILTER (WHERE mid = ANY(:ids)) AS region, SUM(n) AS estatal
            FROM d WHERE col IS NOT NULL GROUP BY col""",
            anio=anio,
            ids=ids,
        )
    }
    por = {
        (r["mid"], r["col"]): r["n"]
        for r in filas(
            DELITOS,
            base
            + " SELECT mid, col, n FROM d WHERE col IS NOT NULL AND mid = ANY(:ids)",
            anio=anio,
            ids=ids,
        )
    }

    def region(c):
        return (tot.get(c) or {}).get("region") or 0

    def estatal(c):
        return (tot.get(c) or {}).get("estatal") or 0

    out = []
    robos_region = sum(region(c) for c in ROBOS)
    out.append(
        check(S, "gs_robos_total_region", ctx["gs_robos_total_region"], robos_region)
    )
    out.append(
        check(
            S,
            "gs_porc_robos_region_entidad",
            ctx["gs_porc_robos_region_entidad"],
            100.0 * robos_region / sum(estatal(c) for c in ROBOS),
        )
    )
    # 3 subtipos de robo con más carpetas en la región, sin "otros"
    orden = sorted(NOMBRE_ROBO, key=lambda c: -region(c))[:3]
    for i, c in enumerate(orden, 1):
        out.append(
            check_texto(
                S,
                f"gs_subtipo_robo_mayor_{i}",
                ctx[f"gs_subtipo_robo_mayor_{i}"],
                NOMBRE_ROBO[c],
            )
        )
        v = f"gs_subtipo_robo_mayor_{i}_total"
        out.append(check(S, v, ctx[v], region(c)))
    for c in ROBOS:
        out.append(
            check(S, f"gs_robos_total_{c}", ctx[f"gs_robos_total_{c}"], region(c))
        )
    for c in SELECCIONADAS:
        out.append(
            check(S, f"gs_delitos_total_{c}", ctx[f"gs_delitos_total_{c}"], region(c))
        )
    for c, n in (
        ("homicidio", "homicidios"),
        ("feminicidio", "feminicidios"),
        ("lesiones", "lesiones"),
        ("violencia", "violencia_familiar"),
    ):
        out.append(check(S, f"gs_{n}_region", ctx[f"gs_{n}_region"], region(c)))
        v = f"gs_porc_{n}_region_estatal"
        out.append(check(S, v, ctx[v], 100.0 * region(c) / estatal(c)))

    def tabla(cols, claves):
        return {
            nombres[i]: {k: por.get((i, c), 0) for c, k in zip(cols, claves)}
            for i in ids
        }

    out += check_tabla(
        S,
        "gs_tabla_robos_p1",
        ctx["gs_tabla_robos_p1"],
        tabla(ROBOS[:5], ["robo_" + c for c in ROBOS[:5]]),
    )
    p2 = ["robo_banco" if c == "bancaria" else "robo_" + c for c in ROBOS[5:]]
    out += check_tabla(
        S, "gs_tabla_robos_p2", ctx["gs_tabla_robos_p2"], tabla(ROBOS[5:], p2)
    )
    out += check_tabla(
        S,
        "gs_tabla_delitos_seleccionados",
        ctx["gs_tabla_delitos_seleccionados"],
        tabla(SELECCIONADAS, SELECCIONADAS),
    )
    return out


def _carpetas(ctx, ids) -> list[Check]:
    """Ventana de los 12 meses más recientes de la vista; Σ regional."""
    r = filas(
        DELITOS,
        f"""
        WITH m AS (
            SELECT anio * 12 + {MES_NUM} - 1 AS idx, substr(cve_municipio, 3)::int AS mid,
                   conteo
            FROM vw_delitos_comparables_general WHERE clave_ent = '14'
        ),
        u AS (SELECT MAX(idx) AS fin FROM m)
        SELECT u.fin, SUM(conteo) FILTER (WHERE mid = ANY(:ids)
                 AND idx BETWEEN u.fin - 11 AND u.fin) AS total
        FROM m, u GROUP BY u.fin""",
        ids=ids,
    )[0]

    def etiqueta(idx):
        return f"{MESES[idx % 12]} de {idx // 12}"

    return [
        check_texto(
            S,
            "gs_periodo_carpetas_inicio",
            ctx["gs_periodo_carpetas_inicio"],
            etiqueta(r["fin"] - 11),
        ),
        check_texto(
            S,
            "gs_periodo_carpetas_fin",
            ctx["gs_periodo_carpetas_fin"],
            etiqueta(r["fin"]),
        ),
        check(
            S,
            "gs_carpetas_region_periodo",
            ctx["gs_carpetas_region_periodo"],
            r["total"],
        ),
    ]
