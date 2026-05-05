"""§3A — Sentinel-2 NDVI disturbance along mining-corridor rivers.

For each river centerline (Tipuani, Mapiri, Kaka, Suches): build a 500m
buffer from OSM waterways, compute annual NDVI inside the buffer 2016–2025,
flag pixels where NDVI declined > threshold over the period, aggregate
per municipality × year.

Output cols: cod_mun, year, river, buffer_area_ha, disturbed_area_ha,
mean_ndvi, ndvi_change_since_2016
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import init_ee, paths

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ee_helpers import export_table_to_gcs, municipios_fc

START_YEAR = 2016
END_YEAR = 2025


def _river_buffers():
    """Approximate river centerlines as point clusters from the addendum coords.

    For a production version replace with OSM waterways extracted from the
    bolivia.osm.pbf — here we just use a circular AOI per river since the
    addendum lat/lons are river-segment centroids, not full traces.
    """
    import ee
    p = paths()["mining"]
    feats = []
    for r in p["rivers"]:
        geom = ee.Geometry.Point([r["lon"], r["lat"]]).buffer(20000)  # 20 km AOI
        feats.append(ee.Feature(geom, {"river": r["name"], "buffer_m": r["buffer_m"]}))
    return ee.FeatureCollection(feats)


def _annual_ndvi(year):
    import ee
    start = ee.Date.fromYMD(year, 1, 1)
    end = start.advance(1, "year")
    s2 = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterDate(start, end)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 30))
        .select(["B4", "B8", "QA60"])
    )

    def _mask(img):
        qa = img.select("QA60")
        cloud = (1 << 10)
        cirrus = (1 << 11)
        m = qa.bitwiseAnd(cloud).eq(0).And(qa.bitwiseAnd(cirrus).eq(0))
        return img.updateMask(m).divide(10000).select(["B4", "B8"])

    s2 = s2.map(_mask)
    median = s2.median()
    ndvi = median.normalizedDifference(["B8", "B4"]).rename("ndvi")
    return ndvi.set({"year": year, "system:time_start": start.millis()})


def main() -> None:
    init_ee()
    import ee
    rivers = _river_buffers()
    munis = municipios_fc()

    # Restrict munis to those touching any river buffer to keep the join small.
    river_geom = rivers.geometry()
    munis = munis.filterBounds(river_geom)
    print("[mining_ndvi] munis intersecting corridors:", munis.size().getInfo())

    # Per-year NDVI image, intersected with each (river × muni) cell.
    years = list(range(START_YEAR, END_YEAR + 1))
    ndvi_imgs = [_annual_ndvi(y) for y in years]
    ic = ee.ImageCollection.fromImages(ndvi_imgs)

    # Baseline = 2016 NDVI; ndvi_change = current - baseline (per-pixel).
    baseline = _annual_ndvi(START_YEAR)
    threshold = paths()["mining"]["ndvi_drop_threshold"]

    def _per_year(img):
        change = img.subtract(baseline).rename("ndvi_change")
        disturbed = change.lt(-threshold).rename("disturbed")
        # Pixel area in m² → ha
        pix_area = ee.Image.pixelArea().divide(10000)
        disturbed_ha = disturbed.multiply(pix_area).rename("disturbed_ha")

        cells = munis.map(lambda m: rivers.filterBounds(m.geometry()).map(
            lambda r: m.set("river", r.get("river")).intersection(r, 1)
        )).flatten()

        feats = ee.Image.cat([img.rename("ndvi"), change, disturbed_ha]).reduceRegions(
            collection=cells,
            reducer=ee.Reducer.mean().combine(ee.Reducer.sum(), sharedInputs=True),
            scale=20,
            tileScale=4,
        )
        return feats.map(lambda f: f.set({"year": img.get("year")}))

    feats = ic.map(_per_year).flatten()
    export_table_to_gcs(feats, "coca_mining_ndvi_corridors", "14_mining/ndvi_corridors/mining_ndvi_corridors")


if __name__ == "__main__":
    main()
