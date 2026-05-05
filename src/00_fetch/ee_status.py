"""List active / recent Earth Engine batch tasks for this project."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _common import init_ee


def main() -> None:
    init_ee()
    import ee
    tasks = ee.batch.Task.list()
    if not tasks:
        print("[ee] no tasks")
        return
    print(f"{'state':12s} {'description':36s} {'id':28s} updated")
    for t in tasks[:40]:
        s = t.status()
        ts = s.get("update_timestamp_ms", 0)
        from datetime import datetime
        when = datetime.fromtimestamp(ts/1000).isoformat(timespec="seconds") if ts else ""
        print(f"{s.get('state','?'):12s} {s.get('description','')[:36]:36s} {s.get('id','')[:28]:28s} {when}")


if __name__ == "__main__":
    main()
