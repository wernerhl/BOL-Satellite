# BOL-Satellite

**What the Census Cannot See** — Bolivia coca / cocaine satellite-proxy
data pipeline. Builds a 344-municipality × monthly panel from VIIRS,
TROPOMI (NO₂ + CO), Sentinel-2, Open Buildings v3, NASA FIRMS, OSM,
SRTM, CHIRPS, ERA5, and WorldPop, plus manual interdiction / coca / census
sources, and merges everything into a single `municipal_panel.csv` ready
for the v2 paper.

Source spec: [`data_acquisition_instructions.md`](data_acquisition_instructions.md)
+ [`data_acquisition_addendum_v2.md`](data_acquisition_addendum_v2.md)
+ [`geographic_reference.md`](geographic_reference.md).

## Final panel

[`census_cannot_see/municipal_panel.csv`](census_cannot_see/municipal_panel.csv)
— 49,536 rows × 49 cols (344 munis × 144 months from 2014–2025).

| Column groups | Source |
|---|---|
| `cod_mun, mun_name, department, year, month` | GADM L3 (§1) |
| `mean_radiance, median_radiance, sum_radiance, pixel_count` | VIIRS DNB monthly (§2) |
| `mean_no2, median_no2, valid_pixel_count` | TROPOMI NO₂ monthly (§3) |
| `mean_ndvi, mean_ndbi, swir_zinc_index, builtup_fraction` | Sentinel-2 annual (§5) |
| `building_count, total_footprint_m2, mean_building_area_m2` | Google Open Buildings v3 (§4) |
| `mean_elevation_m, mean_slope_deg` | SRTM (§9a) |
| `road_length_km, road_density_km_per_km2, area_km2` | OSM (§9b) |
| `mean_precip_mm` | CHIRPS (§9c) |
| `mean_temp_c` | ERA5-Land (§9c) |
| `population_total` | WorldPop (§9f) |
| `dist_argentina_km, dist_brazil_km, dist_chile_km, dist_paraguay_km, dist_peru_km` | Natural Earth (§9e) |
| `mean_co, co_n_pixels, no2_co_ratio` | TROPOMI CO monthly (v2 §3B) |
| `fire_count, fire_count_viirs, fire_count_modis, total_frp, mean_frp, season` | NASA FIRMS (v2 §1A) |
| `weekday_no2, weekend_no2, weekly_excess` | TROPOMI NO₂ daily × DOW collapse (v2 §2A) |
| `mining_disturbed_ha, mining_ndvi_change, mining_ndvi_sum` | Sentinel-2 mining-corridor NDVI (v2 §3A) |

## Stack

- Python 3.12 venv (mirrored after `whl.BoliviaSatellite/.venv`)
- Google Earth Engine — service-account auth via `_common.init_ee()`
- GCS staging bucket for batch exports → `src/00_fetch/sync_gcs.py` pulls down
- pyogrio + GDAL OSM driver (no fiona, no pyrosm — see notes in [`data_acquisition_addendum_v2.md`](data_acquisition_addendum_v2.md))

## Layout

```
BOL-Satellite/
├── Makefile                       all build targets — `make help`
├── README.md                      this file
├── .env.example                   credentials template
├── config/
│   ├── paths.yaml                 every output path + GEE collection IDs
│   └── zones.yaml                 Chapare/Yungas/Santa Cruz priority zones
├── src/
│   ├── _common.py                 init_ee(), paths(), zones()
│   ├── 00_fetch/                  one fetch script per source
│   │   ├── _ee_helpers.py         municipios_fc(), export_table_to_gcs()
│   │   ├── fetch_boundaries.py    §1 GADM L3 → bolivia_municipios.gpkg
│   │   ├── fetch_viirs.py         §2 VIIRS DNB monthly avg_rad
│   │   ├── fetch_no2.py           §3 TROPOMI NO₂ monthly + seasonal
│   │   ├── fetch_buildings.py     §4 Google Open Buildings v3
│   │   ├── fetch_sentinel2.py     §5 NDVI / NDBI / SWIR annual
│   │   ├── fetch_dem.py           §9a SRTM
│   │   ├── fetch_chirps.py        §9c CHIRPS monthly
│   │   ├── fetch_era5.py          §9c ERA5-Land monthly
│   │   ├── fetch_worldpop.py      §9f WorldPop annual
│   │   ├── fetch_borders.py       §9e centroid → BR/PE/PY/AR/CL
│   │   ├── fetch_osm.py           §9b OSM Bolivia roads
│   │   ├── fetch_firms.py         §9d / v2 §1A NASA FIRMS Area API
│   │   ├── fetch_no2_daily_dow.py v2 §2A daily TROPOMI NO₂ + DOW
│   │   ├── fetch_co_monthly.py    v2 §3B TROPOMI CO monthly
│   │   ├── fetch_mining_ndvi.py   v2 §3A NDVI mining corridors
│   │   ├── queue_all_gee.py       submit every GEE export
│   │   ├── sync_gcs.py            mirror gs://...coca/ → census_cannot_see/
│   │   ├── ee_status.py           list active EE batch tasks
│   │   ├── manual_instructions.py    §6/§7/§8 manual-source playbook
│   │   └── manual_instructions_v2.py v2 §1B/C/D/E §2B/C §3C/D §4A/B
│   ├── 01_process/
│   │   ├── aggregate_firms.py     11M FIRMS pts → muni-month panel
│   │   └── aggregate_no2_dow.py   daily DOW NO₂ → weekday/weekend collapse
│   └── 02_panel/
│       └── build_panel.py         merge into census_cannot_see/municipal_panel.csv
└── census_cannot_see/             data outputs
    ├── 01_boundaries/             bolivia_municipios.gpkg (344 munis)
    ├── 02_nightlights/            municipal_nightlights.csv (49,536 rows)
    ├── 03_no2/                    monthly + seasonal
    ├── 04_buildings/              municipal_buildings.csv
    ├── 05_sentinel2/              municipal_indices_annual.csv
    ├── 06_coca/                   (manual — UNODC PDFs)
    ├── 07_census/                 (manual — INE 2012 / 2024)
    ├── 08_felcn/                  (manual — interdiction)
    ├── 09_auxiliary/              elevation, roads, borders, precip, temp, worldpop, FIRMS aggregated
    ├── 10_firms_fires/            firms_fires_municipal.csv
    ├── 11_felcn/                  (v2 manual)
    ├── 12_digeco_prices/          (v2 manual)
    ├── 13_chutos/                 daily NO₂ DOW (raw skipped) + weekly decomp
    ├── 14_mining/                 CO, NDVI corridors (concessions manual)
    ├── 15_priors/                 (manual — ecological / news / census anomaly)
    ├── 16_validation/             (manual — UNODC production / seizure series)
    └── municipal_panel.csv        FINAL — 49,536 × 49
```

