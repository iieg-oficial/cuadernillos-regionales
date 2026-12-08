"""SQL independiente para verificar los valores `ge_*` de una región.

Geografía llega precalculada en `cuadernillos_geo.cuadernillos_tab`; aquí se
comprueba (1) la membresía de municipios, (2) que el contexto sea fiel a la BD y
(3) la consistencia interna de la BD (regional contra detalle municipal).
"""

import re
from pathlib import Path

from core.utils.regions import Region
from scripts.verificacion.comparar import (
    DIFF,
    ND_CONSISTENTE,
    OK,
    Check,
    _normaliza,
    check,
    check_texto,
    filas,
)

S = "Geografía"
DB = "cuadernillos_geo"
T = "cuadernillos_tab"
WIND_DATA = Path("assets/maps/geografia/viento_era5_2025.json")
MESES = dict(
    zip(
        "ene feb mar abr may jun jul ago sep oct nov dic".split(),
        "enero febrero marzo abril mayo junio julio agosto septiembre octubre "
        "noviembre diciembre".split(),
        strict=True,
    )
)
# (tabla, columna de categoría, columna de superficie, dominante, pct, segundo, pct)
DISTRIBUCIONES = [
    ("ge_geo_unidades_geologicas", "roca", "superficie_ha", "ge_geo_dominante"),
    ("ge_ed_tipos_suelo", "tipo_suelo", "superficie_ha", "ge_ed_dominante"),
    ("ge_tp_pendientes", "categoria", "superficie_ha", "ge_tp_dominante"),
    (
        "ge_cl_clasificaciones",
        "clasificacion_climatica",
        "superficie_ha",
        ("ge_cl_tipo_predominante", "ge_cl_pct_predominante"),
        ("ge_cl_secundario", "ge_cl_secundario_pct"),
    ),
    ("ge_usv_clasificacion", "grupo", "superficie_ha", "ge_usv_dominante"),
    ("ge_ndvi_categorias", "categoria", "superficie_ha_aj", "ge_ndvi_dominante"),
    ("ge_ndwi_categorias", "categoria", "superficie_ha_aj", "ge_ndwi_dominante"),
    ("ge_ds_categorias", "categoria", "superficie_ha", "ge_ds_dominante"),
    (
        "ge_er_categorias",
        "categoria",
        "superficie_ha",
        ("ge_er_dominante_rango", "ge_er_dominante_pct"),
        ("ge_er_secundario_rango", "ge_er_secundario_pct"),
    ),
    (
        "ge_ee_categorias",
        "categoria",
        "superficie_ha",
        ("ge_ee_dominante_rango", "ge_ee_dominante_pct"),
        ("ge_ee_secundario_rango", "ge_ee_secundario_pct"),
    ),
    ("ge_itur_clasificaciones", "categoria", "superficie_ha", "ge_itur_dominante"),
    (
        "ge_cu_ordenamiento",
        "categoria",
        "superficie_ha",
        ("ge_cu_ordenamiento_predominante", "ge_cu_pct_ordenamiento_predominante"),
        None,
    ),
]
# las variables *_rango de erosión muestran el rango t/ha/año de la categoría
RANGOS_EROSION = {
    "Erosión muy baja": ">0 a <5",
    "Erosión baja": "5 a <10",
    "Erosión leve": "10 a <25",
    "Erosión moderada": "25 a <50",
    "Erosión grave": "50 a <100",
    "Erosión muy grave": "100 a <200",
    "Erosión extrema": "≥200",
}
# (tabla municipal, columna, variable municipio, variable valor, orden)
EXTREMOS = [
    ("ge_pp_municipios", "precipitacion_anual", "ge_pp_municipio_mayor", "ge_pp_precipitacion_municipio_mayor", "DESC"),
    ("ge_pp_municipios", "precipitacion_anual", "ge_pp_municipio_menor", "ge_pp_precipitacion_municipio_menor", "ASC"),
    ("ge_tm_municipios", "media_anual", "ge_tm_municipio_media_mayor", "ge_tm_media_mayor_municipal", "DESC"),
    ("ge_tm_municipios", "media_anual", "ge_tm_municipio_media_menor", "ge_tm_media_menor_municipal", "ASC"),
    ("ge_ndvi_municipios", "vegetacion_moderada_densa_pct", "ge_ndvi_municipio_mayor_moderada_densa", "ge_ndvi_pct_mayor_moderada_densa", "DESC"),
    ("ge_ndvi_municipios", "vegetacion_moderada_densa_pct", "ge_ndvi_municipio_menor_moderada_densa", "ge_ndvi_pct_menor_moderada_densa", "ASC"),
    ("ge_ndwi_municipios", "humedad_moderada_alta_pct", "ge_ndwi_municipio_mayor_moderada_alta", "ge_ndwi_pct_mayor_moderada_alta", "DESC"),
    ("ge_ndwi_municipios", "humedad_moderada_alta_pct", "ge_ndwi_municipio_menor_moderada_alta", "ge_ndwi_pct_menor_moderada_alta", "ASC"),
    ("ge_ds_municipios", "sequedad_alta_pct", "ge_ds_municipio_mayor_sequedad", "ge_ds_pct_mayor_sequedad", "DESC"),
    ("ge_ds_municipios", "sequedad_alta_pct", "ge_ds_municipio_menor_sequedad", "ge_ds_pct_menor_sequedad", "ASC"),
    ("ge_er_municipios", "perdida_mayor_50_pct", "ge_er_municipio_mayor_50", "ge_er_pct_municipio_mayor_50", "DESC"),
    ("ge_er_municipios", "perdida_mayor_50_pct", "ge_er_municipio_menor_50", "ge_er_pct_municipio_menor_50", "ASC"),
    ("ge_ee_municipios", "perdida_mayor_50_pct", "ge_ee_municipio_mayor_50", "ge_ee_pct_municipio_mayor_50", "DESC"),
    ("ge_ee_municipios", "perdida_mayor_50_pct", "ge_ee_municipio_menor_50", "ge_ee_pct_municipio_menor_50", "ASC"),
    ("ge_anp_municipios", "superficie_protegida_pct", "ge_anp_municipio_mayor_proteccion", "ge_anp_pct_municipio_mayor_proteccion", "DESC"),
    ("ge_anp_municipios", "superficie_protegida_pct", "ge_anp_municipio_menor_proteccion", "ge_anp_pct_municipio_menor_proteccion", "ASC"),
    ("ge_anp_municipios", "humedales_pct", "ge_anp_municipio_mayor_humedales", "ge_anp_pct_municipio_mayor_humedales", "DESC"),
    ("ge_usv_municipios", "agricultura_pct", "ge_usv_municipio_mayor_agricultura", "ge_usv_pct_mayor_agricultura", "DESC"),
    ("ge_usv_municipios", "bosque_pct", "ge_usv_municipio_mayor_bosque", "ge_usv_pct_mayor_bosque", "DESC"),
    ("ge_usv_municipios", "asentamientos_pct", "ge_usv_municipio_mayor_asentamiento", "ge_usv_pct_mayor_asentamiento", "DESC"),
    ("ge_itur_municipios", "urbano_ampliado_pct", "ge_itur_municipio_mayor_urbano", "ge_itur_pct_mayor_urbano", "DESC"),
    ("ge_itur_municipios", "urbano_ampliado_pct", "ge_itur_municipio_menor_urbano", "ge_itur_pct_menor_urbano", "ASC"),
    ("ge_tp_municipios", "pendiente_mayor_30_pct", "ge_tp_municipio_mayor_pendiente_fuerte", "ge_tp_porcentaje_mayor_pendiente_fuerte", "DESC"),
    ("ge_tp_municipios", "pendiente_mayor_30_pct", "ge_tp_municipio_menor_pendiente_fuerte", "ge_tp_porcentaje_menor_pendiente_fuerte", "ASC"),
    ("ge_tp_municipios", "pendiente_hasta_5_pct", "ge_tp_municipio_mayor_pendiente_suave", "ge_tp_porcentaje_mayor_pendiente_suave", "DESC"),
    ("ge_geo_municipios", "indice_shannon", "ge_geo_municipio_diversidad_mayor", "ge_geo_municipio_diversidad_mayor_indice", "DESC"),
    ("ge_geo_municipios", "indice_shannon", "ge_geo_municipio_diversidad_menor", "ge_geo_municipio_diversidad_menor_indice", "ASC"),
    ("ge_ed_municipios", "indice_shannon", "ge_ed_municipio_diversidad_mayor", "ge_ed_municipio_diversidad_mayor_indice", "DESC"),
    ("ge_ed_municipios", "indice_shannon", "ge_ed_municipio_diversidad_menor", "ge_ed_municipio_diversidad_menor_indice", "ASC"),
    ("ge_cl_municipios", "indice_shannon", "ge_cl_municipio_diversidad_mayor", "ge_cl_municipio_diversidad_mayor_indice", "DESC"),
    ("ge_cl_municipios", "indice_shannon", "ge_cl_municipio_diversidad_menor", "ge_cl_municipio_diversidad_menor_indice", "ASC"),
]  # fmt: skip
# (variable, tabla, columna de categoría, regex de las categorías que se suman)
SUMAS_CATEGORIAS = [
    ("ge_ndvi_pct_moderada_densa_region", "ge_ndvi_categorias", "categoria", "moderada|densa"),
    ("ge_ndwi_pct_moderada_alta_region", "ge_ndwi_categorias", "categoria", "moderada|alta"),
    ("ge_ds_pct_severa_extrema_excepcional_region", "ge_ds_categorias", "categoria", "severa|extrema|excepcional"),
    ("ge_er_pct_mayor_50_region", "ge_er_categorias", "categoria", "grave|extrema"),
    ("ge_ee_pct_mayor_50_region", "ge_ee_categorias", "categoria", "grave|extrema"),
    ("ge_itur_pct_urbano_ampliado_region", "ge_itur_clasificaciones", "categoria", "^urbano"),
    ("ge_tp_pct_mayor_30_region", "ge_tp_pendientes", "categoria", "^mayor a 30"),
    ("ge_cu_pct_con_disponibilidad", "ge_cu_disponibilidad", "categoria", "^con "),
    ("ge_cu_pct_sin_disponibilidad", "ge_cu_disponibilidad", "categoria", "^sin "),
]  # fmt: skip


