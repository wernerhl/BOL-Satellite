# Geographic Reference: Coca Zones and Comparison Areas
## Appendix to Data Acquisition Instructions

---

## A. Bolivia National Bounding Box

```
North: -9.68
South: -22.90
West:  -69.64
East:  -57.45
```

EPSG:4326 (WGS84). For area computations use UTM Zone 20S (EPSG:32720).

---

## B. Coca Production Zones

### B1. Trópico de Cochabamba (Chapare)

The primary zone of interest. Six coca-growing municipalities in the tropical lowlands of Cochabamba department.

**Bounding box:**
```
North: -16.20
South: -17.30
West:  -66.00
East:  -64.70
```

**Municipalities (INE codes may vary — verify against the GADM/INE shapefile):**

| Municipality      | Approx. Center Lat | Approx. Center Lon | Province          | Notes                                    |
|-------------------|--------------------|--------------------|-------------------|------------------------------------------|
| Villa Tunari      | -16.917            | -65.367            | Chapare           | Political heart of cocalero movement     |
| Shinahota         | -16.967            | -65.233            | Tiraque           | Split from Villa Tunari in 2009          |
| Chimoré           | -16.983            | -65.150            | Carrasco          | FELCN operations hub, military base      |
| Puerto Villarroel | -16.850            | -64.783            | Carrasco          | River access, trafficking corridor       |
| Entre Ríos        | -17.117            | -64.200            | Carrasco          | Eastern frontier, newer coca expansion   |
| Colomi            | -17.333            | -65.867            | Chapare           | Transition zone, Yungas-Chapare corridor |

**Key towns within Villa Tunari municipality:**
- Villa Tunari town:     -16.917, -65.367
- Ivirgarzama:           -17.033, -64.967
- Eterazama:             -16.900, -65.267

**National Parks overlapping the zone (where illegal coca is expanding):**
- Carrasco National Park:  center approx. -17.400, -65.100
- Isiboro-Sécure (TIPNIS): center approx. -16.100, -65.700 (southern edge is the coca frontier)

### B2. Yungas de La Paz

Traditional coca zone, legal cultivation. Important as internal comparison — legal coca, different geography.

**Bounding box:**
```
North: -15.70
South: -16.80
West:  -68.30
East:  -67.00
```

**Key municipalities:**

| Municipality     | Approx. Center Lat | Approx. Center Lon | Province     | Notes                              |
|------------------|--------------------|--------------------|--------------|-------------------------------------|
| Coroico          | -16.183            | -68.017            | Nor Yungas   | Traditional coca, tourism           |
| Chulumani        | -16.400            | -67.533            | Sud Yungas   | Largest legal coca market area      |
| Irupana          | -16.483            | -67.433            | Sud Yungas   | Traditional coca                    |
| La Asunta        | -16.133            | -67.283            | Sud Yungas   | Expansion zone, partly illicit      |
| Caranavi         | -15.833            | -67.567            | Caranavi     | Coffee and coca transition zone     |
| Palos Blancos    | -15.583            | -67.117            | Sud Yungas   | Northern expansion frontier         |

### B3. Northern La Paz (Emerging coca zone)

Small but growing area, ~2% of national cultivation. Relevant for expansion dynamics.

**Bounding box:**
```
North: -14.50
South: -15.50
West:  -68.50
East:  -67.50
```

Key municipality: Apolo (-14.717, -68.417)

---

## C. Trafficking/Laundering Hub

### C1. Santa Cruz Department (Eastern Lowlands)

Not a coca growing zone but the logistics, refining, and money laundering center.

**Bounding box for Santa Cruz metro area:**
```
North: -17.60
South: -17.90
West:  -63.30
East:  -63.00
```

Santa Cruz de la Sierra city center: -17.783, -63.182

**Key trafficking corridor municipalities:**

| Municipality     | Approx. Center Lat | Approx. Center Lon | Notes                                    |
|------------------|--------------------|--------------------|------------------------------------------|
| Yapacaní         | -17.383            | -63.883            | Border Chapare-Santa Cruz, lab zone      |
| San Germán       | -17.200            | -63.800            | Near Amboró NP, lab detections           |
| Montero          | -17.333            | -63.250            | Logistics hub                            |
| Puerto Suárez    | -18.950            | -57.800            | Brazil border, PCC/CV corridor           |
| Puerto Quijarro  | -19.017            | -57.767            | Brazil border, export point              |
| San Matías       | -16.367            | -58.400            | Brazil border, airstrip zone             |

---

## D. Comparison Municipalities (Non-Coca)

The agent should extract satellite data for ALL 339 municipalities. But these specific
non-coca zones serve as intuitive benchmarks with similar geography/altitude/colonization
history. Verify that they have similar SAE-predicted poverty rates.

### D1. Tropical Colonization Zones (no coca, similar altitude/climate to Chapare)

