"""GEE helpers shared across fetch scripts."""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import abs_path, init_ee, paths


def municipios_fc():
    """Return Bolivia municipios as an EE FeatureCollection.

    Order of preference:
      1. EE_MUNICIPIOS_ASSET env var → ee.FeatureCollection(<asset>)
      2. local gpkg → inline upload via geemap.geopandas_to_ee  (≤10 MB only)
      3. FAO GAUL level-2 fallback (province granularity, smoke test only)
    """
    import ee
    asset = os.environ.get("EE_MUNICIPIOS_ASSET")
    if asset:
        fc = ee.FeatureCollection(asset)
        n = fc.size().getInfo()
        # Normalize field names (Shapefile-truncated dept→department).
        fc = fc.map(lambda f: f.set("department", f.get("dept")))
        print(f"[ee_helpers] using EE asset {asset} — {n} features")
        return fc

    p = paths()
    gpkg = abs_path(p["boundaries"]["municipios_gpkg"])
    if gpkg.exists():
        import geopandas as gpd
        import geemap
        gdf = gpd.read_file(gpkg, layer="municipios", engine="pyogrio").to_crs(4326)
        gdf = gdf[["cod_mun", "mun_name", "department", "geometry"]]
        # Simplify so the inline FC payload fits under EE's 10 MB request cap.
        # Tolerance ≈ 0.002° ≈ 200 m at this latitude — far below any sensor's
        # pixel size (S2 10 m, VIIRS 500 m, NO₂ 3.5 km).
        tolerance_deg = float(os.environ.get("MUNICIPIOS_SIMPLIFY_DEG", "0.002"))
        gdf["geometry"] = gdf.geometry.simplify(tolerance_deg, preserve_topology=True)
        fc = geemap.geopandas_to_ee(gdf)
        gj_size = sum(len(str(g.__geo_interface__)) for g in gdf.geometry)
        print(f"[ee_helpers] inlined {len(gdf)} municipios — simplify={tolerance_deg}°, geom payload≈{gj_size/1e6:.2f} MB")
        return fc

    print("[ee_helpers] WARN no local gpkg + no EE_MUNICIPIOS_ASSET — falling back to FAO GAUL level-2")
    return (
        ee.FeatureCollection("FAO/GAUL/2015/level2")
        .filter(ee.Filter.eq("ADM0_NAME", "Bolivia"))
        .map(lambda f: f.set("cod_mun", f.get("ADM2_CODE"), "mun_name", f.get("ADM2_NAME"), "department", f.get("ADM1_NAME")))
    )


def export_table_to_gcs(fc, description: str, file_prefix: str, selectors: list[str] | None = None):
    """Submit Export.table.toCloudStorage and return the task ID.

    `selectors` forces the output schema. Without it, EE infers columns from the
    first features it sees and silently drops any property that's null in those
    rows — a footgun when the band has masked pixels in early features.
    """
    import ee
    bucket = os.environ["GCS_BUCKET"]
    prefix = os.environ.get("GCS_PREFIX", "coca")
    kwargs = dict(
        collection=fc,
        description=description,
        bucket=bucket,
        fileNamePrefix=f"{prefix}/{file_prefix}",
        fileFormat="CSV",
    )
    if selectors:
        kwargs["selectors"] = selectors
    task = ee.batch.Export.table.toCloudStorage(**kwargs)
    task.start()
    print(f"[ee] queued '{description}' -> gs://{bucket}/{prefix}/{file_prefix}.csv  task_id={task.id}")
    return task.id


def reduce_image_collection_monthly(ic, fc, reducer, scale, band_alias: str):
    """For each image in ic, reduceRegions(fc) and tag with year/month.

    Returns a flat ee.FeatureCollection: one row per (image, region).
    """
    import ee

    def _reduce(img):
        date = ee.Date(img.get("system:time_start"))
        feats = img.reduceRegions(
            collection=fc, reducer=reducer, scale=scale, tileScale=4
        ).map(
            lambda f: f.set(
                {
                    "year": date.get("year"),
                    "month": date.get("month"),
                    "band": band_alias,
                }
            )
        )
        return feats

    return ic.map(_reduce).flatten()
