"""Agregaciones puras (sin BD) propias de gobierno y seguridad."""

from pipelines.demografia.helpers.regional import suma
from pipelines.gobierno_y_seguridad.helpers.aggregate import POR_CADA

# subtipo_delito (SESNSP) -> columna de las tablas de robos y delitos seleccionados
COLUMNA_POR_SUBTIPO = {
    "Robo a casa habitación": "casa",
    "Robo de vehículo automotor": "vehiculo",
    "Robo a transeúnte en vía pública": "transeunte",
    "Robo a transeúnte en espacio abierto al público": "transeunte",
    "Robo en transporte individual": "transporte",
    "Robo en transporte público colectivo": "transporte",
    "Robo en transporte público individual": "transporte",
    "Robo a negocio": "negocio",
    "Robo de autopartes": "autopartes",
    "Robo a transportista": "transportista",
    "Robo a institución bancaria": "bancaria",
    "Robo de ganado": "ganado",
    "Homicidio doloso": "homicidio",
    "Feminicidio": "feminicidio",
    "Lesiones dolosas": "lesiones",
    "Lesiones culposas": "lesiones",
    "Violencia familiar": "violencia",
    "Violación simple": "violacion",
    "Violación equiparada": "violacion",
    "Abuso sexual": "abuso",
    "Acoso sexual": "abuso",
}

# Orden de las columnas de robo; "otros" es todo robo que no está en el mapa
COLUMNAS_ROBO = [
    "casa",
    "vehiculo",
    "transeunte",
    "transporte",
    "negocio",
    "autopartes",
    "transportista",
    "bancaria",
    "ganado",
    "otros",
]

COLUMNAS_SELECCIONADAS = [
    "homicidio",
    "feminicidio",
    "lesiones",
    "violencia",
    "violacion",
    "abuso",
]


def columna_delito(subtipo: str, tipo: str) -> str | None:
    """Columna de la tabla a la que pertenece el subtipo; None si ninguna."""
    return COLUMNA_POR_SUBTIPO.get(subtipo) or ("otros" if tipo == "Robo" else None)


def acumular_columnas(filas: list[dict]) -> dict:
    """{cve_mun: {columna: total}} a partir de filas {cve_mun, tipo, subtipo, total}."""
    acc: dict = {}
    for f in filas:
        if (col := columna_delito(f["subtipo"], f["tipo"])) is not None:
            d = acc.setdefault(f["cve_mun"], {})
            d[col] = d.get(col, 0) + f["total"]
    return acc


def total_columnas(por_mun: dict, cve_muns, columnas: list[str]) -> dict:
    """{columna: suma de los municipios `cve_muns`} (0 si no hay carpetas)."""
    return {
        c: suma(por_mun.get(m, {}).get(c, 0) for m in cve_muns) or 0 for c in columnas
    }


def tasa(carpetas, poblacion) -> float | None:
    """Carpetas por cada 100 000 habitantes; None sin población o sin carpetas."""
    if carpetas is None or not poblacion:
        return None
    return carpetas / poblacion * POR_CADA


def minimo(filas: list[dict], campo: str) -> dict | None:
    """Fila con el menor valor no nulo de `campo`."""
    con_valor = [f for f in filas if f.get(campo) is not None]
    return min(con_valor, key=lambda f: f[campo]) if con_valor else None
