"""The Links index: one published file that tells every site of the family what the
others know about a restaurant, keyed by Google place_id (ADR 0003).

Published as docs/links.json, so it is served at
https://kejjeh.github.io/nyc-deals/links.json. Every site is on the same origin, so
each page can fetch it under `connect-src 'self'` and show, beside a restaurant, its
badges from the other sites, each a link to `<site>#place=<place_id>`.

Only restaurants that more than one site knows, or that have a Deal, are listed: a
place only NYC Eats knows has nothing to link to. Badges are labels, never combined
(owner decision, 2026-11-22).
"""
from __future__ import annotations

from datetime import datetime, timezone

SITES = {
    "eats": {"name": "NYC Eats", "url": "https://kejjeh.github.io/nyc-eats/#place={place_id}"},
    "roster": {"name": "NYC award roster", "url": "https://kejjeh.github.io/nyc-restaurants/#place={place_id}"},
    "omakase": {"name": "Omakase list", "url": "https://kejjeh.github.io/omakase/omakase/#place={place_id}"},
    "italian": {"name": "Italian list", "url": "https://kejjeh.github.io/omakase/italian/#place={place_id}"},
    "pizza": {"name": "Pizza list", "url": "https://kejjeh.github.io/omakase/pizza/#place={place_id}"},
    "ramen": {"name": "Ramen list", "url": "https://kejjeh.github.io/omakase/ramen/#place={place_id}"},
    "bagels": {"name": "Bagels list", "url": "https://kejjeh.github.io/omakase/bagels/#place={place_id}"},
    "dimsum": {"name": "Dim sum list", "url": "https://kejjeh.github.io/omakase/dimsum/#place={place_id}"},
    "deal": {"name": "NYC Deals", "url": "https://kejjeh.github.io/nyc-deals/#place={place_id}"},
}


def deal_label(deal: dict) -> str:
    return f"${deal['deal_price']:g} {deal['meal']} deal"


def build_links(rankings_index: dict[str, list[dict]], deals: list[dict]) -> dict:
    """-> the links.json payload. Every badge in the index must carry a known `key`."""
    places: dict[str, dict[str, str]] = {}
    for pid, badges in rankings_index.items():
        for b in badges:
            if b.get("key") not in SITES:
                raise ValueError(f"badge for {pid} has no known key ({b.get('key')!r}); rebuild data/rankings.json")
            places.setdefault(pid, {})[b["key"]] = b["label"]
    # Deals are sorted cheapest first per course, so the first Deal of a place is its best one.
    for d in deals:
        if d.get("place_id"):
            places.setdefault(d["place_id"], {}).setdefault("deal", deal_label(d))
    kept = {pid: v for pid, v in sorted(places.items()) if len(v) >= 2 or "deal" in v}
    return {
        "_doc": "place_id -> what each site of the family says about it. Built by scripts/build.py "
                "from data/rankings.json and the Deals. Do not hand-edit. Format: deals/links.py.",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sites": SITES,
        "places": kept,
    }