def _sin_escape(x) -> str:
    return str(x).replace("\\", "")


def _uno(sql: str, **p) -> dict:
    r = filas(DB, sql, **p)
    return r[0] if r else {}


def _tol(var, valor, objetivo, tol, nota="") -> Check:
    ok = valor is not None and abs(valor - objetivo) <= tol
    return Check(
        S,
        var,
        "N/D" if valor is None else f"{valor:,.4f}",
        f"{objetivo:,.4f}",
        OK if ok else DIFF,
        "" if ok else nota,
    )


def _suma(*valores):
    return None if any(v is None for v in valores) else sum(valores)


def _menor(var, valor, limite, tol) -> Check:
    """Verifica `valor <= limite`; `tol` solo absorbe precisión numérica."""
    ok = valor is not None and limite is not None and valor <= limite + tol
    return Check(
        S,
        var,
        "N/D" if valor is None else f"{valor:,.4f}",
        "N/D" if limite is None else f"<= {limite:,.4f}",
        OK if ok else DIFF,
        "" if ok else "relación entre superficies inválida",
    )


def _celda(var, mostrado, valor, nota="") -> Check:
    if mostrado is None:
        return Check(S, var, "ausente", str(valor), DIFF, "falta en el contexto")
    if isinstance(valor, str):
        return check_texto(S, var, _sin_escape(mostrado), valor, nota)
    if valor is not None and "$" in str(mostrado):  # "$< 0.001$": valor casi cero
        lim = float(re.search(r"[\d.]+", str(mostrado)).group())
        ok = 0 < abs(valor) < lim and (valor < 0) == ("-" in str(mostrado))
        return Check(S, var, str(mostrado), str(valor), OK if ok else DIFF, nota)
    return check(S, var, mostrado, valor, nota)


