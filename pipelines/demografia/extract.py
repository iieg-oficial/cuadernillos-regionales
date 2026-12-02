from core.db import get_session
from core.pipelines.stage import Stage
from core.settings import DatabaseSettings
from core.utils.logger import Logger
from core.utils.regions import Region
from pipelines.demografia.queries.marginacion import (
    get_marginacion_estatal,
    get_marginacion_jalisco,
)
from pipelines.demografia.queries.migracion import get_iim_estados, get_iim_jalisco
from pipelines.demografia.queries.poblacion import (
    get_total_estatal,
    get_totales_municipios,
)
from pipelines.demografia.queries.pobreza import get_pobreza_jalisco


class Extract(Stage):
    # Se traen los 125 municipios: el Analizer filtra la región y calcula lugares
    # entre regiones y entre municipios del estado.
    def execute(self, input_data: Region = None) -> dict:
        Logger.info("Demografía: conectando a bases de datos")
        pob = DatabaseSettings.from_env("censo_poblacion")
        iim = DatabaseSettings.from_env("intensidad_migratoria")
        marg = DatabaseSettings.from_env("marginacion")
        pob_multi = DatabaseSettings.from_env("pobreza_multidimensional")

        Logger.info("Demografía: extrayendo datos de población")
        with get_session(pob) as session:
            totales = get_totales_municipios(session)
            total_estatal_2020 = get_total_estatal(session, 2020)

        Logger.info("Demografía: extrayendo datos de migración")
        with get_session(iim) as session:
            iim_2020 = get_iim_jalisco(session, 2020)
            iim_2010 = get_iim_jalisco(session, 2010)
            iim_estados_2020 = get_iim_estados(session, 2020)

        Logger.info("Demografía: extrayendo datos de marginación")
        with get_session(marg) as session:
            marginacion_2020 = get_marginacion_jalisco(session, 2020)
            marginacion_estatal_2020 = get_marginacion_estatal(session, 14, 2020)

        Logger.info("Demografía: extrayendo datos de pobreza")
        with get_session(pob_multi) as session:
            pobreza_2020 = get_pobreza_jalisco(session, 2020)
            pobreza_2015 = get_pobreza_jalisco(session, 2015)

        return {
            "totales_poblacion": totales,
            "total_estatal_2020": total_estatal_2020,
            "iim_municipios_2020": iim_2020,
            "iim_municipios_2010": iim_2010,
            "iim_estados_2020": iim_estados_2020,
            "marginacion_jalisco_2020": marginacion_2020,
            "marginacion_estatal_2020": marginacion_estatal_2020,
            "pobreza_jalisco_2020": pobreza_2020,
            "pobreza_jalisco_2015": pobreza_2015,
        }
