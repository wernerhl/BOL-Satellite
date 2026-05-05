"""§6 / §7 / §8 — manual data sources that can't be programmatically pulled.

Prints exact URLs, file targets, and column expectations.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import abs_path, ensure_dir, paths

INSTRUCTIONS = """
================================================================================
MANUAL DATA SOURCES — coca, census, FELCN
================================================================================

§6 COCA CULTIVATION  -> {coca_dir}
  - UNODC Bolivia annual surveys (2003–2024):
      https://www.unodc.org/unodc/en/crop-monitoring/index.html
      Look under "Bolivia" → Coca Cultivation Survey PDF for each year.
  - ONDCP (White House) cross-validation estimates (annual press release).
  - DIGPROCOCA / CONALTID — request municipal-level data directly.
  Drop PDFs into {coca_dir}/raw/ then run the (TODO) extractor that
  reads the regional summary tables and writes:
    {coca_csv}
  with columns: year, region, province, hectares_unodc, hectares_ondcp

§7 CENSUS + POVERTY  -> {census_dir}
  - INE Bolivia 2012 municipal tabulations:
      https://www.ine.gob.bo/  →  Censo 2012  →  Cuadros estadísticos
      Save NBI, household, and housing-material tables as CSVs.
  - INE Censo 2024 preliminary results:
      https://censo.ine.gob.bo/
  - UDAPE consumption-based poverty maps:
      http://www.udape.gob.bo/
  - SAE poverty estimates: copy from
      /Users/whl/pCloud Drive/Data/BOL/PovertyMap/
  - ECH household surveys: INE → "Encuesta de Hogares" tab.
  Place files in {census_dir}/ with self-explanatory filenames.

§8 FELCN INTERDICTION  -> {felcn_dir}
  - FELCN annual reports: search "FELCN informe anual <YEAR>"
      (also try Ministerio de Gobierno + UNODC SIMCI summaries).
  - InSight Crime database:  https://insightcrime.org
  - For georeferenced events: scrape press releases mentioning lab
    destructions / seizures with municipality names; geocode via Nominatim
    (the centroid of the named municipality is acceptable).
  Write:
    {felcn_annual}
      year, department, province, labs_destroyed_paste, labs_destroyed_hcl,
      cocaine_base_tons, cocaine_hcl_tons, precursors_tons, hectares_eradicated
    {felcn_events}
      date, lat, lon, department, province, municipality, event_type,
      quantity_kg, source_url

================================================================================
"""


def main() -> None:
    p = paths()
    for key in ("coca", "census", "felcn"):
        ensure_dir(p[key]["dir"])

    print(INSTRUCTIONS.format(
        coca_dir=abs_path(p["coca"]["dir"]),
        coca_csv=abs_path(p["coca"]["panel_csv"]),
        census_dir=abs_path(p["census"]["dir"]),
        felcn_dir=abs_path(p["felcn"]["dir"]),
        felcn_annual=abs_path(p["felcn"]["annual_csv"]),
        felcn_events=abs_path(p["felcn"]["events_csv"]),
    ))


if __name__ == "__main__":
    main()
