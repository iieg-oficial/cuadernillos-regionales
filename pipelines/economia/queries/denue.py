from sqlalchemy import text
from sqlalchemy.orm import Session


def get_ultima_actualizacion(session: Session):
    stmt = text("""
        SELECT id, fecha_actualizacion
        FROM cat_actualizaciones
        ORDER BY fecha_actualizacion DESC
        LIMIT 1
    """)
    row = session.execute(stmt).fetchone()
    return row if row else None


def get_unidades_por_municipio_sector_rango(session: Session, act_id: int):
    stmt = text("""
        SELECT l.municipio_id AS cve_mun, s.sector, rp.descripcion AS rango_personal,
               COUNT(*) AS total
        FROM stg_est_jal e
        JOIN cat_localidades l ON e.localidad_id = l.id
        JOIN cat_sectores s ON e.sector_id = s.id
        JOIN cat_rangos_personal rp ON e.rango_personal_id = rp.id
        WHERE e.actualizacion_id = :act_id
        GROUP BY l.municipio_id, s.sector, rp.descripcion, rp.id
        ORDER BY l.municipio_id, s.sector, rp.id
    """)
    rows = session.execute(stmt, {"act_id": act_id}).fetchall()
    return [
        {
            "cve_mun": r.cve_mun,
            "sector": r.sector,
            "rango_personal": r.rango_personal,
            "total": r.total,
        }
        for r in rows
    ]
