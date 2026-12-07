from core.utils.regions import get_all_region_claves
from pipelines.historia.extract import REGION_MAP_FILES, find_region_map


def test_cada_region_tiene_archivo_de_mapa():
    assert set(REGION_MAP_FILES) == set(get_all_region_claves())


def test_clave_desconocida_no_tiene_mapa():
    assert find_region_map("99") is None
