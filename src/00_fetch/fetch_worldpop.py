"""§9f — WorldPop 100m population grid → annual municipal totals + density."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import init_ee, paths

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _ee_helpers import export_table_to_gcs, municipios_fc

START_YEAR = 2014
END_YEAR = 2020  # WorldPop GP/100m/pop coverage stops at 2020 in GEE


def main() -> None:
    init_ee()
    import ee
    p = paths()["auxiliary"]
    fc = municipios_fc()

    pop = (
        ee.ImageCollection(p["worldpop_collection"])
        .filter(ee.Filter.eq("country", "BOL"))
        .filter(ee.Filter.calendarRange(START_YEAR, END_YEAR, "year"))
    )

    def _rr(img):
        y = ee.Date(img.get("system:time_start")).get("year")
        return img.rename("population").reduceRegions(
            collection=fc, reducer=ee.Reducer.sum(), scale=100, tileScale=4
        ).map(lambda f: f.set({"year": y}))

    feats = pop.map(_rr).flatten().select(
        ["cod_mun", "mun_name", "department", "year", "sum"],
        ["cod_mun", "mun_name", "department", "year", "population_total"],
        retainGeometry=False,
    )
    export_table_to_gcs(feats, "coca_worldpop_annual", "09_auxiliary/municipal_worldpop_annual")


if __name__ == "__main__":
    main()
