from sqlalchemy import text
from sqlalchemy.orm import Session


def get_valor_produccion_ganadera_municipios(session: Session):
    """Valor pecuario (millones de pesos) por municipio y año, todo Jalisco."""
    stmt = text("""
        SELECT
            g.municipio_id AS cve_mun,
            g.anio,
            SUM(g.valor_produccion)::numeric / 1000 AS valor_mdp
        FROM public.stg_ganadera g
        JOIN public.cat_productos p ON p.id = g.producto_id
        WHERE g.entidad_id = 14
          AND g.valor_produccion IS NOT NULL
          AND p.producto <> 'Ganado En Pie'
        GROUP BY g.municipio_id, g.anio
    """)
    rows = session.execute(stmt).fetchall()
    return [
        {"cve_mun": r.cve_mun, "anio": r.anio, "valor_mdp": float(r.valor_mdp)}
        for r in rows
    ]


def get_ultimo_anio_ganadero(session: Session):
    stmt = text("""
        SELECT MAX(anio) AS anio
        FROM public.stg_ganadera
        WHERE entidad_id = 14
    """)
    row = session.execute(stmt).fetchone()
    return row.anio if row else None
