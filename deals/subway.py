"""Subway lines and stations for the page's map, from the MTA's public GTFS feed (free, no key).

Only daytime weekday service counts: a route is drawn along the shapes its weekday trips leaving
between 07:00 and 20:00 use, and a station lists the routes whose daytime weekday trips stop there.
So the late-night 2 along the 1's local tracks doesn't make every 1 station a 2 station.
"""
from __future__ import annotations

import csv
import io
import zipfile
from collections import Counter, defaultdict

GTFS_URL = "https://rrgtfsfeeds.s3.amazonaws.com/gtfs_subway.zip"
DAY_START, DAY_END = "07:00:00", "20:00:00"
MIN_TRIPS = 5          # a shape used by fewer daytime trips is a short turn or a reroute: left off
TOLERANCE = 0.00006    # degrees (~6 m): Douglas-Peucker simplification of each line


def _rows(z: zipfile.ZipFile, name: str):
    with z.open(name) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))


def simplify(points: list[tuple[float, float]], tol: float = TOLERANCE) -> list[tuple[float, float]]:
    """Douglas-Peucker on (lat, lng) pairs; keeps both ends. Iterative, so long lines can't recurse deep."""
    if len(points) < 3:
        return list(points)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (y1, x1), (y2, x2) = points[a], points[b]
        dx, dy = x2 - x1, y2 - y1
        norm = (dx * dx + dy * dy) ** 0.5
        best, at = 0.0, None
        for i in range(a + 1, b):
            y, x = points[i]
            d = abs(dy * (x - x1) - dx * (y - y1)) / norm if norm else ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
            if d > best:
                best, at = d, i
        if at is not None and best > tol:
            keep[at] = True
            stack += [(a, at), (at, b)]
    return [p for p, k in zip(points, keep) if k]


def build(gtfs: bytes) -> dict:
    """The map's subway layer: {routes, lines, stations, feed}. Raises if the feed looks broken."""
    z = zipfile.ZipFile(io.BytesIO(gtfs))
    routes = {r["route_id"]: {"name": r["route_short_name"], "color": "#" + (r["route_color"] or "808183").upper(),
                              "text": "#" + (r["route_text_color"] or "FFFFFF").upper()}
              for r in _rows(z, "routes.txt")}
    # The 6X, 7X and FX are the 6, 7 and F running express: one route on the map.
    canon = {rid: rid[:-1] if rid.endswith("X") and rid[:-1] in routes else rid for rid in routes}
    weekday = {c["service_id"] for c in _rows(z, "calendar.txt") if c["monday"] == "1" and c["friday"] == "1"}
    trips = {t["trip_id"]: t for t in _rows(z, "trips.txt") if t["service_id"] in weekday}

    first: dict[str, str] = {}
    stops_by_trip: dict[str, list[str]] = defaultdict(list)
    for st in _rows(z, "stop_times.txt"):
        tid = st["trip_id"]
        if tid not in trips:
            continue
        if st["stop_sequence"] == "1" or tid not in first:
            first.setdefault(tid, st["departure_time"])
        stops_by_trip[tid].append(st["stop_id"])
    daytime = {tid for tid, t in first.items() if DAY_START <= t.zfill(8) < DAY_END}

    shape_trips: Counter = Counter()
    shape_route: dict[str, str] = {}
    station_routes: dict[str, set] = defaultdict(set)
    stops = {s["stop_id"]: s for s in _rows(z, "stops.txt")}
    for tid in daytime:
        t = trips[tid]
        if t["direction_id"] == "0" and t["shape_id"]:
            shape_trips[t["shape_id"]] += 1
            shape_route[t["shape_id"]] = canon.get(t["route_id"], t["route_id"])
        for sid in stops_by_trip[tid]:
            s = stops.get(sid)
            if s:
                station_routes[s["parent_station"] or sid].add(canon.get(t["route_id"], t["route_id"]))

    wanted = {s for s, n in shape_trips.items() if n >= MIN_TRIPS}
    pts: dict[str, list] = defaultdict(list)
    for p in _rows(z, "shapes.txt"):
        if p["shape_id"] in wanted:
            pts[p["shape_id"]].append((int(p["shape_pt_sequence"]), float(p["shape_pt_lat"]), float(p["shape_pt_lon"])))
    lines = []
    for sid in sorted(wanted):
        seq = [(lat, lng) for _, lat, lng in sorted(pts[sid])]
        if len(seq) >= 2:
            lines.append({"route": shape_route[sid],
                          "path": [[round(a, 5), round(b, 5)] for a, b in simplify(seq)]})

    order = {rid: i for i, rid in enumerate(routes)}
    stations = []
    for sid, rs in station_routes.items():
        s = stops[sid]
        stations.append({"name": s["stop_name"], "lat": round(float(s["stop_lat"]), 5), "lng": round(float(s["stop_lon"]), 5),
                         "routes": sorted(rs, key=lambda r: order.get(r, 99))})
    stations.sort(key=lambda s: (s["name"], s["lat"]))

    used = {line["route"] for line in lines} | {r for s in stations for r in s["routes"]}
    feed = next(_rows(z, "feed_info.txt"), {}) if "feed_info.txt" in z.namelist() else {}
    out = {"source": GTFS_URL, "feed_version": feed.get("feed_version") or feed.get("feed_start_date"),
           "routes": {r: routes[r] for r in routes if r in used}, "lines": lines, "stations": stations}
    _check(out)
    return out


def _check(out: dict) -> None:
    if len(out["routes"]) < 20 or len(out["stations"]) < 400:
        raise SystemExit(f"subway feed looks broken: {len(out['routes'])} routes, {len(out['stations'])} stations")
