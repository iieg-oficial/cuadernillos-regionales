"""Agregaciones puras (sin BD) para calcular los indicadores de una región."""

ORDINALES = [
    "primer",
    "segundo",
    "tercer",
    "cuarto",
    "quinto",
    "sexto",
    "séptimo",
    "octavo",
    "noveno",
    "décimo",
    "undécimo",
    "duodécimo",
]


def suma(valores) -> float | None:
    """Suma ignorando None; None si no hay ningún valor."""
    validos = [v for v in valores if v is not None]
    return sum(validos) if validos else None


def porcentaje(parte, total) -> float | None:
    if parte is None or not total:
        return None
    return parte / total * 100


def variacion(actual, anterior) -> float | None:
    if actual is None or anterior is None:
        return None
    return actual - anterior


def variacion_porcentual(actual, anterior) -> float | None:
    return porcentaje(variacion(actual, anterior), anterior)


def ranking(valores: dict, descendente: bool = True) -> dict:
    """Lugar de cada clave (1 = el mayor); empates comparten lugar, None se omite."""
    validos = {k: v for k, v in valores.items() if v is not None}
    return {
        k: 1 + sum(1 for o in validos.values() if (o > v if descendente else o < v))
        for k, v in validos.items()
    }


def ordinal(n: int | None) -> str | None:
    return ORDINALES[n - 1] if n and 1 <= n <= len(ORDINALES) else None


def lista_y(items: list[str]) -> str:
    """['A', 'B', 'C'] -> 'A, B y C'."""
    if len(items) < 2:
        return "".join(items)
    return f"{', '.join(items[:-1])} y {items[-1]}"


def frase_mayor_intensidad(municipios: list[str]) -> str:
    """Sujeto de la oración '… mayor intensidad migratoria' en singular o plural."""
    if not municipios:
        return "no hay datos para identificar al municipio que presenta"
    if len(municipios) == 1:
        return f"el municipio de {municipios[0]} es el que presenta"
    return f"los municipios de {lista_y(municipios)} son los que presentan"


def maximo(filas: list[dict], campo: str) -> dict | None:
    """Fila con el mayor valor no nulo de `campo`."""
    con_valor = [f for f in filas if f.get(campo) is not None]
    return max(con_valor, key=lambda f: f[campo]) if con_valor else None
