"""The Rankings are read from what the other sites publish, on every build (ADR 0005).

Before it they came from checkouts on the owner's PC: by 2026-12-25 the badges were 17
days old and about 1,000 pizza, ramen, bagel and dim sum ranks were wrong.
"""
import http.client
from datetime import date

import pytest

from deals.family import SOURCES, load_rankings
from deals.links import build_links
from deals.site import build_site, recheck_list_markdown


def place(i):
    return f"ChIJ{i:03}"


def omakase(n, first=0):
    return [{"name": str(i), "composite_rating": 5 - i / 100, "google_trusted": True, "place_id": place(i)}
            for i in range(first, first + n)]


def published(n=10):
    files = {s["path"]: omakase(n) for s in SOURCES.values()}
    files["nyc-eats/data/restaurants.json"] = {"restaurants": [{"id": place(i), "score": 4.5} for i in range(n)]}
    files["nyc-restaurants/data/venues.json"] = {"venues": [
        {"slug": str(i), "place_id": place(i), "status": "open", "top_honor_label": "Michelin star"} for i in range(n)]}
    return files


def links_of(files):
    index, _, problems = load_rankings(files.__getitem__, {})
    assert problems == []
    return build_links(index, [])


def labels(index, key):
    return {pid: b["label"] for pid, badges in index.items() for b in badges if b["key"] == key}


def test_a_new_rank_is_picked_up():
    links, files = links_of(published()), published()
    files["omakase/pizza/data.json"] = omakase(12)
    index, reports, problems = load_rankings(files.__getitem__, links)
    assert problems == []
    assert labels(index, "pizza")[place(0)] == "Pizza list #1 of 12"
    assert reports["pizza"] == {"badges": 12}


@pytest.mark.parametrize("broken", [
    OSError("timed out"), http.client.IncompleteRead(b""), ValueError("not JSON"), {"rows": []}, [], [{"name": "no fields"}], None])
def test_a_source_that_fails_keeps_its_last_badges_and_the_rest_are_refreshed(broken):
    links, files = links_of(published()), published()
    files["omakase/ramen/data.json"] = omakase(12)

    def read(path):
        if path == "omakase/pizza/data.json":
            if isinstance(broken, Exception):
                raise broken
            return broken
        return files[path]
    index, reports, problems = load_rankings(read, links)
    assert labels(index, "pizza") == {pid: v["pizza"] for pid, v in links["places"].items()}
    assert index[place(3)] == [b for b in index[place(3)] if b["url"].endswith("#place=" + place(3))]
    assert labels(index, "ramen")[place(0)] == "Ramen list #1 of 12"
    assert reports["pizza"] == {"kept from the last build": 10}
    assert len(problems) == 1 and problems[0].startswith("pizza (omakase/pizza/data.json)")


def test_the_kept_badges_are_the_ones_a_good_read_gives():
    files = published()
    links = links_of(files)
    good, _, _ = load_rankings(files.__getitem__, {})
    kept, _, problems = load_rankings({}.__getitem__, links)
    assert kept == good and len(problems) == len(SOURCES)


def test_a_list_that_lost_over_a_fifth_of_its_places_is_kept_until_it_is_allowed():
    links, files = links_of(published()), published()
    files["omakase/bagels/data.json"] = omakase(7)
    index, _, problems = load_rankings(files.__getitem__, links)
    assert len(labels(index, "bagels")) == 10
    assert problems == ["bagels (omakase/bagels/data.json): lost 3 of the 10 places it had"]
    index, _, problems = load_rankings(files.__getitem__, links, allow_shrink=True)
    assert len(labels(index, "bagels")) == 7 and problems == []
    files["omakase/bagels/data.json"] = omakase(8)
    assert load_rankings(files.__getitem__, links)[2] == []


def test_the_recheck_list_says_when_rankings_could_not_be_refreshed():
    """The weekly run's issue is what the owner reads; a source that stays broken must show there."""
    today = date(2026, 12, 25)
    _, report = build_site([], {}, {}, today)
    md = recheck_list_markdown(report, today, ["pizza (omakase/pizza/data.json): could not be read"])
    assert "## Rankings that could not be refreshed" in md and "- pizza (omakase" in md
    assert "Nothing to recheck" not in md
    assert "Nothing to recheck" in recheck_list_markdown(report, today)
