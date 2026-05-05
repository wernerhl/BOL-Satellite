"""Collapse the daily-by-DOW NO₂ panel into per-muni-year weekday/weekend means.

Input: 13_chutos/daily_no2/no2_daily_dow.csv
  cod_mun, mun_name, department, year, dow (0=Sun..6=Sat), mean (NO₂), count, n_obs

Outputs: per-muni × year
  weekday_no2 (mean of dow 1..5, weighted by count)
  weekend_no2 (mean of dow 0,6,    weighted by count)
  weekly_excess = weekday_no2 - weekend_no2

Saved to 13_chutos/daily_no2/no2_weekly_decomp.csv per the addendum schema.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import abs_path, paths


def main() -> None:
    p = paths()["chutos"]
    src = abs_path(p["daily_no2_csv"])
    out = abs_path(p["weekly_decomp_csv"])

    df = pd.read_csv(src, usecols=["cod_mun", "mun_name", "department", "year", "dow", "mean", "count"])
    print(f"[no2-dow] {len(df):,} rows in {src.name}")

    df["is_weekday"] = df["dow"].between(1, 5)
    df["weighted"] = df["mean"] * df["count"]

    grp = df.groupby(["cod_mun", "mun_name", "department", "year", "is_weekday"], dropna=False).agg(
        weighted_sum=("weighted", "sum"),
        count_sum=("count", "sum"),
    ).reset_index()
    grp["wmean"] = grp["weighted_sum"] / grp["count_sum"].replace(0, pd.NA)

    pivoted = grp.pivot_table(
        index=["cod_mun", "mun_name", "department", "year"],
        columns="is_weekday",
        values="wmean",
    ).reset_index()
    pivoted.columns = list(pivoted.columns[:4]) + ["weekend_no2", "weekday_no2"]
    pivoted["weekly_excess"] = pivoted["weekday_no2"] - pivoted["weekend_no2"]

    out.parent.mkdir(parents=True, exist_ok=True)
    pivoted.to_csv(out, index=False)
    print(f"[no2-dow] wrote {out} — {len(pivoted):,} muni-year rows")
    print(pivoted.head().to_string())


if __name__ == "__main__":
    main()
