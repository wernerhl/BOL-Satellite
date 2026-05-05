"""V2 addendum manual sources — instructions for what the agent can't fetch.

Covers Priority-1 1B/1C/1D/1E, Priority-2 2B/2C, Priority-3 3C/3D, and
Priority-4 4A/4B from data_acquisition_addendum_v2.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import abs_path, ensure_dir, paths

INSTRUCTIONS = """
================================================================================
V2 ADDENDUM — MANUAL DATA SOURCES
================================================================================

PRIORITY 1 — Coca core
─────────────────────────────────────────────────────────────────────────────────

§1B FELCN INTERDICTION  -> {felcn_dir}
  Sources:
    - FELCN annual reports — search "FELCN informe gestión <YEAR>"
    - UNODC Bolivia Coca Monitoring Reports (annual)
    - Press releases from Ministerio de Gobierno
    - InSight Crime Bolivia coverage
  Variables:
    - Labs destroyed (paste vs HCl), by department and municipality if available
    - Cocaine base seized (tons), by department
    - Cocaine HCl seized (tons), by department
    - Precursor chemicals seized (tons)
    - Hectares eradicated, by municipality
  Output:
    {felcn_annual}
      year, department, province, labs_paste, labs_hcl,
      cocaine_base_tons, cocaine_hcl_tons, precursors_tons, hectares_eradicated
    {felcn_events}
      date, lat, lon, municipality, event_type, quantity_kg, source_url

§1C ANNUAL HCl SEIZURE SERIES  -> {felcn_dir}
  Sources: UNODC World Drug Report, FELCN, US INCSR Bolivia chapters
  Known: 2020 = 5.8 t, 2023 = 21.3 t
  Missing: 2018, 2019, 2021, 2022, 2024, 2025
  Output:
    {hcl_series}
      year, hcl_tons, source

§1D DIGECO COCA LEAF PRICES  -> {digeco_dir}
  Markets: Sacaba (Cochabamba), Villa Fátima (La Paz)
  Period: monthly, 2018–2025
  Source: DIGECO (Dirección General de la Coca e Industrialización), or UNODC
  Output:
    {digeco_prices}
      year, month, market, price_bs_per_arroba, price_bs_per_lb, source

§1E CATO REGISTRY  -> {digeco_dir}
  Source: Vice Ministry of Coca and Integral Development (Viceministerio de la Coca)
  Note: requires formal data request
  Output:
    {cato_registry}
      cod_mun, mun_name, year, registered_growers, total_catos


PRIORITY 2 — Chutos extension
─────────────────────────────────────────────────────────────────────────────────

§2B VEHICLE REGISTRATION (RUAT)  -> {vehicles_csv_dir}
  Source:
    - ATT (Autoridad de Transportes y Telecomunicaciones)
    - INE transportation statistics (yearbook 'Bolivia en Cifras')
    - RUAT (Registro Único Automotor de Transporte) — data request
  Period: 2023 or 2024 (most recent municipal-level data)
  Output:
    {vehicles_csv}
      cod_mun, year, motorcycles, automobiles, light_trucks, heavy_trucks,
      buses, total_vehicles

§2C CHUTO FLEET ESTIMATES  -> {chutos_dir}
  Sources:
    - Aduana Nacional press releases
    - Vice Ministry of Transport reports
    - Media: search "autos chutos Bolivia" + "cantidad"
    - Congressional debates on chuto legalization (Ley de Regularización)
    - CADEA / CAEB automotive dealers associations
  Output:
    {chuto_fleet}
      year, scope (national|department), department, estimate_count, source_url, source_quote


PRIORITY 3 — Mining extension
─────────────────────────────────────────────────────────────────────────────────

§3C AJAM MINING CONCESSIONS  -> {concessions_dir}
  Source: AJAM (Autoridad Jurisdiccional Administrativa Minera)
          or GeoBolivia https://geo.gob.bo/ → Minería
  Format: Shapefile or GeoJSON
  Variables: concession name, holder, mineral type, status (active/expired/illegal)
  Drop the .shp / .gpkg / .geojson into the dir; downstream zonal join will pick
  it up via geopandas.read_file.

