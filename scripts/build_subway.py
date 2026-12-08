"""Build docs/subway.json, the map's subway lines and stations, from the MTA's GTFS feed (free).

    python scripts/build_subway.py [--gtfs PATH_OR_URL]

Run it when the MTA changes service (a few times a year); the weekly job doesn't. Refuses a feed
with fewer than 20 routes or 400 stations.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deals.subway import GTFS_URL, build  # noqa: E402

OUT = ROOT / "docs" / "subway.json"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gtfs", default=GTFS_URL)
    args = ap.parse_args(argv)
    if args.gtfs.startswith("https://"):
        req = urllib.request.Request(args.gtfs, headers={"User-Agent": "nyc-deals-build/1.0"})
        with urllib.request.urlopen(req, timeout=120) as res:
            raw = res.read()
    else:
        raw = Path(args.gtfs).read_bytes()
    data = build(raw)
    # Compact: the page downloads it when the map first opens.
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{OUT.relative_to(ROOT)}: {len(data['routes'])} routes, {len(data['lines'])} lines, "
          f"{len(data['stations'])} stations, feed {data['feed_version']}, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
