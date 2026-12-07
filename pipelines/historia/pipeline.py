from core.pipelines.section import Section
from core.utils.regions import Region
from pipelines.historia.analizer import Analizer
from pipelines.historia.extract import Extract, find_region_map


class Historia(Section):
    def run(self, region: Region) -> dict:
        # Transitorio: textos del municipio representante hasta migrar la sección
        municipio_id = region.representante
        raw = Extract().execute(municipio_id)
        raw["mapa_path"] = find_region_map(region.clave)
        raw["region_nombre"] = region.nombre
        return Analizer(municipio_id).execute(raw)
