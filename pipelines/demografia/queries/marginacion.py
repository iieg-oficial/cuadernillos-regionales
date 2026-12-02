from sqlalchemy import text
from sqlalchemy.orm import Session


def get_marginacion_jalisco(session: Session, anio: int) -> list[dict]:
    stmt = text("""
        SELECT
            mm.municipio_id,
            gm.grado_marginacion,
            mm.pob_total,
            mm.porc_pob15_analfabeta,
            mm.pob15_sin_educ_bas,
            mm.porc_viv_sin_drenaje_ni_excusado,
            mm.porc_viv_sin_energia,
            mm.porc_viv_sin_agua_entubada,
            mm.porc_viv_piso_tierra,
            mm.prom_ocup_por_cuarto,
            mm.porc_pob_loc_menos5000_hab,
            mm.pob_ocup_hasta_2_sal_min,
            mm.indice_marginacion,
            mm.lugar_contexto_nacional,
            mm.porc_viv_sin_refrigerador
        FROM marginaciones_municipales mm
        LEFT JOIN grados_marginacion gm ON gm.id = mm.grado_marginacion_id
        LEFT JOIN cvegeo_municipalities m ON m.cvegeo = mm.municipio_id
        WHERE m.cve_ent = 14
          AND EXTRACT(YEAR FROM mm.fecha_actualizacion) = :anio
        ORDER BY mm.indice_marginacion ASC
    """)
    rows = session.execute(stmt, {"anio": anio}).fetchall()
    return [dict(r._mapping) for r in rows]
