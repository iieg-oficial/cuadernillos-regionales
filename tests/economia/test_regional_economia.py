from core.utils.regions import get_region_by_clave
from pipelines.economia.analizer import Analizer
from pipelines.economia.helpers.regional import (
    serie_anual,
    suma_por,
    valores_en_anio,
)


def test_suma_por_ignora_none_y_marca_faltantes():
    filas = [
        {"k": "a", "v": 1},
        {"k": "a", "v": None},
        {"k": "a", "v": 2},
        {"k": "b", "v": None},
    ]
    assert suma_por(filas, "k", "v") == {"a": 3, "b": None}


def test_valores_en_anio_excluye_municipios():
    filas = [
        {"cve_mun": 1, "anio": 2024, "valor_mdp": 5},
        {"cve_mun": 39, "anio": 2024, "valor_mdp": 9},
        {"cve_mun": 1, "anio": 2023, "valor_mdp": 4},
    ]
    assert valores_en_anio(filas, 2024, excluidos=[39]) == {1: 5}


def test_serie_anual_suma_la_region_por_anio():
    filas = [
        {"cve_mun": 1, "anio": 2023, "valor_mdp": 1},
        {"cve_mun": 2, "anio": 2023, "valor_mdp": 2},
        {"cve_mun": 1, "anio": 2022, "valor_mdp": 4},
        {"cve_mun": 3, "anio": 2022, "valor_mdp": 100},
    ]
    assert serie_anual(filas, {1, 2}) == [
        {"anio": 2022, "valor_millones": 4},
        {"anio": 2023, "valor_millones": 3},
    ]


def test_analizer_sin_datos_no_falla():
    region = get_region_by_clave("01")
    ctx = Analizer(region).execute({})
    assert ctx["ec_region_nombre"] == region.nombre
    assert len(ctx["ec_tabla_denue_municipios"]) == len(region.municipios)
    assert len(ctx["ec_tabla_agricola_municipios"]) == len(region.municipios)
    assert ctx["ec_numero_ue_region"] == r"\ND"
    assert ctx["ec_tabla_vacb"][-1]["es_total"]
