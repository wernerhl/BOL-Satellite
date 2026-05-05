"""§9e — distance from each municipality centroid to BR / PE / PY borders.

Pulls neighbour countries from GADM level 0 via Natural Earth (already on
disk if §1 ran), or falls back to GEE FAO/GAUL. Computes distance in
EPSG:32720 (UTM 20S, meters).
"""
from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import abs_path, ensure_dir, paths

NE_LOWRES = "https://naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_0_countries.zip"
NEIGHBOURS = ["Brazil", "Peru", "Paraguay", "Argentina", "Chile"]


def _load_neighbours(cache: Path) -> gpd.GeoDataFrame:
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        with requests.get(NE_LOWRES, stream=True, timeout=120) as r:
            r.raise_for_status()
            cache.write_bytes(r.content)
    countries = gpd.read_file(f"zip://{cache}")
    name_col = "ADMIN" if "ADMIN" in countries.columns else "NAME"
    return countries[countries[name_col].isin(NEIGHBOURS)][[name_col, "geometry"]].rename(columns={name_col: "country"})


def main() -> None:
    p = paths()
    munis = gpd.read_file(abs_path(p["boundaries"]["municipios_gpkg"]), layer="municipios").to_crs(p["crs"]["area"])
    print(f"[borders] loaded {len(munis)} municipios")

    cache = ensure_dir(Path(p["auxiliary"]["dir"])) / "ne_110m_admin_0_countries.zip"
    neigh = _load_neighbours(cache).to_crs(p["crs"]["area"])
    print(f"[borders] neighbour countries: {sorted(neigh['country'].unique())}")

    centroids = munis.geometry.centroid

    rows = []
    for _, muni in munis.iterrows():
        c = muni.geometry.centroid
        rec = {
            "cod_mun": muni["cod_mun"],
            "mun_name": muni["mun_name"],
            "department": muni["department"],
        }
        for _, row in neigh.iterrows():
            rec[f"dist_{row['country'].lower()}_km"] = c.distance(row.geometry) / 1000.0
        rows.append(rec)

    df = pd.DataFrame(rows)
    out = abs_path(p["auxiliary"]["borders_csv"])
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"[borders] wrote {out} — {len(df)} rows")


if __name__ == "__main__":
    main()