def checks(region: Region, ctx: dict) -> list[Check]:
    reg = _uno(
        f"SELECT * FROM {T}.ge_regiones WHERE nombre_region = :n", n=region.nombre
    )
    c = reg["clave_region"]
    tablas = [
        r["table_name"]
        for r in filas(
            DB,
            "SELECT DISTINCT table_name FROM information_schema.columns "
            "WHERE table_schema = :s AND column_name = 'orden' ORDER BY 1",
            s=T,
        )
    ]
    det = {
        t: filas(
            DB, f"SELECT * FROM {T}.{t} WHERE clave_region = :c ORDER BY orden", c=c
        )
        for t in tablas
    }
    out = _membresia(region, reg, det)
    out += _pasa(ctx, reg, det)
    out += _consistencia(ctx, reg, c)
    if not WIND_DATA.is_file():
        out.append(
            Check(
                S,
                "ge_dg_viento_*",
                "sin gráfica"
                if not ctx.get("ge_dg_viento_grafica_activa")
                else "activa",
                "falta viento_era5_2025.json",
                ND_CONSISTENTE,
                "brecha conocida: insumo ERA5 no entregado",
            )
        )
    return out


def _membresia(region, reg, det) -> list[Check]:
    esperado = {_normaliza(m["municipio"]): m["municipio"] for m in region.municipios}

    def cmp(var, nombres) -> Check:
        vistos = {_normaliza(n): n for n in nombres}
        falta = sorted(esperado[k] for k in esperado.keys() - vistos.keys())
        sobra = sorted(vistos[k] for k in vistos.keys() - esperado.keys())
        nota = f"faltan: {falta}; sobran: {sobra}"
        return Check(
            S,
            var,
            f"{len(vistos)} municipios",
            f"{len(esperado)} (regiones.json)",
            DIFF if falta or sobra else OK,
            nota,
        )

    out = [
        Check(
            S,
            "ge_dg_numero_municipios",
            str(reg["ge_dg_numero_municipios"]),
            str(len(esperado)),
            OK if reg["ge_dg_numero_municipios"] == len(esperado) else DIFF,
            "distinto del número de municipios en regiones.json",
        )
    ]
    lista = re.split(r", | y (?=[^,]*$)", reg["ge_dg_municipios_integrantes"])
    out.append(cmp("ge_dg_municipios_integrantes", lista))
    for t, rows in det.items():
        if rows and "municipio" in rows[0]:
            out.append(cmp(f"{t}.municipio", [r["municipio"] for r in rows]))
    # variables escalares que nombran un municipio (mayor/menor ...)
    nombrados = {
        k: v
        for k, v in reg.items()
        if "municipio" in k and isinstance(v, str) and "pct" not in k
        and k != "ge_dg_municipios_integrantes"
    }  # fmt: skip
    fuera = [f"{k}={v}" for k, v in nombrados.items() if _normaliza(v) not in esperado]
    out.append(
        Check(
            S,
            f"ge_*_municipio_* ({len(nombrados)} variables)",
            f"{len(nombrados) - len(fuera)} dentro",
            f"{len(nombrados)} dentro de la región",
            DIFF if fuera else OK,
            f"fuera de la región: {fuera}",
        )
    )
    return out


