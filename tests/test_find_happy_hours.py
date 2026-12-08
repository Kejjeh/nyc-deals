"""The happy hour finder (scripts/find_happy_hours.py): picks the right restaurants and pages,
and keeps the text around each mention. Its output is candidates only (ADR 0004)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.find_happy_hours import candidate_links, select, snippets, stations_on  # noqa: E402

CSV = ("Stop Name,Daytime Routes,GTFS Latitude,GTFS Longitude\n"
       "Bedford Park Blvd-Lehman College,4,40.873412,-73.890064\n"
       "Grand Concourse,B D,40.861,-73.898\n")


def test_stations_on_the_asked_lines_only():
    got = stations_on(CSV, {"1", "2", "3", "4", "5", "6"})
    assert [s[0] for s in got] == ["Bedford Park Blvd-Lehman College"]


def test_select_keeps_the_borough_with_a_website_and_near_a_station():
    rows = [
        {"id": "ChIJnear0000001", "borough": "Bronx", "website": "https://a.example", "lat": 40.8738, "lng": -73.8905},
        {"id": "ChIJfar00000001", "borough": "Bronx", "website": "https://b.example", "lat": 40.85, "lng": -73.85},
        {"id": "ChIJnosite00001", "borough": "Bronx", "website": None, "lat": 40.8738, "lng": -73.8905},
        {"id": "ChIJqueens00001", "borough": "Queens", "website": "https://c.example", "lat": 40.8738, "lng": -73.8905},
    ]
    near = select(rows, "Bronx", stations_on(CSV, {"4"}), 500)
    assert [r["id"] for r in near] == ["ChIJnear0000001"] and "Lehman" in near[0]["_near"]
    assert len(select(rows, "Bronx", None, 500)) == 2


def test_happy_hour_links_come_first_and_other_sites_are_skipped():
    html = ('<a href="/about">About</a><a href="/menu">Menu</a><a href="/happy-hour">Specials</a>'
            '<a href="https://instagram.com/x">Happy hour on IG</a><a href="/img/hh.png">Happy hour</a>'
            '<a href="https://x.getbento.com/drinks">Drinks</a>')
    assert candidate_links(html, "https://r.example/") == [
        "https://r.example/happy-hour", "https://r.example/menu", "https://x.getbento.com/drinks"]


def test_snippets_keep_the_text_around_each_mention():
    text = "Welcome. " * 50 + "HAPPY HOUR Mon-Fri 4-7pm $6 beers. " + "x " * 400 + "Aperitivo hour daily 5-6pm"
    got = snippets(text)
    assert len(got) == 2 and "$6 beers" in got[0] and got[1].startswith("x") and "Aperitivo hour" in got[1]
    assert snippets("No deals here.") == []
