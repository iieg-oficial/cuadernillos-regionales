"""Agregaciones puras (sin BD) propias de economía; el resto vive en demografía."""

from pipelines.demografia.helpers.regional import suma


def suma_por(filas: list[dict], clave: str, campo: str) -> dict:
    """{valor de `clave`: suma de `campo`} ignorando None (None si todo falta)."""
    grupos: dict = {}
    for f in filas:
        grupos.setdefault(f[clave], []).append(f[campo])
    return {k: suma(v) for k, v in grupos.items()}


def valores_en_anio(filas: list[dict], anio, excluidos=()) -> dict:
    """{cve_mun: valor_mdp} del año; los municipios `excluidos` quedan fuera."""
    return {
        f["cve_mun"]: f["valor_mdp"]
        for f in filas
        if f["anio"] == anio and f["cve_mun"] not in excluidos
    }


def serie_anual(filas: list[dict], cve_muns: set, excluidos=()) -> list[dict]:
    """Suma regional por año, ascendente, en el formato que espera la gráfica."""
    por_anio = suma_por(
        [f for f in filas if f["cve_mun"] in cve_muns - set(excluidos)],
        "anio",
        "valor_mdp",
    )
    return [{"anio": a, "valor_millones": v} for a, v in sorted(por_anio.items())]
