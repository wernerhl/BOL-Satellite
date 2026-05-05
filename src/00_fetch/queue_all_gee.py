"""Queue every Earth Engine batch export in one shot.

Order: viirs → no2 → buildings → s2 → dem → chirps → era5 → worldpop.
Each submit is independent; EE accepts hundreds of queued tasks.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import init_ee  # warm GEE creds once

MODULES = [
    "fetch_viirs",
    "fetch_no2",
    "fetch_buildings",
    "fetch_sentinel2",
    "fetch_dem",
    "fetch_chirps",
    "fetch_era5",
    "fetch_worldpop",
]

V2_MODULES = [
    "fetch_no2_daily_dow",
    "fetch_co_monthly",
    "fetch_mining_ndvi",
]


def main() -> None:
    init_ee()
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    targets = MODULES + (V2_MODULES if "--v2" in sys.argv else [])
    if "--only-v2" in sys.argv:
        targets = V2_MODULES
    for name in targets:
        print(f"\n=== {name} ===")
        try:
            mod = importlib.import_module(name)
            mod.main()
        except Exception as e:
            print(f"[queue_all_gee] {name} FAILED: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