§3D GOLD PRODUCTION  -> {mining_dir}
  Source: Ministerio de Minería y Metalurgia, or SENARECOM
  Variables: ounces / grams produced by cooperative and municipality
  Output:
    {gold_production}
      year, cod_mun, mun_name, cooperative, gold_grams, gold_ounces, source


PRIORITY 4 — Priors
─────────────────────────────────────────────────────────────────────────────────

§4A COLOMBIA / PERU COCA SUITABILITY  -> {priors_dir}/ecological/
  Sources:
    - Colombia: SIMCI — UNODC monitoring (annual GIS data or density maps)
    - Peru: DEVIDA / CORAH monitoring
  Resolution: ideally 1 ha or polygon-level. If only density grids, digitize.
  Covariates needed at same resolution:
    SRTM elevation, slope, ERA5 temperature, CHIRPS precipitation,
    ESA WorldCover land cover.
  Workflow (out of scope for the agent — multi-day project):
    1. Stage Col + Peru coca polygons under {priors_dir}/ecological/raw/
    2. Train P(coca | ecology) random forest on Col+Peru
    3. Apply OOS to Bolivia 1 km² grid
    4. Aggregate to municipality mean suitability → {ecological_csv}
       cod_mun, mun_name, mean_suitability, suitable_area_ha

§4B NEWS CORPUS (LA LINTERNA OR EQUIVALENT)  -> {priors_dir}/news/
  Sources for systematic scrape:
    ANF, ABI, Los Tiempos, El Deber, Página Siete, Opinión, La Razón
  Search terms: "narcotráfico" OR "cocaína" OR "droga" OR "FELCN" OR "laboratorio"
                AND <municipality name>
  If La Linterna's archive (La Memoria) has already indexed and geocoded
  drug-related content, extract directly from there.
  Output:
    {news_csv}
      cod_mun, mun_name, year, article_count, smoothed_prior

================================================================================
"""


def main() -> None:
    p = paths()
    for sub in ("firms_v2", "felcn_v2", "digeco", "chutos", "mining", "priors", "validation"):
        ensure_dir(p[sub]["dir"])
    ensure_dir(p["chutos"]["daily_no2_dir"])
    ensure_dir(Path(p["chutos"]["vehicles_csv"]).parent)
    ensure_dir(p["mining"]["concessions_dir"])
    ensure_dir(Path(p["priors"]["ecological_csv"]).parent)
    ensure_dir(Path(p["priors"]["news_csv"]).parent)

    print(INSTRUCTIONS.format(
        felcn_dir=abs_path(p["felcn_v2"]["dir"]),
        felcn_annual=abs_path(p["felcn_v2"]["annual_csv"]),
        felcn_events=abs_path(p["felcn_v2"]["events_csv"]),
        hcl_series=abs_path(p["felcn_v2"]["hcl_series_csv"]),
        digeco_dir=abs_path(p["digeco"]["dir"]),
        digeco_prices=abs_path(p["digeco"]["prices_csv"]),
        cato_registry=abs_path(p["digeco"]["cato_registry_csv"]),
        vehicles_csv=abs_path(p["chutos"]["vehicles_csv"]),
        vehicles_csv_dir=abs_path(p["chutos"]["vehicles_csv"]).parent,
        chutos_dir=abs_path(p["chutos"]["dir"]),
        chuto_fleet=abs_path(p["chutos"]["fleet_csv"]),
        concessions_dir=abs_path(p["mining"]["concessions_dir"]),
        mining_dir=abs_path(p["mining"]["dir"]),
        gold_production=abs_path(p["mining"]["gold_production_csv"]),
        priors_dir=abs_path(p["priors"]["dir"]),
        ecological_csv=abs_path(p["priors"]["ecological_csv"]),
        news_csv=abs_path(p["priors"]["news_csv"]),
    ))


if __name__ == "__main__":
    main()
