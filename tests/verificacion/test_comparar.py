from scripts.verificacion.comparar import (
    DIFF,
    ND_CONSISTENTE,
    OK,
    check,
    check_tabla,
    coincide,
    coincide_texto,
    parse_cifra,
)


def test_parse_cifra_con_comas_y_nd():
    assert parse_cifra("12,345.67") == 12345.67
    assert parse_cifra("84\\,335") == 84335
    assert parse_cifra("-0.33") == -0.33
    assert parse_cifra(14) == 14
    for nd in ("N/D", "\\ND", "", None):
        assert parse_cifra(nd) is None


def test_coincide_redondea_a_los_decimales_mostrados():
    assert coincide("48.70", 48.7049)
    assert not coincide("48.70", 48.71)
    assert coincide("84\\,335", 84335.4)
    assert coincide("1,234.5", 1234.54)
    assert not coincide("5", 6)


def test_coincide_nd():
    assert coincide("\\ND", None)
    assert not coincide("\\ND", 3.2)
    assert not coincide("3.20", None)


def test_coincide_texto_sin_acentos_ni_mayusculas():
    assert coincide_texto("Huejúcar", "HUEJUCAR")
    assert coincide_texto("Ind. eléctrica", "ind eléctrica")
    assert not coincide_texto("Colotlán", "Bolaños")


def test_check_estados():
    assert check("S", "v", "1.50", 1.504).estado == OK
    assert check("S", "v", "1.50", 1.6).estado == DIFF
    assert check("S", "v", "\\ND", None).estado == ND_CONSISTENTE
    assert check("S", "v", "\\ND", 2).estado == DIFF


def test_check_tabla_filas_ausentes():
    filas = [{"municipio": "Bolaños", "total": "10"}, {"municipio": "X", "total": "1"}]
    out = check_tabla("S", "t", filas, {"BOLAÑOS": {"total": 10}, "Y": {"total": 2}})
    assert [(c.variable, c.estado) for c in out] == [
        ("t[Bolaños].total", OK),
        ("t[X]", DIFF),
        ("t[Y]", DIFF),
    ]
