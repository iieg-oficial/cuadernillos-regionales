import pytest
from jinja2 import Environment

from pipelines.geografia.helpers.context import build_anp_flags

BASE = {
    "ge_anp_numero_anp": 2,
    "ge_anp_superficie_protegida_ha": 1697.94,
    "ge_anp_ambito_predominante": "federal",
    "ge_anp_pct_ambito_predominante": 0.45,
    "ge_anp_sup_advc": 565.66,
    "ge_anp_sup_ramsar": 13606.13,
    "ge_anp_sup_figuras_conservacion": 15304.07,
    "ge_anp_superficie_humedales_ha": 29520.12,
    "ge_anp_pct_humedales": 7.88,
    "ge_anp_municipio_mayor_proteccion": "San Martín Hidalgo",
    "ge_anp_pct_municipio_mayor_proteccion": 3.88,
    "ge_anp_municipio_menor_proteccion": "Acatlán de Juárez",
    "ge_anp_pct_municipio_menor_proteccion": 0.0,
    "ge_anp_municipio_mayor_humedales": "Atoyac",
    "ge_anp_pct_municipio_mayor_humedales": 29.53,
}


def test_valores_positivos_activan_las_condiciones():
    hay = build_anp_flags(BASE)

    assert hay["dato_anp"] and hay["anp"] and not hay["una"]
    assert hay["advc"] and hay["ramsar"] and hay["dato_conjunto"]
    assert hay["ambito"] and hay["humedales"]
    assert hay["extremos_anp"] and hay["extremo_humedales"]


def test_cero_no_es_ausencia_de_informacion():
    hay = build_anp_flags(
        {
            **BASE,
            "ge_anp_sup_ramsar": 0.0,
            "ge_anp_sup_advc": 0.0,
            "ge_anp_superficie_protegida_ha": 0.0,
        }
    )

    assert hay["dato_ramsar"] and not hay["ramsar"]
    assert hay["dato_advc"] and not hay["advc"]
    assert hay["dato_anp"] and not hay["anp"]


def test_none_indica_ausencia_de_informacion():
    hay = build_anp_flags(
        {
            **BASE,
            "ge_anp_sup_ramsar": None,
            "ge_anp_ambito_predominante": None,
            "ge_anp_superficie_protegida_ha": None,
            "ge_anp_municipio_mayor_humedales": None,
        }
    )

    assert not hay["dato_ramsar"] and not hay["ramsar"]
    assert not hay["ambito"]
    assert not hay["dato_anp"] and not hay["anp"]
    assert not hay["extremo_humedales"]


def test_una_sola_anp_usa_singular():
    assert build_anp_flags({**BASE, "ge_anp_numero_anp": 1})["una"]


def _texto(scalars):
    """Renderiza solo el párrafo regional de ANP con el entorno real de plantillas."""
    from pathlib import Path

    fuente = Path("templates/sections/geografia.tex.j2").read_text(encoding="utf-8")
    inicio = fuente.index("\\subsubsection{Áreas naturales protegidas, sitios Ramsar")
    fin = fuente.index("\\newpage", inicio)
    env = Environment(
        block_start_string="<%",
        block_end_string="%>",
        variable_start_string="<<",
        variable_end_string=">>",
    )
    ctx = {
        key: str(value)
        for key, value in scalars.items()
        if key.startswith("ge_anp_") and value is not None
    }
    ctx.update(
        ge_anp_hay=build_anp_flags(scalars),
        nombre_region="Lagunas",
        ge_anio={"anp": "2025"},
    )
    return env.from_string(fuente[inicio:fin]).render(**ctx)


def test_narrativa_con_anp_ramsar_y_advc():
    texto = _texto(BASE)

    assert "se registran 2 áreas naturales protegidas" in texto
    assert "predomina el ámbito federal" in texto
    assert "(ADVC) certificadas" in texto
    assert "sitios Ramsar" in texto
    assert "En conjunto, ambas figuras de conservación abarcan 15304.07" in texto
    assert "Ramsar concentra" not in texto


def test_narrativa_sin_ramsar_ni_advc_no_presenta_ceros():
    texto = _texto({**BASE, "ge_anp_sup_ramsar": 0.0, "ge_anp_sup_advc": 0.0})

    assert "La región no registra sitios Ramsar." in texto
    assert "no registra áreas destinadas voluntariamente" in texto
    assert "En conjunto" not in texto


def test_narrativa_sin_anp():
    texto = _texto(
        {
            **BASE,
            "ge_anp_superficie_protegida_ha": 0.0,
            "ge_anp_numero_anp": 0,
            "ge_anp_ambito_predominante": None,
            "ge_anp_pct_ambito_predominante": None,
        }
    )

    assert "no se registran áreas naturales protegidas" in texto
    assert "ámbito" not in texto
    assert "En conjunto" not in texto


@pytest.mark.parametrize(
    "clave", ["ge_anp_sup_ramsar", "ge_anp_superficie_protegida_ha"]
)
def test_sin_informacion_no_se_confunde_con_cero(clave):
    texto = _texto({**BASE, clave: None})

    assert "no se dispone de información" in texto.lower()
