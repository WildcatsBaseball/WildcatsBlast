#!/usr/bin/env python3
"""Download the published Google Sheet of batted balls (date, player, exit velocity, distance)
to data/batted_balls.csv, so the build can add Max EV / Max Distance columns.

The sheet URL lives in config/settings.json -> batted_balls.url (a "File > Share > Publish to web"
CSV link, so no keys or passwords are involved). If the download fails, the last saved copy is kept
and the build still runs. Standard library only.
"""
from __future__ import annotations

import csv
import io
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config" / "settings.json").read_text(encoding="utf-8")).get("batted_balls", {})
OUT = ROOT / "data" / "batted_balls.csv"


def main() -> int:
    url = CFG.get("url")
    if not url:
        print("No batted_balls.url configured; skipping.")
        return 0
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (sheet-fetch)"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type", "")
    except Exception as exc:
        print(f"::warning::Could not download the batted-ball sheet ({exc}); keeping the last saved copy.")
        return 0
    text = raw.decode("utf-8-sig", errors="replace")
    if "text/html" in ctype or text.lstrip().lower().startswith("<!doctype html"):
        print("::warning::The batted-ball sheet link returned a web page, not CSV. Is it still "
              "published to the web as CSV? Keeping the last saved copy.")
        return 0
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        print("::warning::The batted-ball sheet is empty; keeping the last saved copy.")
        return 0
    # Only replace the saved copy if this is really the batted-ball tab (has date, player and EV/distance).
    norm = lambda h: " ".join("".join(ch if ch.isalnum() else " " for ch in (h or "").lower()).split())
    header = {norm(h) for h in rows[0]}
    cols = CFG.get("columns", {})
    has = lambda key: any(norm(a) in header for a in cols.get(key, []))
    if not (has("date") and (has("player") or (has("first_name") and has("last_name")))
            and (has("exit_velo") or has("distance"))):
        print(f"::error::The published sheet link returned a tab with columns {rows[0]}, not the batted-ball "
              "data (Date / Name / EV / Distance). In Google Sheets use File > Share > Publish to web and "
              "publish the batted-ball tab as CSV. Keeping the last saved copy.")
        return 1
    OUT.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
    data_rows = [r for r in rows[1:] if any(c.strip() for c in r)]
    print(f"Batted-ball sheet: {len(data_rows)} rows. Header: {rows[0]}")
    for r in data_rows[:3]:
        print(f"  sample row: {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
