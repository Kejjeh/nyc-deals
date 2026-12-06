"""Seam 6: the Links index the other sites read (docs/links.json, ADR 0003).

Before it, a restaurant on NYC Eats, the award roster or an Omakase list could not
point to what the others say about it: their only shared key, the place_id, sat in
this repo's rankings.json, unpublished. The index is that join, published.
"""
import pytest

from deals.links import SITES, build_links


def _b(key, label):
    return {"site": "x", "key": key, "label": label, "url": "u"}


def test_only_restaurants_two_sites_know_or_with_a_deal_are_listed():
    index = {"A": [_b("eats", "NYC Eats score 4.50"), _b("roster", "Michelin star")],
             "B": [_b("eats", "NYC Eats score 4.10")],
             "C": [_b("eats", "NYC Eats score 4.30")]}
    deals = [{"place_id": "C", "deal_price": 65, "meal": "dinner"}, {"place_id": None, "deal_price": 30, "meal": "lunch"}]
    out = build_links(index, deals)["places"]
    assert out == {"A": {"eats": "NYC Eats score 4.50", "roster": "Michelin star"},
                   "C": {"eats": "NYC Eats score 4.30", "deal": "$65 dinner deal"}}


def test_the_first_deal_of_a_place_is_kept_because_deals_arrive_best_first():
    deals = [{"place_id": "P", "deal_price": 45, "meal": "lunch"}, {"place_id": "P", "deal_price": 75, "meal": "dinner"}]
    assert build_links({}, deals)["places"]["P"]["deal"] == "$45 lunch deal"


def test_every_site_links_to_the_row_by_place_id():
    for site in SITES.values():
        assert site["url"].startswith("https://kejjeh.github.io/") and site["url"].endswith("#place={place_id}")


def test_a_badge_without_a_known_key_fails_loudly():
    # rankings.json built before keys existed would otherwise publish an index with holes.
    with pytest.raises(ValueError, match="rebuild data/rankings.json"):
        build_links({"A": [{"site": "NYC Eats", "label": "x", "url": "u"}]}, [])
