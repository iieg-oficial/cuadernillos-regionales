from sqlalchemy import text
from sqlalchemy.orm import Session


def get_valor_produccion_agricola_municipios(session: Session):
    """Valor agrícola (millones de pesos) por municipio y año, todo Jalisco."""
    stmt = text("""
        SELECT
            municipio_id AS cve_mun,
            anio,
            SUM(valor_produccion)::numeric / 1000000 AS valor_mdp
        FROM public.stg_agricola
        WHERE entidad_id = 14
          AND valor_produccion IS NOT NULL
        GROUP BY municipio_id, anio
    """)
    rows = session.execute(stmt).fetchall()
    return [
        {"cve_mun": r.cve_mun, "anio": r.anio, "valor_mdp": float(r.valor_mdp)}
        for r in rows
    ]


def get_ultimo_anio_agricola(session: Session):
    stmt = text("""
        SELECT MAX(anio) AS anio
        FROM public.stg_agricola
        WHERE entidad_id = 14
    """)
    row = session.execute(stmt).fetchone()
    return row.anio if row else None
