from core.db import get_session
from core.pipelines.stage import Stage
from core.settings import DatabaseSettings
from core.utils.logger import Logger
from core.utils.regions import Region
from pipelines.economia.queries.agropecuario import (
    get_ultimo_anio_agricola,
    get_valor_produccion_agricola_municipios,
)
from pipelines.economia.queries.censos_economicos import (
    get_vacb_por_subsector,
    get_vacb_total,
)
from pipelines.economia.queries.denue import (
    get_ultima_actualizacion,
    get_unidades_por_municipio_sector_rango,
)
from pipelines.economia.queries.ganaderia import (
    get_ultimo_anio_ganadero,
    get_valor_produccion_ganadera_municipios,
)
from pipelines.economia.queries.imss import (
    get_asegurados_por_division,
    get_asegurados_todos_municipios,
    get_fechas_comparacion,
    get_ultimo_corte,
)
from pipelines.economia.queries.inpc import get_inpc_promedio_anual

ANIO_CE = 2024
ANIO_CE_ANTERIOR = 2019


class Extract(Stage):
    # DENUE, IMSS y SIAP traen los 125 municipios (el Analizer filtra la región y
    # calcula lugares y totales estatales); censos económicos solo la región.
    def execute(self, input_data: Region = None) -> dict:
        region = input_data
        cve_muns = [int(m["id"]) for m in region.municipios]

        Logger.info("Economía: conectando a bases de datos")

        ultima_act = None
        denue_filas = []

        try:
            Logger.info("Economía: extrayendo datos del DENUE")
            denue = DatabaseSettings.from_env("denue")
            with get_session(denue) as session:
                act_row = get_ultima_actualizacion(session)
                if act_row:
                    ultima_act = act_row.fecha_actualizacion
                    denue_filas = get_unidades_por_municipio_sector_rango(
                        session, act_row.id
                    )
        except Exception:
            Logger.warning("Economía: no se pudo conectar a DENUE")

        vacb_actual = []
        vacb_anterior = []
        vacb_total_actual = {}
        vacb_total_anterior = {}

        try:
            Logger.info("Economía: extrayendo censos económicos")
            ce = DatabaseSettings.from_env("censos_economicos")
            with get_session(ce) as session:
                vacb_actual = get_vacb_por_subsector(session, cve_muns, ANIO_CE)
                vacb_anterior = get_vacb_por_subsector(
                    session, cve_muns, ANIO_CE_ANTERIOR
                )
                vacb_total_actual = get_vacb_total(session, cve_muns, ANIO_CE)
                vacb_total_anterior = get_vacb_total(
                    session, cve_muns, ANIO_CE_ANTERIOR
                )
        except Exception:
            Logger.warning("Economía: no se pudo conectar a censos económicos")

        inpc_promedio_actual = None

        try:
            Logger.info("Economía: extrayendo INPC")
            inpc = DatabaseSettings.from_env("inpc")
            with get_session(inpc) as session:
                inpc_promedio_actual = get_inpc_promedio_anual(session, ANIO_CE - 1)
        except Exception:
            Logger.warning("Economía: no se pudo conectar a INPC")

        agricola = []
        anio_agricola = None

        try:
            Logger.info("Economía: extrayendo datos agropecuarios")
            siap = DatabaseSettings.from_env("agropecuario_siap")
            with get_session(siap) as session:
                anio_agricola = get_ultimo_anio_agricola(session)
                if anio_agricola:
                    agricola = get_valor_produccion_agricola_municipios(session)
        except Exception:
            Logger.warning("Economía: no se pudo conectar a agropecuario SIAP")

        ganadera = []
        anio_ganadero = None

        try:
            Logger.info("Economía: extrayendo datos ganaderos")
            gan = DatabaseSettings.from_env("produccion_ganadera")
            with get_session(gan) as session:
                anio_ganadero = get_ultimo_anio_ganadero(session)
                if anio_ganadero:
                    ganadera = get_valor_produccion_ganadera_municipios(session)
        except Exception:
            Logger.warning("Economía: no se pudo conectar a producción ganadera")

        imss_fecha_corte = None
        imss_municipios = []
        imss_divisiones = []

        try:
            Logger.info("Economía: extrayendo datos del IMSS")
            imss = DatabaseSettings.from_env("asg_imss")
            with get_session(imss) as session:
                imss_fecha_corte = get_ultimo_corte(session)
                if imss_fecha_corte:
                    t0, t1, t2 = get_fechas_comparacion(imss_fecha_corte)
                    imss_municipios = get_asegurados_todos_municipios(
                        session, t0, t1, t2
                    )
                    imss_divisiones = get_asegurados_por_division(
                        session, [14000 + c for c in cve_muns], t0, t1, t2
                    )
        except Exception:
            Logger.warning("Economía: no se pudo conectar a IMSS")

        return {
            "ultima_actualizacion_denue": ultima_act,
            "denue_filas": denue_filas,
            "anio_ce": ANIO_CE,
            "anio_ce_anterior": ANIO_CE_ANTERIOR,
            "vacb_actual": vacb_actual,
            "vacb_anterior": vacb_anterior,
            "vacb_total_actual": vacb_total_actual,
            "vacb_total_anterior": vacb_total_anterior,
            "inpc_promedio_actual": inpc_promedio_actual,
            "anio_agricola": anio_agricola,
            "agricola": agricola,
            "anio_ganadero": anio_ganadero,
            "ganadera": ganadera,
            "imss_fecha_corte": imss_fecha_corte,
            "imss_municipios": imss_municipios,
            "imss_divisiones": imss_divisiones,
        }
