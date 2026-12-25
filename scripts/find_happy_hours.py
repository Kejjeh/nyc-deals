"""Find happy hour candidates on restaurants' own websites. Free: no Google call (ADR 0004).

    python scripts/find_happy_hours.py --eats PATH --borough Bronx
    python scripts/find_happy_hours.py --eats PATH --borough Manhattan --near-lines 1,2,3,4,5,6 --stations PATH_OR_URL
    python scripts/find_happy_hours.py ... --limit 50 --out research/candidates/bronx.json

Reads NYC Eats' published restaurants (place_id, name, address, website), keeps those in the
borough (and, with --near-lines, within --meters of a station on those subway lines), and
fetches each restaurant's own homepage plus up to four same-site pages whose link looks like
a menu, drinks or happy hour page. It respects robots.txt, waits between requests to one
site, and writes every page that mentions "happy hour" with the text around it.

The output is CANDIDATES, never rows: someone reads each snippet, and only a happy hour with
days, times and at least one price on the restaurant's own page becomes a row in
data/happy_hours.json. Run it where restaurant sites can be reached (the owner's PC; the
cloud proxy blocks them). Station data: the MTA "Subway Stations" CSV on data.ny.gov
(columns Daytime Routes, GTFS Latitude, GTFS Longitude).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import io
import json
import math
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from deals.freshness import new_york_today  # noqa: E402
from deals.recheck import visible_text  # noqa: E402

STATIONS_URL = "https://data.ny.gov/api/views/39hk-dx4f/rows.csv?accessType=DOWNLOAD"
USER_AGENT = "nyc-deals-happy-hour-finder/1.0 (+https://github.com/Kejjeh/nyc-deals)"
LINK_WORDS = re.compile(r"happy|hour|menu|drink|bar|cocktail|special|aperitiv|apero", re.I)
MENTION = re.compile(r"happy[\s\-]*hour|aperitiv[oi] hour|ap[eé]ro hour|golden hour|oyster hour", re.I)
SKIP_EXT = re.compile(r"\.(jpe?g|png|gif|webp|svg|mp4|zip|docx?)(\?|$)", re.I)
TIMEOUT_S = 20


def meters(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def stations_on(csv_text: str, lines: set[str]) -> list[tuple[str, float, float, str]]:
    """(name, lat, lng, routes) for every station that a daytime train on `lines` stops at."""
    out = []
    for row in csv.DictReader(io.StringIO(csv_text)):
        routes = set((row.get("Daytime Routes") or "").split())
        if routes & lines:
            out.append((row.get("Stop Name") or "", float(row["GTFS Latitude"]), float(row["GTFS Longitude"]),
                        " ".join(sorted(routes))))
    return out


def nearest(lat, lng, stations) -> tuple[float, str] | None:
    if lat is None or lng is None or not stations:
        return None
    d, s = min((meters(lat, lng, s[1], s[2]), s) for s in stations)
    return d, f"{s[0]} ({s[3]})"


def snippets(text: str, width: int = 450, most: int = 4) -> list[str]:
    """The text around each happy hour mention, merged when they overlap."""
    spans = []
    for m in MENTION.finditer(text):
        a, b = max(0, m.start() - 120), min(len(text), m.end() + width)
        if spans and a <= spans[-1][1]:
            spans[-1] = (spans[-1][0], b)
        else:
            spans.append((a, b))
    return [text[a:b].strip() for a, b in spans[:most]]


def candidate_links(html: str, base: str, most: int = 4) -> list[str]:
    """Same-site links whose URL or text looks like a menu, drinks or happy hour page; happy hour first."""
    host = urllib.parse.urlparse(base).hostname
    found = []
    for href, label in re.findall(r'<a\b[^>]*href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', html, re.I | re.S):
        url = urllib.parse.urljoin(base, href.strip())
        u = urllib.parse.urlparse(url)
        label = re.sub(r"<[^>]+>", " ", label)
        if u.scheme not in ("http", "https") or SKIP_EXT.search(u.path):
            continue
        same = u.hostname == host or (u.hostname or "").endswith(".getbento.com") or u.path.lower().endswith(".pdf")
        if not same or not (LINK_WORDS.search(url) or LINK_WORDS.search(label)):
            continue
        score = 0 if MENTION.search(url + " " + label) or "happy" in url.lower() else 1
        found.append((score, url.split("#")[0]))
    seen, out = set(), []
    for _, url in sorted(found):
        if url not in seen and url.rstrip("/") != base.rstrip("/"):
            seen.add(url)
            out.append(url)
    return out[:most]


def _fetch(url: str) -> tuple[int | None, str, str, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/pdf,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as res:
            body = res.read(3_000_000)
            ctype = res.headers.get("Content-Type", "")
            return res.status, body.decode("utf-8", "replace") if "html" in ctype or not ctype else "", ctype, res.geturl()
    except urllib.error.HTTPError as e:
        return e.code, "", "", url
    except Exception as e:  # noqa: BLE001 - one bad site never stops the run
        return None, f"{type(e).__name__}: {e}", "", url


def _allowed(url: str) -> bool:
    u = urllib.parse.urlparse(url)
    rp = urllib.robotparser.RobotFileParser(f"{u.scheme}://{u.netloc}/robots.txt")
    try:
        rp.read()
    except Exception:  # noqa: BLE001 - no robots.txt reachable: allowed
        return True
    return rp.can_fetch(USER_AGENT, url)


def crawl(r: dict, pause: float = 1.0) -> dict:
    site = r["website"]
    if site.startswith("http://"):
        site = "https://" + site[len("http://"):]
    out = {"place_id": r["id"], "name": r["name"], "address": r.get("address"), "borough": r.get("borough"),
           "neighborhood": r.get("neighborhood"), "website": site, "near": r.get("_near"), "pages": [], "error": None}
    if not _allowed(site):
        out["error"] = "robots.txt disallows"
        return out
    status, html, ctype, final = _fetch(site)
    if not html:
        out["error"] = f"homepage HTTP {status} {html[:80] if status is None else ''}".strip()
        return out
    pages = [(final, html, ctype)]
    for link in candidate_links(html, final):
        time.sleep(pause)
        if not _allowed(link):
            continue
        st, h, ct, fin = _fetch(link)
        if "pdf" in ct.lower():
            out["pages"].append({"url": fin, "pdf": True, "snippets": []})  # read by hand
        elif h:
            pages.append((fin, h, ct))
    for url, h, _ in pages:
        found = snippets(visible_text(h))
        if found:
            out["pages"].append({"url": url, "pdf": False, "snippets": found})
    return out


def select(restaurants, borough, stations, max_m):
    keep = []
    for r in restaurants:
        if r.get("borough") != borough or not r.get("website") or not str(r.get("id", "")).startswith("ChIJ"):
            continue
        if stations is not None:
            near = nearest(r.get("lat"), r.get("lng"), stations)
            if near is None or near[0] > max_m:
                continue
            r = dict(r, _near=f"{near[1]}, {near[0]:.0f} m")
        keep.append(r)
    return keep


def _read(src: str) -> str:
    if src.startswith("https://"):
        req = urllib.request.Request(src, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as res:
            return res.read().decode("utf-8")
    return Path(src).read_text(encoding="utf-8")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--eats", required=True, help="NYC Eats docs/data/restaurants.json (path or https URL)")
    ap.add_argument("--borough", required=True, choices=["Bronx", "Manhattan", "Brooklyn", "Queens"])
    ap.add_argument("--near-lines", default="", help="e.g. 1,2,3,4,5,6: keep only places near these lines")
    ap.add_argument("--stations", default=STATIONS_URL)
    ap.add_argument("--meters", type=float, default=500)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)

    restaurants = json.loads(_read(args.eats))["restaurants"]
    stations = None
    if args.near_lines:
        stations = stations_on(_read(args.stations), set(args.near_lines.split(",")))
        print(f"{len(stations)} stations on {args.near_lines}")
    todo = select(restaurants, args.borough, stations, args.meters)
    if args.limit:
        todo = todo[: args.limit]
    print(f"{len(todo)} {args.borough} restaurants with a website to read")
    results = []
    with cf.ThreadPoolExecutor(args.workers) as pool:
        for i, res in enumerate(pool.map(crawl, todo), 1):
            results.append(res)
            if res["pages"]:
                print(f"  [{i}/{len(todo)}] {res['name']}: {sum(len(p['snippets']) for p in res['pages'])} mention(s)")
    hits = [r for r in results if r["pages"]]
    out = Path(args.out or f"research/candidates/{args.borough.lower()}-{new_york_today().isoformat()}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"_doc": "Happy hour CANDIDATES from scripts/find_happy_hours.py: text from each "
                               "restaurant's own pages. Not rows; read each before adding it to data/happy_hours.json.",
                               "made": new_york_today().isoformat(), "borough": args.borough, "near_lines": args.near_lines,
                               "read": len(results), "errors": sum(1 for r in results if r["error"]),
                               "candidates": hits}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(hits)} of {len(results)} sites mention a happy hour -> {out}")


if __name__ == "__main__":
    main(sys.argv[1:])
