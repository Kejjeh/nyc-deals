"""Seam 5: Rankings from the owner's other sites, joined to Deals by Google place_id.

Fixtures are rows copied from the files Omakase, NYC Eats and nyc-restaurants publish.
"""
import json
from pathlib import Path

from deals.family import SOURCES
from deals.links import SITES
from deals.model import SetMenu
from deals.rankings import attach, merge, nyc_eats_badges, nyc_restaurants_badges, omakase_badges

F = Path(__file__).parent / "fixtures"
load = lambda name: json.loads((F / name).read_text(encoding="utf-8"))


def test_omakase_ranks_by_composite_and_skips_untrusted_google_matches():
    badges, report = omakase_badges(load("omakase_data_sample.json"), "omakase")
    # Composite 4.102 (Hatsuhana) > 3.723 (Inase) > 3.47 (Akimori); Inase's Google match is untrusted.
    assert sorted(b["label"] for b in badges.values()) == ["Omakase list #1 of 3", "Omakase list #3 of 3"]
    assert report == {"badges": 2, "untrusted Google match": 1}
    assert badges["ChIJw47zKvxYwokRgD1Zt5Licyo"]["site"] == "Omakase"


def test_nyc_eats_ids_are_place_ids():
    badges, report = nyc_eats_badges(load("nyc_eats_sample.json")["restaurants"])
    assert badges["ChIJGfdZtJdbwokREUPcjASYSr4"]["label"] == "NYC Eats score 4.89"
    assert report == {"badges": 2}


def test_nyc_restaurants_shows_the_top_honor_and_skips_venues_without_one():
    badges, report = nyc_restaurants_badges(load("nyc_restaurants_venues_sample.json"))
    assert badges == {"ChIJV7QQ6kdZwokRax4615zpSGU": {
        "site": "NYC award roster", "key": "roster", "label": "Three Michelin stars",
        "url": "https://kejjeh.github.io/nyc-restaurants/#place=ChIJV7QQ6kdZwokRax4615zpSGU"}}
    assert report == {"badges": 1, "no award": 1, "no place_id": 1}


def test_a_place_id_two_venues_share_is_left_out_and_reported():
    venues = [{"slug": "a", "place_id": "P1", "status": "open", "top_honor_label": "Michelin star"},
              {"slug": "b", "place_id": "P1", "status": "open", "top_honor_label": "James Beard"}]
    badges, report = nyc_restaurants_badges(venues)
    assert badges == {}
    assert report == {"shared place_id (left out)": 2}


def test_closed_venues_get_no_badge():
    badges, report = nyc_restaurants_badges([{"slug": "a", "place_id": "P1", "status": "closed", "top_honor_label": "Michelin star"}])
    assert badges == {} and report == {"closed": 1}


def menu(id, place_id):
    return SetMenu(id=id, restaurant=id, address="", meal="lunch", days=("mon",), price=30, courses=2,
                   proof_url="https://a.example/m", seen_on="2026-11-20", checked_on="2026-11-20", place_id=place_id)


def test_deals_get_every_badge_for_their_place_id_and_misses_are_listed():
    index = merge({"P1": {"site": "Omakase", "label": "#1"}}, {"P1": {"site": "NYC Eats", "label": "4.9"}})
    ranked, report = attach([menu("a", "P1"), menu("b", "P2"), menu("c", None)], index)
    assert [b["site"] for b in ranked["a"]] == ["Omakase", "NYC Eats"]
    assert ranked["b"] == [] and ranked["c"] == []
    assert report == {"no place_id": ["c"], "no Ranking for its place_id": ["b"]}


def test_every_source_has_a_site_and_dim_sum_a_readable_name():
    """A source without a SITES entry makes build_links refuse the whole index;
    'Dimsum list' was the label capitalize() gave the dim sum list."""
    assert set(SOURCES) <= set(SITES)
    badges, _ = omakase_badges([{"name": "A", "composite_rating": 4.5, "google_trusted": True, "place_id": "ChIJa"}], "dimsum")
    assert badges["ChIJa"]["label"] == "Dim sum list #1 of 1"
    assert badges["ChIJa"]["url"].endswith("/omakase/dimsum/#place=ChIJa")
