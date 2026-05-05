# Data Acquisition Addendum: Bright Lights, Poor Census v2
## What the agent needs to collect beyond the existing municipal panel

The existing panel (344 municipalities × 12 years × 12 months) has: VIIRS monthly radiance,
TROPOMI monthly NO₂, Sentinel-2 indices, building footprints, elevation, slope, precipitation,
temperature, road density, border distances. The SAE/DRF estimates are also available.

This document lists ADDITIONAL data required for the v2 paper, organized by priority.

---

## PRIORITY 1: Required for core results (coca application)

### 1A. FIRMS Fire Detections

**What:** NASA FIRMS active fire detections (VIIRS and MODIS) for Bolivia
**Period:** 2014–2025
**Resolution:** Point-level (lat, lon, date, confidence, FRP)
**Source:** https://firms.modaps.eosdis.nasa.gov/download/
**Download:** Select Country = Bolivia, Satellite = VIIRS + MODIS, Format = CSV
**Processing:**
- Spatially join to municipality shapefile
- Compute per municipality-month: fire_count, total_FRP, mean_FRP
- Separate by season (wet/dry)
**Output:** `firms_fires_municipal.csv` with columns:
  `cod_mun, year, month, season, fire_count_viirs, fire_count_modis, total_frp, mean_frp`
**Purpose:** The seasonal NO₂ decomposition currently assumes dry=burning+labs, wet=labs.
FIRMS allows direct subtraction: NO₂_residual = NO₂_observed - f(fires). Cleaner lab signal.

### 1B. FELCN Interdiction Data

**What:** Lab destructions, seizures, eradication by department/province/municipality
**Period:** 2018–2025
**Source:** Multiple:
- FELCN annual reports (search "FELCN informe gestión" + year)
- UNODC Bolivia Coca Monitoring Reports (annual, contain FELCN seizure summaries)
- Press releases from Ministerio de Gobierno
- InSight Crime Bolivia coverage
**Variables needed:**
- Labs destroyed (paste vs. HCl), by department and municipality if available
- Cocaine base seized (tons), by department
- Cocaine HCl seized (tons), by department
- Precursor chemicals seized (tons)
- Hectares eradicated, by municipality
**Processing:** If locations are reported in press releases with place names, geocode them.
**Output:** Two files:
- `felcn_annual.csv`: `year, department, province, labs_paste, labs_hcl, cocaine_base_tons, cocaine_hcl_tons, precursors_tons, hectares_eradicated`
- `felcn_events.csv`: `date, lat, lon, municipality, event_type, quantity_kg, source_url`
**Purpose:** Primary validation. Correlation between posterior probability and lab count validates the method.

### 1C. Annual HCl Seizure Series

**What:** Total cocaine HCl seizures in Bolivia by year, 2018–2025
**Source:** UNODC World Drug Report, FELCN, or US INCSR Bolivia chapters
**Known values:** 2020 = 5.8 tons, 2023 = 21.3 tons
**Missing:** 2018, 2019, 2021, 2022, 2024, 2025
**Purpose:** Complete the time-series correlation with the wet-season NO₂ premium (Table in Section 4.3)

### 1D. DIGECO Coca Leaf Prices

**What:** Coca leaf wholesale prices (Bs per arroba or per pound)
**Markets:** Sacaba (Cochabamba), Villa Fátima (La Paz)
**Period:** Monthly, 2018–2025
**Source:** DIGECO (Dirección General de la Coca e Industrialización), or UNODC Bolivia reports
**Purpose:** Calibrate the farm income parameter in the welfare simulation.
  Farm income = yield per cato × price per unit × catos per household.

### 1E. Cato Registry

**What:** Number of registered coca growers (cato holders) by municipality
**Source:** Vice Ministry of Coca and Integral Development (Viceministerio de la Coca)
**Purpose:** The participation share (60% of HH) in the simulation is assumed. Registry data pins it down.

---

## PRIORITY 2: Required for chutos extension

### 2A. Daily TROPOMI NO₂ with Day-of-Week

**What:** Re-extract TROPOMI NO₂ from GEE at DAILY resolution
**The current panel has monthly aggregates. The weekly decomposition requires daily data.**
**Collection:** `COPERNICUS/S5P/OFFL/L3_NO2`
**Processing:**
- For each municipality-day: compute mean tropospheric NO₂ column density
- Quality filter: qa_value > 0.75
- Tag each observation with day of week (1=Monday...7=Sunday)
- Aggregate to municipality × year × day-of-week means
- Compute weekday mean (Mon-Fri) and weekend mean (Sat-Sun)
**Output:** `no2_daily_dow.csv` with columns:
  `cod_mun, year, dow, mean_no2, valid_pixel_count`
  AND
  `no2_weekly_decomp.csv` with columns:
  `cod_mun, year, weekday_no2, weekend_no2, weekly_excess`
