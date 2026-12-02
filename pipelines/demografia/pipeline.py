from core.pipelines.section import Section
from core.utils.regions import Region
from pipelines.demografia.analizer import Analizer
from pipelines.demografia.extract import Extract


class Demografia(Section):
    def run(self, region: Region) -> dict:
        return Analizer(region).execute(Extract().execute(region))
