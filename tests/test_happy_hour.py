"""Seam 7: Happy Hours, the second kind of listing (ADR 0004).

Before it the site listed only Set Menus, so a $1-oyster happy hour had nowhere to go.
These tests hold the rules it shares with Deals (Proof on the restaurant's own page,
30 days to stale, the Recheck List, place_id joins) and the one it adds: at least
no price cap: every Happy Hour with a published price is listed, and the page filters
by its cheapest Offer, opening on $10 (owner decision, 2026-12-08, replacing a $10 cap).
"""
import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deals import store  # noqa: E402
from deals.happy_hour import HAPPY_HOUR_DEFAULT_MAX, HAPPY_HOUR_PRICE_STEPS, from_json, happy_hour_verdict, load_happy_hours  # noqa: E402
from deals.links import build_links  # noqa: E402
from deals.recheck import Check, Fetched  # noqa: E402
from deals.site import build_site, recheck_list_markdown  # noqa: E402
from scripts.match_places import index_by_building, match  # noqa: E402
from scripts.recheck import accept, run_rechecks  # noqa: E402

TODAY = date(2026, 12, 8)


def row(**kw):
    base = {"id": "a-hh", "restaurant": "A", "address": "1 Main St, New York, NY 10002", "days": ["mon", "tue"],
            "start": "16:00", "end": "18:00", "offers": [{"item": "Beer", "price": 6, "kind": "drink"}],
            "proof_url": "https://a.example/happy-hour", "seen_on": "2026-12-08", "checked_on": "2026-12-08"}
    base.update(kw)
    return base


def hh(**kw):
    return from_json(row(**kw))


def test_there_is_no_cap_and_the_page_filter_opens_on_ten_dollars():
    assert (HAPPY_HOUR_PRICE_STEPS, HAPPY_HOUR_DEFAULT_MAX) == ((10, 15, 20, 25), 10)
    two = [{"item": "Cocktail", "price": 14, "kind": "drink"}, {"item": "Oysters, each", "price": 1, "kind": "food"}]
    assert happy_hour_verdict(hh(offers=two)) == (True, "Happy Hour")
    assert happy_hour_verdict(hh(offers=[{"item": "Martini", "price": 18, "kind": "drink"}])) == (True, "Happy Hour")
    assert hh(offers=two).cheapest == 1


@pytest.mark.parametrize("change, message", [
    ({"offers": []}, "no Offers"),
    ({"offers": [{"item": "Beer", "price": 0, "kind": "drink"}]}, "positive number"),
    ({"offers": [{"item": "Beer", "price": 6, "kind": "snack"}]}, "kind"),
    ({"offers": [{"item": "Beer", "price": 6}]}, "each Offer"),
    ({"start": "4pm"}, "HH:MM"),
    ({"end": "24:00"}, "HH:MM"),
    ({"start": "16:00", "end": "16:00"}, "both"),
    ({"days": []}, "no days"),
    ({"days": ["monday"]}, "not one of"),
    ({"proof_url": "https://www.theinfatuation.com/new-york/guides/happy-hour-nyc"}, "Discovery Source"),
    ({"proof_url": "https://downtownny.com/news/cheap-happy-hours"}, "Discovery Source"),
    ({"proof_url": "http://a.example/hh"}, "https"),
    ({"checked_on": "12/08/2026"}, "YYYY-MM-DD"),
    ({"price": 6}, "unknown field"),
])
def test_a_malformed_row_is_refused_by_name(change, message):
    with pytest.raises(ValueError, match=message):
        hh(**change)


def test_null_times_mean_opening_and_close_and_a_late_window_may_cross_midnight():
    assert hh(start=None, end="19:00").start is None
    assert hh(start=None, end=None).end is None
    assert hh(start="22:00", end="01:00").end == "01:00"


