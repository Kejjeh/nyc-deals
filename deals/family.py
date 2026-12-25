"""The owner's other sites: what each one publishes, read into Rankings (ADR 0005).

Every build reads the files the sites already serve to their own pages, so a Ranking
here is as fresh as the site it comes from and no local checkout is involved.

One source that can't be read must not take the weekly Recheck down with it, and must
not strip its badges from every site of the family either. Its badges are then kept from
the links.json already published, and the problem is returned so that the build prints
it and puts it on the Recheck List.
"""
from __future__ import annotations

import http.client
from typing import Callable

from deals.rankings import AWARDS_URL, NYC_EATS_URL, OMAKASE_URL, merge, nyc_eats_badges, nyc_restaurants_badges, omakase_badges

BASE = "https://kejjeh.github.io"
# The NYC lists; philly and kensington are not NYC. Each needs an entry in deals.links.SITES.
OMAKASE_LISTS = ("omakase", "italian", "pizza", "ramen", "bagels", "dimsum")
# A source that drops more than this share of the places it had is a broken export, not news.
MAX_LOST = 0.2

# Site key (as in links.json) -> its published file, how to read it, and how its badges look.
SOURCES = {
    **{lst: {"path": f"omakase/{lst}/data.json", "site": "Omakase",
             "url": OMAKASE_URL.replace("{list}", lst),
             "badges": lambda data, lst=lst: omakase_badges(data, lst)} for lst in OMAKASE_LISTS},
    "eats": {"path": "nyc-eats/data/restaurants.json", "site": "NYC Eats", "url": NYC_EATS_URL,
             "badges": lambda data: nyc_eats_badges(data["restaurants"])},
    "roster": {"path": "nyc-restaurants/data/venues.json", "site": "NYC award roster", "url": AWARDS_URL,
               "badges": lambda data: nyc_restaurants_badges(data["venues"])},
}


def published_badges(links: dict, key: str) -> dict[str, dict]:
    """One source's badges as the last published links.json has them. That file leaves out
    places only one site knows, which show no badge anywhere."""
    s = SOURCES[key]
    return {pid: {"site": s["site"], "key": key, "label": labels[key], "url": s["url"].format(pid=pid)}
            for pid, labels in links.get("places", {}).items() if key in labels}


def load_rankings(read: Callable[[str], object], links: dict, allow_shrink: bool = False):
    """-> (index, {key: report}, [problem]). `read` takes a source's path; `links` is the
    links.json published now, the fallback for a source that fails."""
    kept, reports, problems = [], {}, []
    for key, source in SOURCES.items():
        before = published_badges(links, key)
        try:
            badges, reports[key] = source["badges"](read(source["path"]))
        except (OSError, http.client.HTTPException, ValueError, LookupError, TypeError, AttributeError) as e:
            problem = f"could not be read ({type(e).__name__}: {e})"
        else:
            lost = len(before.keys() - badges.keys())
            problem = f"lost {lost} of the {len(before)} places it had" \
                if (lost > MAX_LOST * len(before) or not badges) and not allow_shrink else None
        if problem:
            problems.append(f"{key} ({source['path']}): {problem}")
            badges, reports[key] = before, {"kept from the last build": len(before)}
        kept.append(badges)
    return merge(*kept), reports, problems