def _pasa(ctx, reg, det) -> list[Check]:
    out = [_celda(k, ctx.get(k), v) for k, v in reg.items()]
    for t, rows in det.items():
        cr = ctx.get(t)
        if cr is None or len(cr) != len(rows):
            n = "ausente" if cr is None else len(cr)
            out.append(Check(S, t, f"{n} filas", f"{len(rows)} filas", DIFF, "filas"))
            continue
        for fila_ctx, fila in zip(cr, rows, strict=True):
            for col, v in fila.items():
                if col not in ("clave_region", "orden"):
                    var = f"{t}[{fila['orden']}].{col}"
                    out.append(_celda(var, fila_ctx.get(col), v))
    return out


def _consistencia(ctx, reg, c) -> list[Check]:
    out = []
    area = reg["ge_dg_superficie_region_km2"] * 100  # ha
    # superficie regional = Σ superficie de las unidades geológicas / 100
    r = _uno(
        f"SELECT SUM(superficie_ha) / 100 AS v FROM {T}.ge_geo_unidades_geologicas "
        "WHERE clave_region = :c",
        c=c,
    )
    out.append(
        check(
            S, "ge_dg_superficie_region_km2", ctx["ge_dg_superficie_region_km2"], r["v"]
        )
    )
    r = _uno(
        f"SELECT COUNT(*) AS v FROM {T}.ge_geo_municipios WHERE clave_region = :c", c=c
    )
    out.append(
        check(
            S,
            "ge_dg_numero_municipios (conteo)",
            ctx["ge_dg_numero_municipios"],
            r["v"],
        )
    )

    for tabla, cat, sup, *tops in DISTRIBUCIONES:
        r = _uno(
            f"SELECT SUM(porcentaje) AS p, SUM({sup}) AS s, "
            f"MAX(ABS(porcentaje - 100 * {sup} / :a)) AS d "
            f"FROM {T}.{tabla} WHERE clave_region = :c",
            c=c,
            a=area,
        )
        out.append(_tol(f"{tabla}: Σ porcentaje", r["p"], 100, 0.5, "no suma 100"))
        out.append(
            _tol(
                f"{tabla}: Σ superficie_ha vs región",
                r["s"],
                area,
                area * 1e-3,
                "no cubre la región",
            )
        )
        out.append(
            _tol(
                f"{tabla}: máx |pct - sup/área·100|",
                r["d"],
                0,
                0.01,
                "pct no corresponde a la superficie",
            )
        )
        top = filas(
            DB,
            f"SELECT {cat} AS n, porcentaje AS p FROM {T}.{tabla} "
            "WHERE clave_region = :c ORDER BY porcentaje DESC, orden LIMIT 2",
            c=c,
        )
        for fila, vars_ in zip(top, tops, strict=False):
            if vars_ is None:
                continue
            nombre, pct = vars_ if isinstance(vars_, tuple) else (vars_, vars_ + "_pct")
            esperado = (
                RANGOS_EROSION.get(fila["n"], fila["n"])
                if "rango" in nombre
                else fila["n"]
            )
            out.append(
                _celda(nombre, ctx.get(nombre), esperado, "no es la categoría top")
            )
            out.append(_celda(pct, ctx.get(pct), fila["p"], "pct de la categoría top"))
        if len(tops) == 1 and isinstance(tops[0], str):  # segundo con nombres derivados
            base = tops[0].replace("dominante", "secundario")
            if len(top) > 1:
                out.append(
                    _celda(base, ctx.get(base), top[1]["n"], "no es la 2.a categoría")
                )
                out.append(
                    _celda(
                        base + "_pct", ctx.get(base + "_pct"), top[1]["p"], "pct 2.a"
                    )
                )

    for var, tabla, cat, rx in SUMAS_CATEGORIAS:
        r = _uno(
            f"SELECT COALESCE(SUM(porcentaje), 0) AS v FROM {T}.{tabla} "
            f"WHERE clave_region = :c AND {cat} ~* :rx",
            c=c,
            rx=rx,
        )
        out.append(
            _celda(var, ctx.get(var), r["v"], f"≠ Σ porcentaje de {tabla} ({rx})")
        )

    for tabla, col, nombre, valor, orden in EXTREMOS:
        r = _uno(
            f"SELECT municipio AS n, {col} AS v FROM {T}.{tabla} "
            f"WHERE clave_region = :c AND {col} IS NOT NULL ORDER BY {col} {orden}, orden LIMIT 1",
            c=c,
        )
        out.append(_celda(nombre, ctx.get(nombre), r["n"], f"{orden} de {tabla}.{col}"))
        out.append(_celda(valor, ctx.get(valor), r["v"], f"{orden} de {tabla}.{col}"))

    out += _aguas_anp(ctx, c)
    out += _servicios(ctx, c)
    out += _clima(ctx, c)
    return out