def test_an_id_may_appear_once_across_both_research_files(tmp_path):
    sm, hhp = tmp_path / "set_menus.json", tmp_path / "happy_hours.json"
    sm.write_text(json.dumps({"set_menus": [{"id": "a-hh", "restaurant": "A", "address": "1 St", "meal": "lunch",
                  "days": ["mon"], "price": 30, "courses": 2, "proof_url": "https://a.example/m",
                  "seen_on": "2026-12-01", "checked_on": "2026-12-01"}]}), encoding="utf-8")
    hhp.write_text(json.dumps({"happy_hours": [row()]}), encoding="utf-8")
    with pytest.raises(ValueError, match="both"):
        store.load_research(sm, hhp)
    hhp.write_text(json.dumps({"happy_hours": [row(), row()]}), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        load_happy_hours(hhp)


def test_the_build_publishes_fresh_happy_hours_cheapest_first_and_counts_the_rest():
    hours = [hh(id="beer", offers=[{"item": "Beer", "price": 6, "kind": "drink"}], lat=40.7216, lng=-73.9956),
             hh(id="oysters", offers=[{"item": "Oysters", "price": 1, "kind": "food"}], place_id="P1"),
             hh(id="pricey", offers=[{"item": "Martini", "price": 14, "kind": "drink"}]),
             hh(id="stale", checked_on="2026-10-01", proof_hash="h"),
             hh(id="changed", proof_hash="h")]
    checks = {"changed": Check("u", "changed", "x", "2026-12-07")}
    index = {"P1": [{"site": "NYC Eats", "key": "eats", "label": "NYC Eats score 4.50", "url": "u"}]}
    data, report = build_site([], checks, index, TODAY, hours)
    assert [h["id"] for h in data["happy_hours"]] == ["oysters", "beer", "changed", "pricey"]
    assert data["happy_hour_prices"] == {"steps": [10, 15, 20, 25], "default": 10} and data["deals"] == []
    assert data["happy_hours"][0]["rankings"][0]["label"] == "NYC Eats score 4.50"
    assert data["happy_hours"][1]["borough"] == "Manhattan"
    assert report["Happy Hours left out"] == {}
    assert report["not Deals"] == {}
    assert report["stale"] == [("stale", "2026-10-01", "research")]
    md = recheck_list_markdown(report, TODAY)
    assert "- `changed`: changed" in md and "- `stale`: last checked 2026-10-01" in md


def test_links_json_gets_a_happy_hour_key_and_keeps_its_format():
    hours = [{"place_id": "P", "cheapest": 1}, {"place_id": "P", "cheapest": 6}, {"place_id": None, "cheapest": 2}]
    deals = [{"place_id": "P", "deal_price": 45, "meal": "lunch"}]
    links = build_links({}, deals, hours)
    assert links["places"] == {"P": {"deal": "$45 lunch deal", "happy_hour": "Happy hour from $1"}}
    assert links["sites"]["happy_hour"]["url"] == "https://kejjeh.github.io/nyc-deals/#place={place_id}"
    assert set(links) == {"_doc", "generated_at", "sites", "places"}
    assert build_links({}, deals)["places"] == {"P": {"deal": "$45 lunch deal"}}  # the old call still works


def test_recheck_and_accept_cover_happy_hours(tmp_path):
    sm, hhp = tmp_path / "set_menus.json", tmp_path / "happy_hours.json"
    sm.write_text(json.dumps({"set_menus": []}), encoding="utf-8")
    hhp.write_text(json.dumps({"_doc": "x", "happy_hours": [row(checked_on="2026-12-01")]}), encoding="utf-8")
    page = lambda url: Fetched(200, b"<p>Happy hour 4-6pm, beer $6</p>", "text/html", None)
    assert accept(sm, ["a-hh"], page, TODAY, hhp) == ["a-hh"]
    _, hours = store.load_research(sm, hhp)
    assert hours[0].checked_on == "2026-12-08" and hours[0].proof_hash
    assert json.loads(hhp.read_text(encoding="utf-8"))["_doc"] == "x"
    assert run_rechecks(hours, page, date(2026, 12, 15))["a-hh"].status == "unchanged"


EATS = [
    {"id": "ChIJtenbells000", "name": "The Ten Bells Brooklyn", "address": "65 Irving Ave, Brooklyn, NY 11237, USA",
     "zip": "11237", "lat": 40.7, "lng": -73.9},
    {"id": "ChIJmaddog00001", "name": "Mad Dog & Beans Mexican Cantina", "address": "5 E 38th St, New York, NY 10016, USA",
     "zip": "10016", "lat": 40.7, "lng": -73.9},
    {"id": "ChIJmaddog00002", "name": "Mad Dog & Beans Mexican Cantina", "address": "50 Stone St, New York, NY 10004, USA",
     "zip": "10004", "lat": 40.7, "lng": -73.9},
    {"id": "ChIJshoes000001", "name": "Payless Shoes", "address": "54 Pearl St, New York, NY 10004, USA", "zip": "10004"},
]


def test_a_free_place_id_match_needs_the_same_building_zip_and_a_similar_name():
    index = index_by_building(EATS)
    fields, why = match("Ten Bells", "65 Irving Ave, Brooklyn, NY 11237", index)
    assert fields["place_id"] == "ChIJtenbells000" and fields["place_match"].startswith("trusted: NYC Eats")
    # Two branches of one name: the address picks the branch.
    assert match("Mad Dog & Beans", "50 Stone St, New York, NY 10004", index)[0]["place_id"] == "ChIJmaddog00002"
    # Same building, different business: no match.
    assert match("Fraunces Tavern", "54 Pearl St, New York, NY 10004", index) == (None, "not in NYC Eats at that address")
    assert match("Ten Bells", "Irving Ave, Brooklyn", index) == (None, "address has no building number or ZIP")


def test_the_committed_happy_hours_load_and_every_one_is_listed():
    hours = load_happy_hours(store.HAPPY_HOURS)
    assert hours, "data/happy_hours.json is empty"
    for h in hours:
        assert happy_hour_verdict(h)[0], h.id
        assert h.discovered_via and h.discovered_via != h.proof_url
