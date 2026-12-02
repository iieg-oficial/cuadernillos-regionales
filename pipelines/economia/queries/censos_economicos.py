from sqlalchemy import text
from sqlalchemy.orm import Session

ANIOS_VALIDOS = {2019, 2024}


def _vista_municipal(anio: int) -> str:
    return f"vw_economico_municipal_{anio - 1}"


def get_vacb_por_subsector(session: Session, cve_muns: list[int], anio: int):
    if anio not in ANIOS_VALIDOS:
        return []

    stmt = text(f"""
        SELECT
            cve_mun,
            actividad_codigo AS codigo,
            actividad AS subsector,
            valor_agregado_censal_bruto_mdp AS vacb
        FROM {_vista_municipal(anio)}
        WHERE cve_ent = 14
          AND cve_mun = ANY(:cve_muns)
          AND estrato_id = 1
          AND LENGTH(actividad_codigo) = 3
          AND valor_agregado_censal_bruto_mdp IS NOT NULL
    """)

    rows = session.execute(stmt, {"cve_muns": cve_muns}).fetchall()
    return [
        {
            "cve_mun": r.cve_mun,
            "codigo": r.codigo,
            "subsector": r.subsector,
            "vacb": float(r.vacb),
        }
        for r in rows
    ]


def get_vacb_total(session: Session, cve_muns: list[int], anio: int):
    """VACB total por municipio ({cve_mun: vacb}); los confidenciales no aparecen."""
    if anio not in ANIOS_VALIDOS:
        return {}

    stmt = text(f"""
        SELECT cve_mun, valor_agregado_censal_bruto_mdp AS vacb_total
        FROM {_vista_municipal(anio)}
        WHERE cve_ent = 14
          AND cve_mun = ANY(:cve_muns)
          AND estrato_id = 1
          AND actividad_codigo IS NULL
          AND valor_agregado_censal_bruto_mdp IS NOT NULL
    """)

    rows = session.execute(stmt, {"cve_muns": cve_muns}).fetchall()
    return {r.cve_mun: float(r.vacb_total) for r in rows}
