"""Give research rows a Google place_id for free, from NYC Eats' published data (ADR 0004).

    python scripts/match_places.py                       # dry run: what would match. Free
    python scripts/match_places.py --write               # store the matches in the research files
    python scripts/match_places.py --from PATH_OR_URL    # a local nyc-eats docs/data/restaurants.json

NYC Eats keys its 9,500-odd restaurants by Google place_id and publishes each one's
address and coordinates. A research Set Menu or Happy Hour takes that place_id only
when exactly one NYC Eats row has the same building number, the same ZIP and a name
at least 0.80 similar (containment counts: "Ten Bells" is "The Ten Bells Brooklyn").
Anything else is left for the billed `lookup_places.py`, which needs the owner's OK.
No Google call is made here.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from deals import store  # noqa: E402
from deals.freshness import new_york_today  # noqa: E402

NYC_EATS_DATA = "https://kejjeh.github.io/nyc-eats/data/restaurants.json"
THRESHOLD = 0.80


# normalize, name_similarity, zip_from_address and building_number are copied from
# nyc-eats nyceats/names.py (itself from omakase), with its threshold.
def normalize(s: str | None) -> str:
    folded = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", folded.lower())


def name_similarity(ours: str | None, theirs: str | None) -> float:
    a, b = normalize(ours), normalize(theirs)
    if not a or not b:
        return 0.0
    if a in b or b in a:
        return 1.0
    return difflib.SequenceMatcher(None, a, b).ratio()


_ZIP = re.compile(r"\bNY,? (\d{5})\b")


def zip_from_address(address: str | None) -> str | None:
    m = _ZIP.search(address or "")
    return m.group(1) if m else None


def building_number(address: str | None) -> str | None:
    # The street part may follow a venue prefix: "Inside Radio Hotel, 2420 Amsterdam Ave, ..."
    for part in (address or "").split(",")[:2]:
        m = re.match(r"\s*(\d+(?:-\d+)?)\b", part)
        if m:
            return m.group(1).replace("-", "")
    return None


def index_by_building(restaurants: list[dict]) -> dict[tuple[str, str], list[dict]]:
    out: dict[tuple[str, str], list[dict]] = {}
    for r in restaurants:
        key = (building_number(r.get("address")), r.get("zip") or zip_from_address(r.get("address")))
        if all(key) and str(r.get("id", "")).startswith("ChIJ"):
            out.setdefault(key, []).append(r)
    return out


def match(name: str, address: str, index: dict) -> tuple[dict | None, str]:
    """(fields to store, or None; why). Exactly one same-building, same-ZIP, similar-name row."""
    key = (building_number(address), zip_from_address(address))
    if not all(key):
        return None, "address has no building number or ZIP"
    same = [r for r in index.get(key, []) if name_similarity(name, r["name"]) >= THRESHOLD]
    if not same:
        return None, "not in NYC Eats at that address"
    if len(same) > 1:
        return None, f"{len(same)} NYC Eats rows fit: {', '.join(r['name'] for r in same)}"
    r = same[0]
    return {"place_id": r["id"], "lat": r.get("lat"), "lng": r.get("lng"), "google_name": r["name"],
            "place_match": f"trusted: NYC Eats, same building and ZIP, name {name_similarity(name, r['name']):.2f} "
                           f"({new_york_today().isoformat()})"}, "matched"


def _read(source: str) -> list[dict]:
    if source.startswith("https://"):
        req = urllib.request.Request(source, headers={"User-Agent": "nyc-deals-match/1.0"})
        with urllib.request.urlopen(req, timeout=60) as res:
            data = json.load(res)
    else:
        data = json.loads(Path(source).read_text(encoding="utf-8"))
    return data["restaurants"]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--from", dest="source", default=NYC_EATS_DATA)
    ap.add_argument("--write", action="store_true", help="store the matches")
    args = ap.parse_args(argv)
    index = index_by_building(_read(args.source))
    menus, hours = store.load_research()
    rows = [(m, store.SET_MENUS) for m in menus] + [(h, store.HAPPY_HOURS) for h in hours]
    todo = [(r, f) for r, f in rows if r.source == "research" and not r.place_id]
    found = 0
    for r, file in todo:
        fields, why = match(r.restaurant, r.address, index)
        print(f"  {r.id}: {why}" + (f" -> {fields['google_name']} {fields['place_id']}" if fields else ""))
        if fields:
            found += 1
            if args.write:
                store.update_row(file, r.id, **fields)
    print(f"{found} of {len(todo)} rows without a place_id match NYC Eats."
          + ("" if args.write else " Dry run: nothing was written (add --write)."))


if __name__ == "__main__":
    main(sys.argv[1:])
