from sqlalchemy import text
from sqlalchemy.orm import Session


def get_totales_municipios(
    session: Session, anios: tuple[int, ...] = (2010, 2015, 2020)
) -> dict[int, dict[int, dict]]:
    """{municipio_id: {anio: {total, hombres, mujeres}}} de Jalisco."""
    stmt = text("""
        SELECT
            p.municipio_id,
            f.fecha,
            p.total,
            p.total_hombres,
            p.total_mujeres
        FROM poblacion p
        JOIN fuentes f ON f.id = p.fuente_id
        WHERE p.entidad_id = 14
          AND p.localidad_id IS NULL
          AND p.municipio_id <> 0
          AND f.fecha = ANY(:anios)
    """)
    rows = session.execute(stmt, {"anios": list(anios)}).fetchall()
    totales: dict[int, dict[int, dict]] = {}
    for r in rows:
        totales.setdefault(r.municipio_id, {})[r.fecha] = {
            "total": r.total,
            "hombres": r.total_hombres,
            "mujeres": r.total_mujeres,
        }
    return totales


def get_total_estatal(session: Session, anio: int) -> int | None:
    stmt = text("""
        SELECT p.total
        FROM poblacion p
        JOIN fuentes f ON f.id = p.fuente_id
        WHERE p.entidad_id = 14
          AND p.localidad_id IS NULL
          AND p.municipio_id = 0
          AND f.fecha = :anio
    """)
    row = session.execute(stmt, {"anio": anio}).fetchone()
    return row[0] if row else None
