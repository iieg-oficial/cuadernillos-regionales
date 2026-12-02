from sqlalchemy import text
from sqlalchemy.orm import Session


def get_pobreza_jalisco(session: Session, anio: int) -> list[dict]:
    stmt = text("""
        SELECT *
        FROM stg_pobreza_multidimensional_datos
        WHERE cve_mun LIKE '14%' AND anio = :anio
        ORDER BY pobreza_porcentaje DESC
    """)
    rows = session.execute(stmt, {"anio": anio}).fetchall()
    return [dict(r._mapping) for r in rows]
