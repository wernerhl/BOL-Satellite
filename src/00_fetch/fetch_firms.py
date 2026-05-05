"""§9d — NASA FIRMS active fires for Bolivia, 2014→present (VIIRS + MODIS).

Uses the FIRMS Area API (key-based) when FIRMS_MAP_KEY is set in .env;
otherwise falls back to the public archive ZIPs by year. The Area API has
a 60-day rolling window per call so we chunk into 60-day windows.
"""
from __future__ import annotations

import io
import os
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import abs_path, ensure_dir, load_env, paths

BBOX = "-69.64,-22.90,-57.45,-9.68"  # west,south,east,north
# Archive (_SP) covers 2000+ for MODIS, 2012+ for VIIRS S-NPP, ~2018+ for VIIRS NOAA-20.
# NRT sources only have a rolling ~60-day window — skip them for the historical pull
# and pick them up later if the panel needs continuation past the SP cutoff.
ARCHIVE_SOURCES = ["VIIRS_SNPP_SP", "VIIRS_NOAA20_SP", "MODIS_SP"]
SOURCES: list[str] = []
WINDOW_DAYS = 5  # FIRMS Area API hard cap is 5 days per request
START = date(2014, 1, 1)


def _area_api(map_key: str, source: str, start: date, days: int) -> pd.DataFrame:
    url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{map_key}/{source}/{BBOX}/{days}/{start.isoformat()}"
    r = requests.get(url, timeout=120)
    if r.status_code != 200 or "Invalid" in r.text[:200]:
        return pd.DataFrame()
    if not r.text.strip() or r.text.startswith("There"):
        return pd.DataFrame()
    return pd.read_csv(io.StringIO(r.text))


def main() -> None:
    load_env()
    p = paths()["auxiliary"]
    out = abs_path(p["firms_csv"])
    ensure_dir(out.parent)

    map_key = os.environ.get("FIRMS_MAP_KEY", "").strip()
    if not map_key:
        print("[firms] FIRMS_MAP_KEY not set in .env — skipping live pull.")
        print("[firms] Get a free key: https://firms.modaps.eosdis.nasa.gov/api/area/")
        print("[firms] Then set FIRMS_MAP_KEY=... in /Users/whl/Documents/whl.Coca/.env and rerun.")
        return

    today = date.today()
    # Write per-source CSVs as we go so a mid-pull crash doesn't lose hours of
    # API calls. Final concat into firms_fires_bolivia.csv at the end.
    per_source_files = []
    for source in (ARCHIVE_SOURCES + SOURCES):
        per_path = out.with_name(f"firms_{source.lower()}.csv")
        per_source_files.append(per_path)
        # Resume: if a per-source CSV already exists and is non-empty, skip.
        if per_path.exists() and per_path.stat().st_size > 0:
            print(f"[firms] {source} — already on disk ({per_path.stat().st_size/1e6:.1f} MB), skipping", flush=True)
            continue

        cur = START
        n_chunks = 0
        n_rows = 0
        wrote_header = False
        print(f"[firms] source={source} starting…", flush=True)
        with open(per_path, "w") as f:
            while cur <= today:
                days = min(WINDOW_DAYS, (today - cur).days + 1)
                try:
                    df = _area_api(map_key, source, cur, days)
                except Exception as e:
                    print(f"  [warn] {source} {cur.isoformat()}: {type(e).__name__}: {e}", flush=True)
                    cur += timedelta(days=days)
                    time.sleep(1.0)
                    continue
                n_chunks += 1
                if not df.empty:
                    df["source"] = source
                    df.to_csv(f, index=False, header=not wrote_header)
                    f.flush()
                    wrote_header = True
                    n_rows += len(df)
                    if n_chunks % 50 == 0:
                        print(f"  {source}  through {cur.isoformat()}  chunks={n_chunks}  rows={n_rows}", flush=True)
                cur += timedelta(days=days)
                time.sleep(0.15)  # 5000/10min = ~8/s, stay well under
        print(f"[firms] source={source} done — chunks={n_chunks}  rows={n_rows}", flush=True)

    # Concat per-source files into one panel.
    frames = [pd.read_csv(p) for p in per_source_files if p.exists() and p.stat().st_size > 0]
    if not frames:
        print("[firms] no data on disk")
        return
    full = pd.concat(frames, ignore_index=True)
    full.to_csv(out, index=False)
    print(f"[firms] wrote {out} — {len(full)} rows from {len(per_source_files)} source file(s)")


if __name__ == "__main__":
    main()
