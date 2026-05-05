# What the Census Cannot See
## Data Acquisition Instructions

All data should be stored in a structured project directory:

```
census_cannot_see/
├── 01_boundaries/
├── 02_nightlights/
├── 03_no2/
├── 04_buildings/
├── 05_sentinel2/
├── 06_coca/
├── 07_census/
├── 08_felcn/
└── 09_auxiliary/
```

---

## 1. Bolivia Municipality Shapefiles

**What:** Official administrative boundaries at the municipal level (339 municipalities).

**Source:** INE Bolivia or GADM.

**Instructions:**

- Download GADM level 3 (municipalities) for Bolivia from https://gadm.org/download_country.html — select Bolivia, format: GeoPackage or Shapefile.
- Alternative: IGM Bolivia shapefiles from GeoBolivia (https://geo.gob.bo/). Navigate to "Límites" → "Municipios." Download as .shp.
- Verify CRS is EPSG:4326 (WGS84) or reproject.
- Key fields needed: municipality code (cod_mun or equivalent), municipality name, department, province.
- Save to `01_boundaries/bolivia_municipios.gpkg`

---

## 2. VIIRS Nighttime Lights (Monthly Composites)

**What:** Monthly cloud-free nighttime radiance, 2012–2025, ~500m resolution.

**Source:** Colorado School of Mines / Earth Observation Group (EOG).

**Instructions:**

- Go to https://eogdata.mines.edu/products/vnl/
- Download **VNL V2.1 Monthly** composites for Bolivia's bounding box.
- Alternatively, use Google Earth Engine (GEE):
  - Collection: `NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG`
  - Band: `avg_rad` (average radiance, nW/cm²/sr)
  - Temporal range: `2014-01-01` to `2025-12-31`
  - Spatial filter: clip to Bolivia boundary
  - Export: as monthly GeoTIFF, one file per month, to Google Drive
- GEE script template:

```javascript
var bolivia = ee.FeatureCollection('FAO/GAUL/2015/level0')
  .filter(ee.Filter.eq('ADM0_NAME', 'Bolivia'));

var viirs = ee.ImageCollection('NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG')
  .filterDate('2014-01-01', '2025-12-31')
  .filterBounds(bolivia)
  .select('avg_rad');

// Export each month as GeoTIFF
var months = viirs.toList(viirs.size());
// Loop or use batch export tool (gee_tools or geemap)
```

- For each municipality: compute mean and median radiance per month using zonal statistics against the municipality shapefile.
- Save raw rasters to `02_nightlights/raw/` and zonal stats to `02_nightlights/municipal_nightlights.csv`

**Output columns:** `cod_mun, year, month, mean_radiance, median_radiance, sum_radiance, pixel_count`

---

## 3. TROPOMI NO₂ (Sentinel-5P)

**What:** Tropospheric NO₂ vertical column density, daily, ~3.5×5.5 km, 2018–2025.

**Source:** Copernicus / Google Earth Engine.

**Instructions:**

### Option A: Google Earth Engine (recommended for zonal stats)

- Collection: `COPERNICUS/S5P/OFFL/L3_NO2`
- Band: `tropospheric_NO2_column_number_density` (mol/m²)
- Quality filter: use `qa_value > 0.75` to remove cloud-contaminated pixels
- Temporal range: `2018-06-01` to `2025-12-31` (TROPOMI operational from mid-2018)
- Spatial filter: clip to Bolivia boundary

```javascript
var no2 = ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_NO2')
  .filterDate('2018-06-01', '2025-12-31')
  .filterBounds(bolivia)
  .filter(ee.Filter.gt('ALGORITHM_FLAGS', 0))
  .select('tropospheric_NO2_column_number_density');

// Monthly composites
var months = ee.List.sequence(2018, 2025);
// For each year-month, compute mean NO2, then zonal stats per municipality
```

- Compute **monthly mean** NO₂ per municipality via zonal statistics.
- **Critical:** also compute **seasonal decomposition** — separate wet season (Nov–Apr) from dry season (May–Oct) means per municipality per year. The dry season captures agricultural burning + labs. The wet season captures labs only.

### Option B: Direct download from Copernicus Data Space

- Go to https://dataspace.copernicus.eu/
- Search for product type: `L3__NO2___`
- Filter by AOI (Bolivia bounding box: roughly -70 to -57 lon, -23 to -9 lat)
- Download NetCDF4 files
- Process with Python (xarray + rioxarray)

```python
import xarray as xr
ds = xr.open_dataset('S5P_OFFL_L3__NO2____*.nc')
no2 = ds['tropospheric_NO2_column_number_density']
no2_filtered = no2.where(ds['qa_value'] > 0.75)
```

- Save zonal stats to `03_no2/municipal_no2_monthly.csv`

**Output columns:** `cod_mun, year, month, mean_no2, median_no2, valid_pixel_count, season`

### Bonus: Sentinel-2 high-res NO₂ plume detection

- This is for the lab-level detection exercise (secondary analysis).
- Collection: `COPERNICUS/S2_SR_HARMONIZED`
- Bands needed: B1 (aerosol/ultrablue, 60m) and B2 (blue, 10m)
- Following the method in Hakkarainen et al. (2023, PNAS), compute the NO₂ proxy as the residual of B1 after controlling for surface reflectance using B2–B4.
- Focus on known lab zones: Chapare interior, Carrasco park perimeter, TIPNIS southern edge.
- This is computationally intensive — limit to a few case-study tiles initially.

---

## 4. Building Footprints

**What:** Individual building polygons with area, for tracking construction growth.

**Source:** Google Open Buildings V3 + Microsoft Building Footprints.

**Instructions:**

### Google Open Buildings

- Go to https://sites.research.google/open-buildings/
- Download tiles covering Bolivia. The data is in CSV format with lat, lon, area, confidence.
- Filter `confidence >= 0.7`
- Spatially join to municipality shapefile.
- Compute per municipality: total building count, total footprint area (m²), mean building area.

### Microsoft Building Footprints

- Go to https://github.com/microsoft/GlobalMLBuildingFootprints
- Download Bolivia GeoJSON from the releases page.
- Same processing: spatial join to municipalities, compute count and total area.

### Temporal change (critical)

- Google Open Buildings has multiple vintages. Download all available versions to compute building count growth rates.
- Alternatively, use GEE to access `GOOGLE/Research/open-buildings/v3/polygons`
- For temporal change, combine with Sentinel-2 derived built-up indices (see Section 5).

- Save to `04_buildings/municipal_buildings.csv`

**Output columns:** `cod_mun, source, vintage_year, building_count, total_footprint_m2, mean_building_area_m2`

---

## 5. Sentinel-2 Derived Indices

**What:** NDVI, built-up index (NDBI), and roof material classification at 10m, 2016–2025.

**Source:** Google Earth Engine.

**Instructions:**

- Collection: `COPERNICUS/S2_SR_HARMONIZED`
- Cloud masking: use `QA60` band or `s2cloudless` probability layer
- Bands:
  - NDVI = (B8 - B4) / (B8 + B4)
  - NDBI = (B11 - B8) / (B11 + B8) — built-up index
  - B11, B12 (SWIR) — for roof material discrimination (zinc vs. tile vs. thatch)

```javascript
var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterDate('2016-01-01', '2025-12-31')
  .filterBounds(bolivia)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20));

var addIndices = function(img) {
  var ndvi = img.normalizedDifference(['B8', 'B4']).rename('NDVI');
  var ndbi = img.normalizedDifference(['B11', 'B8']).rename('NDBI');
  return img.addBands([ndvi, ndbi]);
};

var s2_idx = s2.map(addIndices);
// Compute annual median composites, then zonal stats per municipality
```

- Compute **annual** zonal stats per municipality: mean NDVI, mean NDBI, NDBI area above threshold (proxy for built-up extent).
- Save to `05_sentinel2/municipal_indices_annual.csv`

**Output columns:** `cod_mun, year, mean_ndvi, mean_ndbi, built_up_area_ha, swir_zinc_index`

---

## 6. Coca Cultivation Data

**What:** Municipal-level coca hectares, UNODC monitoring.

**Source:** UNODC Bolivia Coca Monitoring Surveys (annual).

**Instructions:**

- UNODC publishes annual reports with regional and sometimes sub-regional coca cultivation estimates: https://www.unodc.org/unodc/en/crop-monitoring/index.html
- Download all available annual Bolivia Coca Cultivation Survey PDFs (2003–2024).
- Extract from each report:
  - Total hectares by region (Yungas, Chapare, other)
  - If available at finer spatial resolution: hectares by province or municipality
  - Maps of coca cultivation density (georeferenced if possible)
- The UNODC typically doesn't publish municipal-level data publicly. Check if the underlying raster/vector data is available through the Bolivian government (CONALTID / DIGPROCOCA) or through data-sharing agreements.
- As fallback: digitize the density maps from the PDF reports using QGIS georeferencing.
- Also get ONDCP (White House) estimates for cross-validation — these are published annually and sometimes give different numbers.
- Save to `06_coca/coca_cultivation_annual.csv`

**Output columns:** `year, region, province, hectares_unodc, hectares_ondcp`

---

## 7. Census and Poverty Data

**What:** Municipality-level census indicators (2012, and 2024 when available), NBI, and SAE poverty maps.

**Source:** INE Bolivia + Werner's own SAE estimates.

**Instructions:**

### Census 2012

- INE Bolivia: https://www.ine.gob.bo/
- Download municipal-level tabulations from the 2012 Census:
  - Population, households
  - NBI (Necesidades Básicas Insatisfechas) — housing materials, overcrowding, water, sanitation, education
  - Economic activity by sector
  - Housing characteristics: roof material, wall material, floor material
- If microdata is available: download and compute custom indicators.
- Also check UDAPE (http://www.udape.gob.bo/) for consumption-based poverty maps.

### Census 2024

- Check INE for preliminary results. As of 2026, basic population counts should be available.
- Download whatever is published at the municipal level.

### SAE poverty maps

- Use Werner's own poverty map estimates (these are the oracle).
- Format: `cod_mun, predicted_poverty_rate, predicted_extreme_poverty_rate, se, ci_lower, ci_upper`
- Include the model specification used (which census variables enter the prediction).

### Household surveys (ECH)

- Download available rounds from INE for Chapare department/region identifiers.
- These will have small samples but useful for calibration.

- Save to `07_census/`

---

## 8. FELCN Interdiction Data

**What:** Lab destructions, cocaine seizures, precursor seizures — ideally georeferenced or at least at department/province level.

**Source:** FELCN annual reports, press releases, InSight Crime database.

**Instructions:**

- FELCN (Fuerza Especial de Lucha Contra el Narcotráfico) publishes annual statistics, usually via press conferences. Search for "FELCN informe anual" + year.
- Key variables needed per year (and per department/province if available):
  - Number of labs destroyed (distinguish paste labs vs. HCl mega-labs)
  - Cocaine base seized (tons)
  - Cocaine HCl seized (tons)
  - Precursor chemicals seized (tons)
  - Hectares eradicated
- InSight Crime (https://insightcrime.org) maintains a database of major seizures — useful for cross-validation.
- UNODC annual reports also contain FELCN seizure summaries.
- If individual seizure events are reported with locations in press releases, geocode them.
- Save to `08_felcn/felcn_annual.csv` and `08_felcn/felcn_events_geocoded.csv`

**Output columns (annual):** `year, department, province, labs_destroyed_paste, labs_destroyed_hcl, cocaine_base_tons, cocaine_hcl_tons, precursors_tons, hectares_eradicated`

**Output columns (events):** `date, lat, lon, department, province, municipality, event_type, quantity_kg, source_url`

---

## 9. Auxiliary Data

### 9a. Elevation (DEM)

- Source: SRTM 30m via GEE (`USGS/SRTMGL1_003`)
- Compute per municipality: mean elevation, mean slope, elevation range
- Needed for matching coca vs. non-coca municipalities

### 9b. Road network

- Source: OpenStreetMap via Geofabrik — download Bolivia extract from https://download.geofabrik.de/south-america/bolivia.html
- Compute per municipality: total road length (km), road density (km/km²)
- If possible, get OSM historical snapshots (via ohsome API: https://ohsome.org/) to track road network growth over time

### 9c. Precipitation and temperature

- Source: CHIRPS precipitation (GEE: `UCSB-CHG/CHIRPS/DAILY`) and ERA5 temperature (GEE: `ECMWF/ERA5_LAND/MONTHLY_AGGR`)
- Monthly municipal means
- Needed to control for agricultural burning seasonality and to distinguish fire-NO₂ from lab-NO₂

### 9d. Active fire data (FIRMS)

- Source: NASA FIRMS — https://firms.modaps.eosdis.nasa.gov/
- Download VIIRS and MODIS active fire detections for Bolivia, 2014–2025
- Format: CSV with lat, lon, date, confidence, FRP (fire radiative power)
- Spatially join to municipalities
- **Critical for the NO₂ identification:** fires explain seasonal NO₂. Residual NO₂ after controlling for fires = non-fire combustion (i.e., labs).
- Save to `09_auxiliary/firms_fires_bolivia.csv`

### 9e. Distance to borders

- Compute per municipality: distance to nearest point on the Brazilian border, Peruvian border, Paraguayan border
- Proxy for trafficking corridor proximity

### 9f. Population grid (WorldPop)

- Source: WorldPop — https://www.worldpop.org/ or GEE (`WorldPop/GP/100m/pop`)
- Annual population estimates at 100m resolution, 2000–2020
- Zonal stats per municipality for population density controls

- Save all auxiliary outputs to `09_auxiliary/`

---

## Processing Notes

1. **All zonal statistics** should be computed against the same municipality boundary file to ensure spatial consistency across datasets.

2. **Temporal alignment:** The final analysis panel should be municipality × year × month (or municipality × year × season for the seasonal decomposition). Align all datasets to this structure.

3. **CRS:** Standardize everything to EPSG:4326 for storage, but compute areas in UTM Zone 20S (EPSG:32720) which covers most of Bolivia.

4. **Google Earth Engine:** Most of the heavy lifting (VIIRS, TROPOMI, Sentinel-2, DEM, CHIRPS, WorldPop) can be done in a single GEE project. Use `geemap` (Python) or the JavaScript code editor. Batch export to Google Drive, then download.

5. **Final deliverable:** A single municipality-level panel CSV merging all sources:

```
municipal_panel.csv
───────────────────
cod_mun, mun_name, department, province,
year, month, season,
mean_radiance, sum_radiance,
mean_no2, wet_season_no2, dry_season_no2,
building_count, total_footprint_m2,
mean_ndvi, mean_ndbi, built_up_area_ha,
coca_hectares,
predicted_poverty_rate, nbi_poverty_rate,
labs_destroyed, cocaine_seized_kg,
fire_count, fire_frp_sum,
mean_elevation, mean_slope, road_density_km,
precip_mm, temp_c, pop_density,
dist_brazil_km, dist_peru_km
```

This panel is the input for analysis. Everything downstream — the calibration regression, the residual estimation, the seasonal decomposition, the figures — runs off this file.
