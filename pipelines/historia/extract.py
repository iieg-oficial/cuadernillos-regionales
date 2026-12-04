import json
import re
import ssl
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from core.pipelines.stage import Stage
from core.settings import HistoriaSettings
from core.utils.logger import Logger
from core.utils.maps import get_draft_path
from core.utils.municipalities import get_municipio_nombre
from core.utils.regions import get_all_regions

CATALOG_PATH = Path("assets/catalogs/historia.json")
REGION_MAPS_DIR = Path("assets/maps/geografia/mapas_regionales")
# Nombre de archivo de cada región en REGION_MAPS_DIR
REGION_MAP_FILES = {
    "01": "norte",
    "02": "altos_n",
    "03": "altos_s",
    "04": "cienega",
    "05": "sureste",
    "06": "sur",
    "07": "sierra_amula",
    "08": "costa_sur",
    "09": "costa_sierra",
    "10": "valles",
    "11": "lagunas",
    "12": "centro",
}
INDEX_URL = "https://iieg.gob.mx/ns/?page_id=21707"

NEXT_SECTION_PATTERNS = [
    "\x0cGeograf",
    "Geografía y Medio Ambiente",
    "GEOGRAFÍA",
    "\x0cDemograf",
    "\x0cEconom",
]

NOISE_PATTERNS = [
    re.compile(r"Figura \d+\.[^\n]*\n"),
    re.compile(r"Localización geográfica\.\n"),
    re.compile(r"Elaboración del IIEG\.[^\n]*\n"),
    re.compile(r"Página \d+\n"),
]


def _ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def _fetch_pdf_links() -> dict[str, str]:
    ctx = _ssl_context()
    with urllib.request.urlopen(INDEX_URL, timeout=30, context=ctx) as resp:
        html = resp.read().decode("utf-8", errors="ignore")
    pattern = re.compile(
        r'href=["\']('
        + re.escape("https://iieg.gob.mx")
        + r'[^"\']*\.pdf[^"\']*)["\'][^>]*>([^<]+)',
        re.IGNORECASE,
    )
    links = {}
    for url, name in pattern.findall(html):
        links[name.strip()] = url
    return links


def _extract_historia_from_pdf(url: str) -> str:
    ctx = _ssl_context()
    with urllib.request.urlopen(url, timeout=60, context=ctx) as resp:
        pdf_bytes = resp.read()
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp_path = tmp.name
    try:
        result = subprocess.run(
            ["pdftotext", tmp_path, "-"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        text = result.stdout
    finally:
        Path(tmp_path).unlink(missing_ok=True)

    parts = text.split("Toponimia")
    if len(parts) < 3:
        return ""

    content = "Toponimia" + parts[2]

    end_pos = len(content)
    for pat in NEXT_SECTION_PATTERNS:
        idx = content.find(pat)
        if idx != -1:
            end_pos = min(end_pos, idx)

    historia = content[:end_pos]

    for noise in NOISE_PATTERNS:
        historia = noise.sub("", historia)

    historia = re.sub(r"\n{3,}", "\n\n", historia)
    historia = historia.strip()

    ctx_marker = "Contexto histórico"
    if ctx_marker in historia:
        idx = historia.index(ctx_marker)
        toponimia = historia[:idx].replace("Toponimia", "", 1).strip()
        contexto = historia[idx + len(ctx_marker) :].strip()
    else:
        toponimia = historia.replace("Toponimia", "", 1).strip()
        contexto = ""

    return {"toponimia": toponimia, "contexto_historico": contexto}


def _load_municipios() -> dict[str, str]:
    return {
        m["municipio"]: str(m["id"]).zfill(3)
        for region in get_all_regions()
        for m in region.municipios
    }


def _get_nombre(municipio_id: str) -> str:
    try:
        return get_municipio_nombre(str(int(municipio_id)))
    except ValueError:
        return ""


def _build_catalog(pdf_links: dict[str, str], mun_ids: dict[str, str]) -> dict:
    catalog = {}
    for mun_name, mun_id in mun_ids.items():
        url = pdf_links.get(mun_name)
        if not url:
            catalog[mun_id] = {"texto": ""}
            continue
        try:
            texto = _extract_historia_from_pdf(url)
        except Exception:
            texto = ""
        if isinstance(texto, dict):
            catalog[mun_id] = texto
        else:
            catalog[mun_id] = {"toponimia": texto, "contexto_historico": ""}
    return catalog


def find_region_map(clave: str) -> Path | None:
    p = REGION_MAPS_DIR / f"{REGION_MAP_FILES.get(clave, '')}.png"
    if not p.is_file():
        return None
    if HistoriaSettings().HISTORIA_MAPS_QUALITY == "draft":
        return get_draft_path(p, f"historia/regiones/{clave}", "hi_ubicacion")
    return p


class Extract(Stage):
    def execute(self, input_data: str = None) -> dict:
        municipio_id = str(input_data).zfill(3)

        if not CATALOG_PATH.exists():
            Logger.info("Historia: generando catálogo desde PDFs")
            mun_ids = _load_municipios()
            pdf_links = _fetch_pdf_links()
            catalog = _build_catalog(pdf_links, mun_ids)
            CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            with CATALOG_PATH.open("w", encoding="utf-8") as f:
                json.dump(catalog, f, ensure_ascii=False, indent=2)

        Logger.info("Historia: extrayendo datos del catálogo")
        with CATALOG_PATH.open(encoding="utf-8") as f:
            catalog = json.load(f)

        entry = catalog.get(municipio_id, {})
        return {
            "toponimia": entry.get("toponimia", ""),
            "contexto_historico": entry.get("contexto_historico", ""),
            "municipio_nombre": _get_nombre(municipio_id),
        }
