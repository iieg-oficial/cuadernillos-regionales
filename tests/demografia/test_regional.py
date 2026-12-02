from core.utils.regions import get_region_by_clave
from pipelines.demografia.analizer import Analizer
from pipelines.demografia.helpers.regional import (
    frase_mayor_intensidad,
    lista_y,
    maximo,
    ordinal,
    porcentaje,
    ranking,
    suma,
    variacion_porcentual,
)


def test_suma_ignora_none():
    assert suma([1, None, 2]) == 3
    assert suma([None, None]) is None


def test_porcentaje_con_sumas_no_promedio():
    # 10 de 100 y 1 de 1: la región es 11/101, no el promedio (10 % y 100 %)
    assert round(porcentaje(suma([10, 1]), suma([100, 1])), 2) == 10.89


def test_porcentaje_y_variacion_sin_datos():
    assert porcentaje(None, 10) is None
    assert porcentaje(5, 0) is None
    assert variacion_porcentual(110, 100) == 10
    assert variacion_porcentual(110, None) is None


def test_ordinal_de_rank():
    assert [ordinal(n) for n in (1, 3, 7, 12)] == [
        "primer",
        "tercer",
        "séptimo",
        "duodécimo",
    ]
    assert ordinal(0) is None
    assert ordinal(13) is None


def test_lista_y():
    assert lista_y([]) == ""
    assert lista_y(["A"]) == "A"
    assert lista_y(["A", "B"]) == "A y B"
    assert lista_y(["A", "B", "C"]) == "A, B y C"


def test_ranking_descendente_empates_y_none():
    valores = {"a": 5, "b": 9, "c": 5, "d": None}
    assert ranking(valores) == {"b": 1, "a": 2, "c": 2}
    assert ranking(valores, descendente=False) == {"a": 1, "c": 1, "b": 3}


def test_maximo():
    filas = [{"m": "A", "v": 1}, {"m": "B", "v": 3}, {"m": "C", "v": None}]
    assert maximo(filas, "v")["m"] == "B"
    assert maximo([{"v": None}], "v") is None


def test_analizer_sin_datos_no_falla():
    region = get_region_by_clave("01")
    vacio = {
        "totales_poblacion": {},
        "total_estatal_2020": None,
        "iim_municipios_2020": [],
        "iim_municipios_2010": [],
        "marginacion_jalisco_2020": [],
        "pobreza_jalisco_2020": [],
        "pobreza_jalisco_2015": [],
    }
    ctx = Analizer(region).execute(vacio)
    assert ctx["de_region_nombre"] == region.nombre
    assert len(ctx["de_tabla_municipios_poblacion"]) == len(region.municipios)
    assert len(ctx["de_tabla_indicadores_pobreza"]) == 4


def test_frase_mayor_intensidad_singular_y_plural():
    assert (
        frase_mayor_intensidad(["Huejuquilla el Alto"])
        == "el municipio de Huejuquilla el Alto es el que presenta"
    )
    assert (
        frase_mayor_intensidad(["A", "B", "C"])
        == "los municipios de A, B y C son los que presentan"
    )
    assert frase_mayor_intensidad([]).startswith("no hay datos")
