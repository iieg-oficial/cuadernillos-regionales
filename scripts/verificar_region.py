"""Verifica con SQL independiente los valores de demografía, economía, gobierno y geografía de una región.

Uso: uv run python -m scripts.verificar_region --region 01 [--seccion economia]
"""

import argparse
import sys
from collections import Counter

from rich.console import Console
from rich.table import Table

from core.utils.regions import get_region_by_clave
from pipelines.demografia.pipeline import Demografia
from pipelines.economia.pipeline import Economia
from pipelines.geografia.pipeline import Geografia
from pipelines.gobierno_y_seguridad.pipeline import GobiernoYSeguridad
from scripts.verificacion import demografia, economia, geografia, gobierno_y_seguridad
from scripts.verificacion.comparar import DIFF, ND_CONSISTENTE, OK

SECCIONES = {
    "demografia": (Demografia, demografia),
    "economia": (Economia, economia),
    "gobierno_y_seguridad": (GobiernoYSeguridad, gobierno_y_seguridad),
    "geografia": (Geografia, geografia),
}
COLORES = {OK: "green", DIFF: "red", ND_CONSISTENTE: "yellow"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--region", required=True, help="clave de región, ej. 01")
    parser.add_argument("--seccion", choices=list(SECCIONES), help="solo una sección")
    args = parser.parse_args()

    region = get_region_by_clave(args.region)
    resultados = []
    for nombre, (pipeline, modulo) in SECCIONES.items():
        if args.seccion in (None, nombre):
            resultados += modulo.checks(region, pipeline().run(region))

    tabla = Table(title=f"Verificación región {region.clave} {region.nombre}")
    for col in ("Sección", "Variable", "Cuadernillo", "BD", "Estado", "Nota"):
        tabla.add_column(col, overflow="fold")
    for c in resultados:
        color = COLORES[c.estado]
        tabla.add_row(
            c.seccion,
            c.variable,
            c.cuadernillo,
            c.bd,
            f"[{color}]{c.estado}[/{color}]",
            c.nota if c.estado == DIFF else "",
        )
    console = Console(width=200)
    console.print(tabla)
    conteo = Counter(c.estado for c in resultados)
    console.print(
        f"Total {len(resultados)}: {conteo[OK]} OK, {conteo[DIFF]} DIFF, "
        f"{conteo[ND_CONSISTENTE]} N/D-consistente"
    )
    return 1 if conteo[DIFF] else 0


if __name__ == "__main__":
    sys.exit(main())
