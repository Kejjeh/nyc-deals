"""Find the Google place_id and coordinates for research Set Menus and Happy Hours that lack them.

Try the free `scripts/match_places.py` first: it finds most restaurants in NYC Eats' published data.

    python scripts/lookup_places.py            # dry run: lists what it would look up and the cost. Free.
    python scripts/lookup_places.py --spend    # BILLED: one Places Text Search per restaurant

Billed: about $0.032 per lookup (Places API Text Search, ~$32 per 1,000). Run
--spend only with the owner's OK for that run (CLAUDE.md). The key is read from
the GOOGLE_PLACES_KEY environment variable or the gitignored scripts/config.py;
it is never printed. Each call is counted first in the Google ledger shared with
omakase, nyc-restaurants and nyc-eats (deals/google_ledger.py), which stops a run
at 950 Text Search Pro calls a month across all of them.

A match counts only when Google's name is close to ours (similarity >= 0.80
after normalising). Otherwise nothing is stored but a `place_match` note, so a
wrong business never brings its Rankings or its neighborhood with it.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
import urllib.request
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from deals import store  # noqa: E402
from deals.freshness import new_york_today  # noqa: E402
from deals.google_ledger import QuotaExhausted, reserve  # noqa: E402

COST_PER_LOOKUP = 0.032
TRUST_THRESHOLD = 0.80
ENDPOINT = "https://places.googleapis.com/v1/places:searchText"
FIELDS = "places.id,places.displayName,places.location,places.formattedAddress"
# The SKU that field mask bills (displayName, location and formattedAddress are Pro fields).
# Counted in the ledger shared with omakase, nyc-restaurants and nyc-eats before each call.
SKU = "text_search_pro"


def normalise(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"&", " and ", s)
    s = re.sub(r"\b(the|restaurant|nyc|new york)\b", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, normalise(a), normalise(b)).ratio()


def needs_lookup(menus) -> list:
    seen, out = set(), []
    for m in menus:
        if m.source == "research" and not m.place_id and not m.place_match and (m.restaurant, m.address) not in seen:
            seen.add((m.restaurant, m.address))
            out.append(m)
    return out


def _key() -> str:
    key = os.environ.get("GOOGLE_PLACES_KEY")
    if not key:
        try:
            from scripts import config  # type: ignore  # gitignored
            key = getattr(config, "GOOGLE_PLACES_KEY", None)
        except ImportError:
            key = None
    if not key:
        raise SystemExit("No key: set GOOGLE_PLACES_KEY or create scripts/config.py (gitignored) from config.example.py")
    return key


def search(name: str, address: str, key: str) -> dict | None:
    reserve([SKU])  # counted before it is sent; at the monthly cap, raises with nothing sent
    body = json.dumps({"textQuery": f"{name}, {address}", "maxResultCount": 1}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
        "Content-Type": "application/json", "X-Goog-Api-Key": key, "X-Goog-FieldMask": FIELDS})
    with urllib.request.urlopen(req, timeout=30) as res:
        places = json.load(res).get("places") or []
    return places[0] if places else None


def decide(menu_name: str, place: dict | None) -> dict:
    """Fields to store for one lookup result: trusted match, or only a note."""
    today = new_york_today().isoformat()
    if not place:
        return {"place_match": f"no Google result ({today})"}
    google_name = (place.get("displayName") or {}).get("text", "")
    score = similarity(menu_name, google_name)
    if score < TRUST_THRESHOLD:
        return {"place_match": f"untrusted: Google says {google_name!r} ({score:.2f}, {today})"}
    loc = place.get("location") or {}
    return {"place_id": place["id"], "lat": loc.get("latitude"), "lng": loc.get("longitude"),
            "google_name": google_name, "place_match": f"trusted ({score:.2f}, {today})"}


def _rows_with_files():
    menus, hours = store.load_research()
    return [(m, store.SET_MENUS) for m in menus] + [(h, store.HAPPY_HOURS) for h in hours]


def _all_rows():
    return [r for r, _ in _rows_with_files()]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--spend", action="store_true", help="make the billed calls")
    args = ap.parse_args(argv)
    todo = needs_lookup(_all_rows())
    print(f"{len(todo)} restaurant(s) need a lookup: about ${len(todo) * COST_PER_LOOKUP:.2f}")
    for m in todo:
        print(f"  {m.restaurant} | {m.address}")
    if not args.spend or not todo:
        print("Dry run: nothing was called." if todo else "Nothing to do.")
        return
    key = _key()
    rows = _rows_with_files()
    for m in todo:
        try:
            place = search(m.restaurant, m.address, key)
        except QuotaExhausted as e:
            # Every lookup before this one is already stored; the rest wait for next month.
            raise SystemExit(f"STOPPED at the monthly cap, nothing sent for {m.restaurant}: {e}")
        fields = decide(m.restaurant, place)
        for other, file in rows:  # every row of the same restaurant gets the same result
            if (other.restaurant, other.address) == (m.restaurant, m.address):
                store.update_row(file, other.id, **fields)
        print(f"  {m.restaurant}: {fields['place_match']}")


if __name__ == "__main__":
    main(sys.argv[1:])