def _aguas_anp(ctx, c) -> list[Check]:
    """Acuíferos y ANP: porcentajes = superficie / superficie regional."""
    pares = [
        ("ge_ac_pct_con_disponibilidad", "ge_ac_sup_con_disponibilidad"),
        ("ge_ac_pct_sin_disponibilidad", "ge_ac_sup_sin_disponibilidad"),
        (
            "ge_ac_pct_sin_informacion_disponibilidad",
            "ge_ac_sup_sin_informacion_disponibilidad",
        ),
        ("ge_ac_pct_sobreexplotado", "ge_ac_sup_sobreexplotado"),
        ("ge_ac_pct_no_sobreexplotado", "ge_ac_sup_no_sobreexplotado"),
        (
            "ge_ac_pct_sin_informacion_condicion",
            "ge_ac_sup_sin_informacion_condicion",
        ),
        ("ge_anp_pct_superficie_protegida", "ge_anp_superficie_protegida_ha"),
        ("ge_anp_pct_humedales", "ge_anp_superficie_humedales_ha"),
        ("ge_anp_pct_federal", "ge_anp_sup_federal"),
        ("ge_anp_pct_estatal", "ge_anp_sup_estatal"),
        ("ge_anp_pct_municipal", "ge_anp_sup_municipal"),
        ("ge_anp_pct_advc", "ge_anp_sup_advc"),
        ("ge_anp_pct_ramsar", "ge_anp_sup_ramsar"),
        ("ge_anp_pct_figuras_conservacion", "ge_anp_sup_figuras_conservacion"),
    ]
    sel = ", ".join(
        f"100 * {s} / (ge_dg_superficie_region_km2 * 100) AS {p}" for p, s in pares
    )
    r = _uno(f"SELECT {sel} FROM {T}.ge_regiones WHERE clave_region = :c", c=c)
    out = [
        _celda(p, ctx.get(p), r[p], f"≠ {s} / superficie regional") for p, s in pares
    ]
    r = _uno(
        f"""SELECT ge_ac_pct_con_disponibilidad + ge_ac_pct_sin_disponibilidad
        + ge_ac_pct_sin_informacion_disponibilidad AS a,
        ge_ac_pct_sobreexplotado + ge_ac_pct_no_sobreexplotado
        + ge_ac_pct_sin_informacion_condicion AS b,
        ge_anp_sup_advc AS advc, ge_anp_sup_federal AS fed,
        ge_anp_sup_federal + ge_anp_sup_estatal + ge_anp_sup_municipal AS s,
        ge_anp_superficie_protegida_ha AS p,
        ge_anp_sup_ramsar AS ram, ge_anp_sup_figuras_conservacion AS fig,
        ge_dg_superficie_region_km2 * 100 AS sup_reg,
        ge_anp_sup_humedales - ge_anp_superficie_humedales_ha AS h
        FROM {T}.ge_regiones WHERE clave_region = :c""",
        c=c,
    )
    out.append(
        _tol("ge_ac: disponibilidad (%)", r["a"], 100, 0.01, "no suma 100")
    )
    out.append(_tol("ge_ac: condición (%)", r["b"], 100, 0.01, "no suma 100"))
    # Las uniones geométricas pueden traslaparse: no se exige igualdad con la suma de
    # ámbitos, sino las relaciones que siempre deben cumplirse. La tolerancia (1 m²)
    # solo absorbe la precisión numérica.
    tol = 1e-4
    relaciones = [
        ("ADVC <= federal", r["advc"], r["fed"]),
        ("ANP <= federal+estatal+municipal", r["p"], r["s"]),
        ("ANP <= figuras de conservación", r["p"], r["fig"]),
        ("Ramsar <= figuras de conservación", r["ram"], r["fig"]),
        ("figuras <= ANP + Ramsar", r["fig"], _suma(r["p"], r["ram"])),
        ("ANP <= superficie regional", r["p"], r["sup_reg"]),
        ("Ramsar <= superficie regional", r["ram"], r["sup_reg"]),
        ("figuras <= superficie regional", r["fig"], r["sup_reg"]),
    ]
    out += [_menor(f"ge_anp: {n} (ha)", v, lim, tol) for n, v, lim in relaciones]
    out.append(
        _tol(
            "ge_anp: sup_humedales - superficie_humedales_ha",
            r["h"],
            0,
            1e-6,
            "duplicados distintos",
        )
    )
    return out