| Municipality       | Approx. Center Lat | Approx. Center Lon | Department    | Notes                               |
|--------------------|--------------------|--------------------|---------------|--------------------------------------|
| San Julián         | -16.850            | -62.617            | Santa Cruz    | Colonization settlement, soy/cattle  |
| Cuatro Cañadas     | -17.083            | -62.183            | Santa Cruz    | Colonization, similar poverty levels |
| San Pedro          | -16.333            | -64.100            | Santa Cruz    | Tropical agriculture                 |
| Rurrenabaque       | -14.433            | -67.533            | Beni          | Tropical lowlands, tourism           |
| San Borja          | -14.850            | -66.750            | Beni          | Cattle ranching, tropical            |
| Riberalta          | -11.000            | -66.067            | Beni          | Brazil nut economy, border           |
| Guanay             | -15.483            | -68.133            | La Paz        | Gold mining, tropical transition     |

### D2. Highland Rural Zones (control for general rural poverty)

| Municipality     | Approx. Center Lat | Approx. Center Lon | Department    | Notes                        |
|------------------|--------------------|--------------------|---------------|------------------------------|
| Tapacarí         | -17.583            | -66.550            | Cochabamba    | Highland, high poverty, no coca |
| Independencia    | -17.100            | -66.817            | Cochabamba    | Highland, agriculture          |
| Bolívar          | -17.950            | -66.033            | Cochabamba    | Very high poverty, no coca     |
| Arque            | -17.850            | -66.317            | Cochabamba    | Same department, no coca       |
| Pocoata          | -18.483            | -65.817            | Potosí        | Highland, mining, extreme poverty |

---

## E. Key Infrastructure Points (for case-study satellite inspection)

### E1. Legal Coca Markets

| Name              | Lat      | Lon      | Notes                           |
|-------------------|----------|----------|---------------------------------|
| Villa Fátima market, La Paz  | -16.483 | -68.117 | Primary legal coca wholesale    |
| Sacaba market, Cochabamba    | -17.400 | -66.017 | Secondary legal coca wholesale  |

### E2. Known Airstrip Zones (from press reports)

| Area                    | Approx. Lat | Approx. Lon | Notes                               |
|-------------------------|-------------|-------------|--------------------------------------|
| Monteverde TCO          | -16.100     | -64.900     | Indigenous reserve, multiple strips  |
| Bulo Bulo area          | -17.050     | -64.950     | Near Chapare-Santa Cruz corridor     |
| San Matías border zone  | -16.400     | -58.400     | Brazil border, Cessna landings       |

### E3. National Parks with Reported Lab Activity

| Park                | Approx. Center Lat | Approx. Center Lon | Notes                      |
|---------------------|--------------------|--------------------|----------------------------|
| Carrasco NP         | -17.400            | -65.100            | 90% of labs per FELCN      |
| Amboró NP           | -17.800            | -64.000            | Santa Cruz side processing |
| Isiboro-Sécure (TIPNIS) | -16.100        | -65.700            | Southern coca frontier     |

---

## F. GEE Geometry Definition

For the agent, here is a ready-to-use GEE JavaScript geometry for the Chapare region:

```javascript
// Chapare bounding box
var chapare = ee.Geometry.Rectangle([-66.0, -17.3, -64.7, -16.2]);

// Yungas bounding box
var yungas = ee.Geometry.Rectangle([-68.3, -16.8, -67.0, -15.7]);

// Bolivia national
var bolivia = ee.Geometry.Rectangle([-69.64, -22.90, -57.45, -9.68]);

// Or better: use the GADM boundary
var bolivia_adm = ee.FeatureCollection('FAO/GAUL/2015/level0')
  .filter(ee.Filter.eq('ADM0_NAME', 'Bolivia'));

// Municipality level (GADM level 3)
var bolivia_mun = ee.FeatureCollection('FAO/GAUL/2015/level2')
  .filter(ee.Filter.eq('ADM0_NAME', 'Bolivia'));
// NOTE: GADM in GEE may use level2 for municipalities — verify.
// If not available, upload the GADM gpkg as a GEE asset.
```

---

## G. INE Municipality Codes (Trópico de Cochabamba)

The agent should verify these against the downloaded shapefile. These are approximate
INE codes for the six coca municipalities:

```
Villa Tunari:       30601 (verify)
Shinahota:          30602 (created 2009, verify)
Chimoré:            31101 (verify)
Puerto Villarroel:  31102 (verify)
Entre Ríos:         31103 (verify)
Colomi:             30401 (verify)
```

The codes follow the pattern: DDPPSS where DD=department (03=Cochabamba),
PP=province, SS=section. These MUST be verified against the official INE
shapefile or codebook, as they change with administrative reorganizations.

---

## H. Temporal Windows

| Period           | Use                                                        |
|------------------|------------------------------------------------------------|
| 2012             | Census baseline year                                       |
| 2014–2017        | Pre-TROPOMI, VIIRS nightlights + buildings only            |
| 2018–2019        | TROPOMI comes online June 2018, pre-COVID baseline         |
| 2020             | COVID shock (natural experiment: reduced trafficking?)      |
| 2021–2023        | Coca/cocaine boom period, Bolivia still nominally stable    |
| 2024             | New census, coca at 34,000 ha, economic crisis begins      |
| 2025–2026        | Recession, dollar crisis — coca as buffer hypothesis        |
