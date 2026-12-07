"""Piezas comunes de la verificación: Check, comparación de cifras y consultas."""

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal
from functools import cache

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from core.settings import DatabaseSettings
from core.utils.regions import get_all_regions

OK, DIFF, ND_CONSISTENTE = "OK", "DIFF", "N/D-consistente"


@dataclass
class Check:
    seccion: str
    variable: str
    cuadernillo: str
    bd: str
    estado: str
    nota: str = ""


def parse_cifra(mostrado) -> float | None:
    """'12\\,345.67' o '12,345.67' -> 12345.67; None para N/D o vacío."""
    s = str(mostrado).replace("\\,", "").replace(",", "").strip()
    if s.upper().lstrip("\\") in ("", "ND", "N/D", "NONE"):
        return None
    return float(s)


def _decimales(mostrado) -> int:
    s = str(mostrado).replace("\\,", "").replace(",", "")
    return len(s.split(".")[1]) if "." in s else 0


def coincide(mostrado, esperado) -> bool:
    """Compara contra `esperado` redondeado a los decimales que trae `mostrado`."""
    valor = parse_cifra(mostrado)
    if valor is None or esperado is None:
        return valor is None and esperado is None
    d = _decimales(mostrado)
    return abs(round(float(esperado), d) - valor) < 0.5 * 10**-d


def _normaliza(texto) -> str:
    s = unicodedata.normalize("NFKD", str(texto))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower().replace(".", "")).strip()


def coincide_texto(a, b) -> bool:
    """Compara nombres sin acentos, mayúsculas ni puntos."""
    return _normaliza(a) == _normaliza(b)


def _fmt_bd(esperado, decimales: int) -> str:
    return "N/D" if esperado is None else f"{float(esperado):,.{decimales}f}"


def check(seccion, variable, mostrado, esperado, nota="") -> Check:
    """Check numérico: `mostrado` es el texto del cuadernillo, `esperado` sale de SQL."""
    bd = _fmt_bd(esperado, _decimales(mostrado))
    if coincide(mostrado, esperado):
        nd = parse_cifra(mostrado) is None
        return Check(seccion, variable, str(mostrado), bd, ND_CONSISTENTE if nd else OK)
    return Check(seccion, variable, str(mostrado), bd, DIFF, nota)


def check_texto(seccion, variable, mostrado, esperado, nota="") -> Check:
    if esperado is None:
        nd = parse_cifra(mostrado) is None
        estado = ND_CONSISTENTE if nd else DIFF
        return Check(
            seccion, variable, str(mostrado), "N/D", estado, "" if nd else nota
        )
    estado = OK if coincide_texto(mostrado, esperado) else DIFF
    return Check(
        seccion,
        variable,
        str(mostrado),
        str(esperado),
        estado,
        nota if estado == DIFF else "",
    )


def check_fila(seccion, tabla, clave, campo, mostrado, esperado, nota="") -> Check:
    """Check de una fila de tabla; la variable se llama `tabla[clave].campo`."""
    return check(seccion, f"{tabla}[{clave}].{campo}", mostrado, esperado, nota)


def check_tabla(
    seccion, tabla, filas_ctx, esperado, clave="municipio", textos=(), nota=""
) -> list[Check]:
    """Compara cada fila de `filas_ctx` con `esperado` {fila: {campo: valor}}.

    Las filas se casan por `clave` sin acentos ni mayúsculas; las que falten de un
    lado se reportan como DIFF. Los campos en `textos` se comparan como texto.
    """
    esperado = {_normaliza(k): (k, v) for k, v in esperado.items()}
    out, vistas = [], set()
    for fila in filas_ctx:
        nombre = fila[clave]
        k = _normaliza(nombre)
        vistas.add(k)
        if k not in esperado:
            out.append(
                Check(seccion, f"{tabla}[{nombre}]", "fila", "ausente", DIFF, nota)
            )
            continue
        for campo, valor in esperado[k][1].items():
            f = check_texto if campo in textos else check
            var = f"{tabla}[{nombre}].{campo}"
            out.append(f(seccion, var, fila[campo], valor, nota))
    for k, (nombre, _) in esperado.items():
        if k not in vistas:
            out.append(
                Check(seccion, f"{tabla}[{nombre}]", "ausente", "fila", DIFF, nota)
            )
    return out


def check_suma(seccion, variable, mostrados, esperado, tolerancia, nota="") -> Check:
    """La suma de las cifras mostradas debe quedar a `tolerancia` de `esperado`."""
    suma = sum(parse_cifra(m) or 0 for m in mostrados)
    estado = OK if abs(suma - esperado) <= tolerancia else DIFF
    return Check(
        seccion,
        variable,
        f"{suma:,.2f}",
        f"{esperado:,.2f}",
        estado,
        nota if estado == DIFF else "",
    )


def regiones_sql() -> tuple[str, dict]:
    """CTE `reg(clave, mid)` con el mapeo municipio -> región, y sus parámetros."""
    pares = [(r.clave, int(m["id"])) for r in get_all_regions() for m in r.municipios]
    cte = (
        "reg AS (SELECT * FROM unnest(CAST(:claves AS text[]), "
        "CAST(:mids AS int[])) AS r(clave, mid))"
    )
    return cte, {"claves": [c for c, _ in pares], "mids": [m for _, m in pares]}


@cache
def _engine(base: str):
    return create_engine(DatabaseSettings.from_env(base).url)


def filas(base: str, sql: str, **params) -> list[dict]:
    """SELECT de solo lectura contra la base `base` (nombre del .env)."""
    with Session(_engine(base)) as session:
        return [
            {
                k: float(v) if isinstance(v, Decimal) else v
                for k, v in r._mapping.items()
            }
            for r in session.execute(text(sql), params)
        ]