**GEE code sketch:**
```javascript
var no2 = ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_NO2')
  .filterDate('2018-06-01', '2025-12-31')
  .filterBounds(bolivia)
  .filter(ee.Filter.gt('ALGORITHM_FLAGS', 0))
  .select('tropospheric_NO2_column_number_density');

// Add day of week as a property
var addDOW = function(img) {
  var date = ee.Date(img.get('system:time_start'));
  var dow = date.getRelative('day', 'week'); // 0=Sun, 1=Mon, ..., 6=Sat
  return img.set('dow', dow);
};

var no2_dow = no2.map(addDOW);

// Filter weekday (Mon-Fri = dow 1-5)
var weekday = no2_dow.filter(ee.Filter.rangeContains('dow', 1, 5));
var weekend = no2_dow.filter(ee.Filter.inList('dow', [0, 6]));

// Compute annual weekday/weekend means per municipality
// ... zonal statistics as in the original extraction
```
**Note:** This is a large extraction (~2,500 daily images × 344 municipalities).
Use batch export to Google Drive. May take several hours.

### 2B. Municipal Vehicle Registration (RUAT)

**What:** Number of registered vehicles by municipality, by vehicle type
**Types:** Motorcycles, automobiles, light trucks, heavy trucks, buses
**Period:** Most recent year available (2023 or 2024)
**Source:** ATT (Autoridad de Regulación y Fiscalización de Telecomunicaciones y Transportes)
  or INE transportation statistics
  or RUAT (Registro Único Automotor de Transporte) — may require a formal data request
**Alternative:** Department-level vehicle counts from INE's "Bolivia en Cifras" statistical yearbook
**Output:** `vehicle_registration.csv`:
  `cod_mun, year, motorcycles, automobiles, light_trucks, heavy_trucks, buses, total_vehicles`
**Purpose:** The weekday NO₂ excess should correlate with registered vehicles.
  The residual = chuto fleet. Vehicles per capita × excess ratio = chuto density.

### 2C. Chuto Fleet Estimates

**What:** Any existing estimate of the unregistered vehicle fleet
**Source:**
- Aduana Nacional press releases
- Vice Ministry of Transport reports
- Media: search "autos chutos Bolivia" + "cantidad" or "cifras"
- Congressional debates on chuto legalization (Ley de Regularización)
- Automotive dealers association (CADEA or CAEB)
**Variables:** National total estimate, departmental estimates if available
**Purpose:** Calibration/validation. If the satellite-implied chuto fleet matches existing estimates, validation. If different, that's a finding.

---

## PRIORITY 3: Required for mining extension

### 3A. Sentinel-2 Pixel-Level NDVI Along Mining Corridors

**What:** NDVI time series at 10m resolution along:
- Tipuani River (-15.5°, -68.1°)
- Mapiri River (-15.2°, -68.2°)
- Kaka/Guanay corridor (-15.5°, -68.1°)
- Suches River (Peru border, -14.8°, -69.2°)
**Period:** 2016–2025, annual composites
**Collection:** `COPERNICUS/S2_SR_HARMONIZED`, bands B4, B8 for NDVI
**Processing:**
- Define a 500m buffer around each river centerline (from OSM waterways)
- Compute NDVI for each pixel within the buffer, annually
- Flag pixels where NDVI declined > 0.2 over the period (deforestation/mining disturbance)
- Aggregate: area of disturbed pixels per municipality per year
**Output:** `mining_ndvi_corridors.csv`:
  `cod_mun, year, buffer_area_ha, disturbed_area_ha, mean_ndvi, ndvi_change`

### 3B. TROPOMI CO Product

**What:** Tropospheric CO column density from Sentinel-5P
**Collection:** `COPERNICUS/S5P/OFFL/L3_CO`
**Processing:** Monthly municipal means, same as NO₂ extraction
**Purpose:** The NO₂/CO ratio discriminates combustion types.
  High NO₂/low CO = diesel generators (labs).
  Low NO₂/high CO = mercury amalgamation (gold mining) or low-temp biomass.
  This ratio helps attribute the unmeasured economy to specific sectors.
