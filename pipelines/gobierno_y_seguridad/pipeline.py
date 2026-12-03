from core.pipelines.section import Section
from core.utils.regions import Region
from pipelines.gobierno_y_seguridad.analizer import Analizer
from pipelines.gobierno_y_seguridad.extract import Extract


class GobiernoYSeguridad(Section):
    def run(self, region: Region) -> dict:
        return Analizer(region).execute(Extract().execute(region))
