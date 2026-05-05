"""§4 — Google Open Buildings v3 zonal counts per municipality.

Filters to confidence >= 0.7, intersects with municipios polygons, exports
  cod_mun, mun_name, department, vintage_year, building_count,
  total_footprint_m2, mean_building_area_m2
to coca/04_buildings/municipal_buildings.csv.

The Open Buildings v3 collection is a single snapshot; we tag vintage_year
as 2023 (latest publication). For temporal change, complement with §5
Sentinel-2 NDBI built-up-area trends.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import init_ee, paths

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ee_helpers import export_table_to_gcs, municipios_fc

VINTAGE_YEAR = 2023
CONFIDENCE_MIN = 0.7


def main() -> None:
    init_ee()
    import ee

    p = paths()["buildings"]
    fc = municipios_fc()

    buildings = (
        ee.FeatureCollection(p["open_buildings_collection"])
        .filter(ee.Filter.gte("confidence", p["confidence_min"]))
    )

    def _per_muni(muni):
        sub = buildings.filterBounds(muni.geometry())
        areas = sub.aggregate_array("area_in_meters")
        n = sub.size()
        total = areas.reduce(ee.Reducer.sum())
        mean = ee.Algorithms.If(n.gt(0), ee.Number(total).divide(n), 0)
        return muni.set({
            "vintage_year": VINTAGE_YEAR,
            "building_count": n,
            "total_footprint_m2": total,
            "mean_building_area_m2": mean,
        })

    feats = fc.map(_per_muni).select(
        ["cod_mun", "mun_name", "department", "vintage_year",
         "building_count", "total_footprint_m2", "mean_building_area_m2"],
        retainGeometry=False,
    )

    export_table_to_gcs(feats, "coca_open_buildings_v3", "04_buildings/municipal_buildings")


if __name__ == "__main__":
    main()
