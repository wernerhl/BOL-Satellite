"""§5 — Sentinel-2 SR annual NDVI / NDBI / SWIR zonal stats per municipality.

For each year 2016..2025:
  - cloud-mask via QA60
  - annual median composite of B4, B8, B11, B12
  - compute NDVI, NDBI, and SWIR-zinc proxy (B11 / B12 ratio)
  - reduceRegions(municipios) for mean NDVI, mean NDBI,
    fraction of pixels with NDBI > 0 (built-up area proxy), mean SWIR ratio.

Exported to coca/05_sentinel2/municipal_indices_annual.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import init_ee, paths

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ee_helpers import export_table_to_gcs, municipios_fc


def _mask_qa60(img):
    import ee
    qa = img.select("QA60")
    cloud = (1 << 10)
    cirrus = (1 << 11)
    mask = qa.bitwiseAnd(cloud).eq(0).And(qa.bitwiseAnd(cirrus).eq(0))
    return img.updateMask(mask).divide(10000).copyProperties(img, ["system:time_start"])


def _annual_indices(year, p):
    import ee
    start = ee.Date.fromYMD(year, 1, 1)
    end = start.advance(1, "year")
    s2 = (
        ee.ImageCollection(p["collection"])
        .filterDate(start, end)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", p["cloud_pct_max"]))
        .map(_mask_qa60)
        .select(["B4", "B8", "B11", "B12"])
    )
    median = s2.median()
    ndvi = median.normalizedDifference(["B8", "B4"]).rename("ndvi")
    ndbi = median.normalizedDifference(["B11", "B8"]).rename("ndbi")
    swir = median.select("B11").divide(median.select("B12").add(1e-6)).rename("swir_ratio")
    builtup = ndbi.gt(0).rename("builtup")
    return (
        ee.Image.cat([ndvi, ndbi, swir, builtup])
        .set({"year": year, "system:time_start": start.millis()})
    )


def main() -> None:
    init_ee()
    import ee
    p = paths()["sentinel2"]
    fc = municipios_fc()

    years = list(range(int(p["start"][:4]), int(p["end"][:4]) + 1))
    imgs = [_annual_indices(y, p) for y in years]
    ic = ee.ImageCollection.fromImages(imgs)

    reducer = ee.Reducer.mean()

    def _rr(img):
        return img.reduceRegions(collection=fc, reducer=reducer, scale=20, tileScale=4) \
                  .map(lambda f: f.set({"year": img.get("year")}))

    # Don't .select(rename) on the export — when a region has no valid pixels in
    # a year, the reducer drops bands and the source-property count mismatches
    # the destination-name count, blowing up the entire job. Native band names
    # (ndvi/ndbi/swir_ratio/builtup) get renamed in build_panel.py.
    feats = ic.map(_rr).flatten()

    export_table_to_gcs(feats, "coca_sentinel2_annual", "05_sentinel2/municipal_indices_annual")


if __name__ == "__main__":
    main()
