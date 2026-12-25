"""Build docs/data.json (the site) and data/recheck_list.md from the committed data.

    python scripts/build.py [--today YYYY-MM-DD] [--local DIR]

Also writes docs/links.json, the place_id index the other sites read (deals/links.py).
Reads data/set_menus.json, data/happy_hours.json and data/checks.json, plus what the owner's other
sites publish: the Rankings (deals/family.py) and the running Restaurant Week season, if any.
--local reads those from repo-named checkouts in DIR (DIR/omakase/docs/...) instead of the web.
Free: no billed call. Prints what was left out and why.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from deals import store  # noqa: E402
from deals.family import BASE, load_rankings  # noqa: E402
from deals.freshness import new_york_today  # noqa: E402
from deals.restaurant_week import set_menus_from_season  # noqa: E402
from deals.links import build_links  # noqa: E402
from deals.site import build_site, recheck_list_markdown  # noqa: E402


def _read(source: str):
    if source.startswith("https://"):
        req = urllib.request.Request(source, headers={"User-Agent": "nyc-deals-build/1.0"})
        with urllib.request.urlopen(req, timeout=60) as res:
            return json.load(res)
    return store.read_json(Path(source))


def published(path: str, local: Path | None) -> str:
    """Where one of the sites' published files is: `<repo>/<path under docs/>`, on the web or in a checkout."""
    if local is None:
        return f"{BASE}/{path}"
    repo, rest = path.split("/", 1)
    return str(local / repo / "docs" / rest)


def restaurant_week(index_source: str, today: date):
    """Set Menus from the season running today, or none. A failed fetch raises."""
    index = _read(index_source)
    running = [s for s in index["seasons"] if date.fromisoformat(s["start"]) <= today <= date.fromisoformat(s["end"])]
    if not running:
        return [], {"no Restaurant Week season running": 1}
    if len(running) > 1:
        raise SystemExit(f"{len(running)} Restaurant Week seasons overlap {today}: {[s['code'] for s in running]}")
    base = index_source.rsplit("/", 1)[0]
    file = f"{base}/{running[0]['file']}" if index_source.startswith("https://") else str(Path(index_source).parent / running[0]["file"])
    return set_menus_from_season(_read(file), today)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--today", type=date.fromisoformat, default=new_york_today())
    ap.add_argument("--local", type=Path, metavar="DIR", help="read the other sites from checkouts in DIR")
    ap.add_argument("--allow-shrink", action="store_true", help="accept a source that lost over 20%% of its places")
    ap.add_argument("--no-restaurant-week", action="store_true")
    args = ap.parse_args(argv)

    menus, hours = store.load_research()
    rw, rw_skipped = ([], {"skipped (--no-restaurant-week)": 1}) if args.no_restaurant_week \
        else restaurant_week(published("nyc-restaurants/data/seasons.json", args.local), args.today)
    links_now = store.read_json(store.LINKS) if store.LINKS.exists() else {}
    rankings, ranking_reports, problems = load_rankings(
        lambda path: _read(published(path, args.local)), links_now, args.allow_shrink)
    data, report = build_site(menus + rw, store.load_checks(), rankings, args.today, hours)
    store.write_json(store.SITE_DATA, data)
    links = build_links(rankings, data["deals"], data["happy_hours"])
    store.LINKS.write_text(json.dumps(links, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    store.RECHECK_LIST.write_text(recheck_list_markdown(report, args.today, problems), encoding="utf-8")

    print(f"Built {store.SITE_DATA.relative_to(store.ROOT)} for {args.today}")
    print(f"Built {store.LINKS.relative_to(store.ROOT)}: {len(links['places'])} restaurants more than one site knows, or with a Deal or Happy Hour")
    for key, rep in ranking_reports.items():
        print(f"  Rankings from {key}: " + ", ".join(f"{k} {v}" for k, v in rep.items()))
    for p in problems:
        # "::warning::" makes GitHub Actions show it on the run's page.
        print(f"::warning::Rankings kept from the last build, {p}")
    for k, v in sorted(report["counts"].items()):
        print(f"  {k}: {v}")
    for k, v in sorted(dict(rw_skipped).items()):
        print(f"  Restaurant Week left out, {k}: {v}")
    for k, v in sorted(report["not Deals"].items()):
        print(f"  not a Deal, {k}: {v}")
    for k, v in sorted(report["Happy Hours left out"].items()):
        print(f"  Happy Hour left out, {k}: {v}")
    print(f"  stale (off the site): {len(report['stale'])}")
    print(f"  on the Recheck List: {len(report['recheck'])}")
    print(f"  no neighborhood (no coordinates or outside NYC): {len(report['no neighborhood'])}")
    for k, ids in report["rankings"].items():
        print(f"  {k}: {len(ids)}" + (f" ({', '.join(ids[:10])}{' ...' if len(ids) > 10 else ''})" if ids else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
