from pathlib import Path

import pytest

from main import SECCIONES


@pytest.mark.parametrize("seccion", SECCIONES)
def test_seccion_tiene_template(seccion):
    assert (Path("templates/sections") / f"{seccion}.tex.j2").exists()