**Output:** `co_monthly_municipal.csv`:
  `cod_mun, year, month, mean_co, valid_pixel_count`

### 3C. AJAM Mining Concessions

**What:** Georeferenced mining concession polygons
**Source:** AJAM (Autoridad Jurisdiccional Administrativa Minera)
  or GeoBolivia (https://geo.gob.bo/) → Minería
**Format:** Shapefile or GeoJSON
**Variables:** Concession name, holder, mineral type, status (active/expired/illegal)
**Purpose:** Overlay with NDVI disturbance. Mining disturbance INSIDE concessions = legal.
  Mining disturbance OUTSIDE concessions = illegal. The spatial mismatch = unmeasured mining.

### 3D. Gold Production Data

**What:** Gold production by cooperative or municipality
**Source:** Ministry of Mining (Ministerio de Minería y Metalurgia)
  or SENARECOM (Servicio Nacional de Registro y Comercialización de Minerales y Metales)
**Variables:** Ounces/grams produced, by cooperative and municipality
**Purpose:** Compare satellite-detected mining footprint with declared production.
  Large footprint + small declared production = illegal extraction.

---

## PRIORITY 4: Prior construction

### 4A. Colombia/Peru Coca Suitability Data

**What:** Georeferenced coca cultivation polygons
**Sources:**
- Colombia: SIMCI (Sistema Integrado de Monitoreo de Cultivos Ilícitos)
  https://www.unodc.org/unodc/en/crop-monitoring/index.html → Colombia
  Annual reports include GIS data or high-res density maps
- Peru: DEVIDA / CORAH monitoring
  https://www.unodc.org/unodc/en/crop-monitoring/index.html → Peru
**Resolution:** Ideally 1 ha or polygon-level. If only density maps (grid), digitize.
**Covariates needed at same resolution:** Elevation (SRTM), slope, temperature (ERA5),
  precipitation (CHIRPS), land cover (ESA WorldCover)
**Purpose:** Train a coca suitability model: P(coca | ecology) on Colombia+Peru.
  Apply out-of-sample to Bolivia as the ecological prior. The prior is external—
  zero Bolivian drug information used. Only the satellite data is Bolivian.

### 4B. News Corpus (La Linterna or equivalent)

**What:** Drug-related news articles geocoded to municipality level
**Period:** 2018–2025
**Sources for systematic scrape:**
- ANF (Agencia de Noticias Fides)
- ABI (Agencia Boliviana de Información)
- Los Tiempos (Cochabamba)
- El Deber (Santa Cruz)
- Página Siete (La Paz)
- Opinión (Cochabamba)
- La Razón (La Paz)
**Search terms:** "narcotráfico" OR "cocaína" OR "droga" OR "FELCN" OR "laboratorio"
  AND municipality name
**Processing:**
- For each article: date, source, headline, municipality mentioned
- Aggregate: count per municipality per year
- Apply smoothing: π_j ∝ (n_j + α) where α = 1 (Laplace)
**Output:** `news_prior.csv`:
  `cod_mun, mun_name, year, article_count, smoothed_prior`
**Alternative:** If La Linterna's archive (La Memoria) has already indexed and geocoded
  drug-related content, extract directly from there.

---

## Processing Notes

1. **All new data** should be merged to the existing municipal panel on `cod_mun` or
   `mun_name + department`. Verify municipality codes against the GADM shapefile.

2. **Daily TROPOMI (Priority 2A)** is the largest computational task. Estimate 6–12 hours
   of GEE processing. Use batch export to Drive.

3. **FELCN data (Priority 1B)** is the most important validation dataset. If municipal-level
   lab counts are not available, department-level is acceptable but weakens the validation.

4. **The ecological prior (Priority 4A)** requires ML training on Colombia/Peru data.
   Use a random forest with the ecology covariates. The model should output P(coca pixel)
   for each 1km² cell in Bolivia, then aggregate to municipality-level mean suitability.

5. **File structure:** Add new data to the existing project directory:
```
census_cannot_see/
├── ... (existing directories 01-09)
├── 10_firms_fires/
├── 11_felcn/
├── 12_digeco_prices/
├── 13_chutos/
│   ├── daily_no2/
│   └── vehicle_registration/
├── 14_mining/
│   ├── ndvi_corridors/
│   ├── co_product/
│   └── concessions/
├── 15_priors/
│   ├── ecological/
│   ├── news/
│   └── census_anomaly/
└── 16_validation/
    ├── unodc_production/
    └── seizure_series/
```