def _servicios(ctx, c) -> list[Check]:
    """Educación, salud, espacios públicos y energía: totales y principales."""
    out = []
    r = _uno(
        f"SELECT SUM(publico) AS pu, SUM(particular) AS pa, SUM(total) AS t, "
        f"SUM(total - publico - particular) AS d FROM {T}.ge_edu_centros "
        "WHERE clave_region = :c",
        c=c,
    )
    for var, v in (
        ("ge_edu_total_publicos", r["pu"]),
        ("ge_edu_total_particulares", r["pa"]),
        ("ge_edu_total_centros", r["t"]),
    ):
        out.append(_celda(var, ctx.get(var), v, "≠ Σ de ge_edu_centros"))
    out.append(
        _tol(
            "ge_edu_centros: Σ(total - público - particular)",
            r["d"],
            0,
            0,
            "total ≠ público + particular",
        )
    )
    pct = {
        "ge_edu_pct_publicos": 100 * r["pu"] / r["t"],
        "ge_edu_pct_particulares": 100 * r["pa"] / r["t"],
    }
    out += [_celda(k, ctx.get(k), v, "≠ total / total_centros") for k, v in pct.items()]
    top = filas(
        DB,
        f"SELECT nivel_educativo AS n, total AS t FROM {T}.ge_edu_centros "
        "WHERE clave_region = :c ORDER BY total DESC, orden LIMIT 2",
        c=c,
    )
    for fila, suf in zip(top, ("mayor", "segundo"), strict=False):
        out.append(
            _celda(f"ge_edu_nivel_{suf}", ctx.get(f"ge_edu_nivel_{suf}"), fila["n"])
        )
        out.append(
            _celda(
                f"ge_edu_centros_nivel_{suf}",
                ctx.get(f"ge_edu_centros_nivel_{suf}"),
                fila["t"],
            )
        )

    # espacios públicos e infraestructura energética: (tabla, columna, prefijo)
    for tabla, cat, pref in (
        ("ge_ep_espacios", "tipo", "ge_ep"),
        ("ge_ie_infraestructura", "tipo_infraestructura", "ge_ene"),
    ):
        tot = _uno(
            f"SELECT SUM(cantidad) AS t, SUM(porcentaje) AS p, "
            f"MAX(ABS(porcentaje - 100.0 * cantidad / "
            f"(SELECT SUM(cantidad) FROM {T}.{tabla} WHERE clave_region = :c))) AS d "
            f"FROM {T}.{tabla} WHERE clave_region = :c",
            c=c,
        )
        out.append(
            _tol(
                f"{tabla}: máx |pct - cantidad/Σ·100|",
                tot["d"],
                0,
                0.01,
                "pct no corresponde a cantidad",
            )
        )
        if pref == "ge_ep":
            out.append(
                _celda(
                    "ge_ep_total_espacios",
                    ctx.get("ge_ep_total_espacios"),
                    tot["t"],
                    "≠ Σ cantidad",
                )
            )
        else:
            out.append(_tol(f"{tabla}: suma (%)", tot["p"], 100, 0.01, "no suma 100"))
        top = filas(
            DB,
            f"SELECT {cat} AS n, cantidad AS q, porcentaje AS p FROM {T}.{tabla} "
            "WHERE clave_region = :c ORDER BY cantidad DESC, orden LIMIT 2",
            c=c,
        )
        nombres = (
            ("tipo_predominante", "tipo_segundo")
            if pref == "ge_ene"
            else ("tipo_predominante", "tipo_segundo")
        )
        for fila, nom, suf in zip(
            top, nombres, ("predominante", "segundo"), strict=False
        ):
            for var, v in (
                (f"{pref}_{nom}", fila["n"]),
                (f"{pref}_cantidad_{suf}", fila["q"]),
                (f"{pref}_porcentaje_{suf}", fila["p"]),
            ):
                out.append(_celda(var, ctx.get(var), v, f"≠ top de {tabla}"))

    r = _uno(
        f"""SELECT ge_salud_total_primer_nivel + ge_salud_total_segundo_nivel
        + ge_salud_total_tercer_nivel + ge_salud_total_otros AS t,
        ge_salud_total_unidades AS u,
        ge_salud_pct_primer_nivel + ge_salud_pct_segundo_nivel
        + ge_salud_pct_tercer_nivel + ge_salud_pct_otros AS p,
        100.0 * ge_salud_total_primer_nivel / ge_salud_total_unidades AS p1,
        100.0 * ge_salud_total_segundo_nivel / ge_salud_total_unidades AS p2,
        100.0 * ge_salud_total_tercer_nivel / ge_salud_total_unidades AS p3,
        100.0 * ge_salud_total_otros / ge_salud_total_unidades AS p4
        FROM {T}.ge_regiones WHERE clave_region = :c""",
        c=c,
    )
    out.append(
        _celda(
            "ge_salud_total_unidades",
            ctx.get("ge_salud_total_unidades"),
            r["t"],
            "≠ Σ niveles",
        )
    )
    out.append(_tol("ge_salud: Σ pct de niveles", r["p"], 100, 0.01, "no suma 100"))
    for var, k in (
        ("primer", "p1"),
        ("segundo", "p2"),
        ("tercer", "p3"),
        ("otros", "p4"),
    ):
        v = f"ge_salud_pct_{var}" + ("_nivel" if var != "otros" else "")
        out.append(_celda(v, ctx.get(v), r[k], "≠ total nivel / total unidades"))
    return out


