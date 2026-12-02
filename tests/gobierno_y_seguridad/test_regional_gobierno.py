from core.utils.regions import get_region_by_clave
from pipelines.gobierno_y_seguridad.analizer import Analizer
from pipelines.gobierno_y_seguridad.helpers.regional import (
    acumular_columnas,
    columna_delito,
    minimo,
    tasa,
    total_columnas,
)


def test_columna_delito_agrupa_subtipos_segun_notas_del_template():
    assert columna_delito("Robo a transeúnte en vía pública", "Robo") == "transeunte"
    assert (
        columna_delito("Robo en transporte público colectivo", "Robo") == "transporte"
    )
    assert columna_delito("Violación equiparada", "Violación equiparada") == "violacion"
    assert columna_delito("Acoso sexual", "Acoso sexual") == "abuso"


def test_columna_delito_robos_restantes_son_otros_y_el_resto_se_ignora():
    assert columna_delito("Robo de maquinaria", "Robo") == "otros"
    assert columna_delito("Otros robos", "Robo") == "otros"
    assert columna_delito("Fraude", "Fraude") is None


def test_acumular_y_total_columnas_suman_solo_la_region():
    filas = [
        {"cve_mun": 1, "tipo": "Robo", "subtipo": "Robo de maquinaria", "total": 2},
        {"cve_mun": 1, "tipo": "Robo", "subtipo": "Otros robos", "total": 3},
        {"cve_mun": 2, "tipo": "Robo", "subtipo": "Otros robos", "total": 10},
        {"cve_mun": 1, "tipo": "Fraude", "subtipo": "Fraude", "total": 99},
    ]
    por_mun = acumular_columnas(filas)
    assert por_mun == {1: {"otros": 5}, 2: {"otros": 10}}
    assert total_columnas(por_mun, [1, 3], ["otros", "casa"]) == {"otros": 5, "casa": 0}


def test_tasa_es_suma_sobre_poblacion_sin_datos_none():
    assert tasa(50, 10_000) == 500
    assert tasa(None, 10_000) is None
    assert tasa(5, 0) is None


def test_minimo_ignora_none():
    filas = [{"v": None}, {"v": 3}, {"v": 1}]
    assert minimo(filas, "v") == {"v": 1}
    assert minimo([{"v": None}], "v") is None


def test_analizer_sin_datos_no_falla():
    region = get_region_by_clave("01")
    ctx = Analizer(region).execute({})
    assert ctx["gs_region_nombre"] == region.nombre
    for tabla in (
        "gs_tabla_participacion",
        "gs_tabla_ingresos",
        "gs_tabla_delitos",
        "gs_tabla_robos_p1",
        "gs_tabla_robos_p2",
        "gs_tabla_delitos_seleccionados",
    ):
        assert len(ctx[tabla]) == len(region.municipios)
    assert ctx["gs_tasa_delitos_regional"] == r"\ND"
    assert ctx["gs_robos_total_region"] == r"\ND"
    assert ctx["gs_municipio_mayor_tasa_delitos"] == r"\ND"