## Data NOT in the repo (regenerable via `make`)

5 raw files exceed GitHub's 100 MB hard cap and are excluded:

| File | Size | How to regenerate |
|---|---:|---|
| `census_cannot_see/09_auxiliary/bolivia-latest.osm.pbf` | 170 MB | `make osm` — Geofabrik download |
| `census_cannot_see/09_auxiliary/firms_fires_bolivia.csv` | 1.1 GB | `make firms` (writes per-source files, then concats) |
| `census_cannot_see/09_auxiliary/firms_viirs_snpp_sp.csv` | 515 MB | same |
| `census_cannot_see/09_auxiliary/firms_viirs_noaa20_sp.csv` | 412 MB | same |
| `census_cannot_see/09_auxiliary/firms_modis_sp.csv` | 133 MB | same |
| `census_cannot_see/13_chutos/daily_no2/no2_daily_dow.csv` | 122 MB | `make v2-no2-daily` (GEE export, ~3 hr) |

The DERIVED municipal-level panels (`firms_fires_municipal.csv`, `no2_weekly_decomp.csv`, `municipal_roads.csv`) ARE in the repo, so the final `municipal_panel.csv` is reproducible without rerunning the heavy pulls.

## Setup

```bash
git clone https://github.com/wernerhl/BOL-Satellite.git
cd BOL-Satellite
cp .env.example .env  # fill in GCP_PROJECT_ID, GCS_BUCKET, GOOGLE_APPLICATION_CREDENTIALS, FIRMS_MAP_KEY
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # see ./requirements.txt
make help
```

## Build targets

```bash
make boundaries        # §1 — required first (everything joins on cod_mun)
make ee-queue          # §2–§5, §9a/c/f — submit all v1 GEE exports
make ee-queue-v2       # v2 §2A §3A §3B GEE exports
make ee-status         # poll active EE batch tasks
make sync              # pull completed CSVs from GCS
make osm firms borders # local + Area-API pulls
make manual            # v1 §6/§7/§8 instructions
make v2-manual         # v2 §1B/C/D/E §2B/C §3C/D §4A/B instructions
make panel             # merge everything → municipal_panel.csv
```

## Status

| Section | Status |
|---|---|
| §1 boundaries — GADM L3 (344 munis) | ✅ |
| §2 VIIRS DNB monthly | ✅ |
| §3 TROPOMI NO₂ monthly + seasonal | ✅ |
| §4 Open Buildings v3 | ✅ |
| §5 Sentinel-2 NDVI/NDBI annual | ✅ |
| §6 UNODC coca PDFs | 📋 manual |
| §7 INE census 2012 / 2024 | 📋 manual |
| §8 FELCN interdiction | 📋 manual |
| §9a SRTM, §9b OSM, §9c CHIRPS+ERA5, §9d FIRMS, §9e borders, §9f WorldPop | ✅ |
| v2 §1A FIRMS (11.13 M raw → 28,797 muni-mo) | ✅ |
| v2 §1B–§1E (FELCN, HCl series, DIGECO, cato registry) | 📋 manual |
| v2 §2A daily NO₂×DOW + weekly decomp | ✅ |
| v2 §2B–§2C (RUAT, chuto fleet) | 📋 manual |
| v2 §3A mining-corridor NDVI | ✅ |
| v2 §3B TROPOMI CO monthly | ✅ |
| v2 §3C–§3D (AJAM, gold) | 📋 manual |
| v2 §4A–§4B (ecological prior, news corpus) | 📋 manual |

Author: Werner H. Hernani-Limarino · `wernerhl@gmail.com` · No institutional affiliations.