def _clima(ctx, c) -> list[Check]:
    """Temperatura y precipitación: anuales y extremos contra los 12 meses."""

    def meses(pref):
        vals = ", ".join(f"('{n}', r.{pref}_{a})" for a, n in MESES.items())
        return f"FROM {T}.ge_regiones r, LATERAL (VALUES {vals}) AS x(m, v) WHERE r.clave_region = :c"

    out = []
    for var, sql in (
        ("ge_p_acumulada_anual", f"SELECT SUM(v) AS v {meses('ge_pp_med')}"),
        ("ge_tm_maxima_mes", f"SELECT MAX(v) AS v {meses('ge_tm_max')}"),
        ("ge_tm_minima_mes", f"SELECT MIN(v) AS v {meses('ge_tm_min')}"),
        ("ge_p_media_mas_lluvia", f"SELECT MAX(v) AS v {meses('ge_pp_med')}"),
        ("ge_p_media_menos_lluvia", f"SELECT MIN(v) AS v {meses('ge_pp_med')}"),
    ):
        out.append(
            _celda(var, ctx.get(var), _uno(sql, c=c)["v"], "≠ agregado de los 12 meses")
        )
    r = _uno(f"SELECT AVG(v) AS v {meses('ge_tm_med')}", c=c)
    anual = _uno(
        f"SELECT ge_tm_media_anual AS v FROM {T}.ge_regiones WHERE clave_region = :c",
        c=c,
    )
    out.append(
        _tol(
            "ge_tm_media_anual vs promedio de 12 meses (±0.1 °C)",
            anual["v"],
            r["v"],
            0.1,
            "media anual no coincide con la de los meses",
        )
    )
    for var, pref, orden in (
        ("ge_p_mes_mas_lluvia", "ge_pp_med", "DESC"),
        ("ge_p_mes_menos_lluvia", "ge_pp_med", "ASC"),
        ("ge_t_meses_mayor_temp", "ge_tm_max", "DESC"),
        ("ge_t_meses_menor_temp", "ge_tm_min", "ASC"),
    ):
        sql = f"SELECT m {meses(pref)} ORDER BY v {orden} LIMIT 1"
        out.append(
            _celda(
                var,
                ctx.get(var),
                _uno(sql, c=c)["m"],
                "mes distinto del extremo mensual",
            )
        )
    return out
