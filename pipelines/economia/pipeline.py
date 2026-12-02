from core.pipelines.section import Section
from core.utils.regions import Region
from pipelines.economia.analizer import Analizer
from pipelines.economia.extract import Extract


class Economia(Section):
    def run(self, region: Region) -> dict:
        return Analizer(region).execute(Extract().execute(region))
