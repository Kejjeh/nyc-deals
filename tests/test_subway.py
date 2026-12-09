"""The map's subway layer (deals/subway.py) from a tiny GTFS feed.

Guards: a night-only route must not be listed at a station (the 2 runs local on the 1 late at night);
express variants (6X) fold into their route; a feed that lost most of its stations is refused.
"""
import io
import zipfile

import pytest

from deals import subway


def feed(n_stations=3, extra_routes=0):
    files = {
        "routes.txt": "route_id,route_short_name,route_color,route_text_color\n1,1,EE352E,FFFFFF\n2,2,EE352E,FFFFFF\n"
                      "6,6,00933C,FFFFFF\n6X,6X,00A65C,FFFFFF\n"
                      + "".join(f"R{i},R{i},808183,FFFFFF\n" for i in range(extra_routes)),
        "calendar.txt": "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday\n"
                        "Weekday,1,1,1,1,1,0,0\nSunday,0,0,0,0,0,0,1\n",
        "stops.txt": "stop_id,stop_name,stop_lat,stop_lon,location_type,parent_station\n"
                     + "".join(f"S{i},Stop {i},40.{700 + i},-73.990000,1,\nS{i}N,Stop {i},40.{700 + i},-73.99,,S{i}\n"
                               for i in range(n_stations)),
        "shapes.txt": "shape_id,shape_pt_sequence,shape_pt_lat,shape_pt_lon\n"
                      "1N,0,40.700,-73.99\n1N,1,40.701,-73.99\n1N,2,40.702,-73.99\n"
                      "6N,0,40.700,-73.98\n6N,1,40.702,-73.98\n",
    }
    trips = ["route_id,trip_id,service_id,trip_headsign,direction_id,shape_id"]
    times = ["trip_id,stop_id,arrival_time,departure_time,stop_sequence"]
    def add(route, tid, service, start, shape):
        trips.append(f"{route},{tid},{service},x,0,{shape}")
        for i in range(min(n_stations, 3)):
            times.append(f"{tid},S{i}N,{start},{start},{i + 1}")
    for k in range(6):
        add("1", f"d1-{k}", "Weekday", "09:00:00", "1N")      # daytime 1
        add("2", f"n2-{k}", "Weekday", "02:00:00", "1N")      # night 2 on the 1's tracks
        add("6X", f"d6x-{k}", "Weekday", "08:00:00", "6N")    # the 6 running express
        add("1", f"s1-{k}", "Sunday", "09:00:00", "1N")       # weekend only: ignored
    files["trips.txt"] = "\n".join(trips) + "\n"
    files["stop_times.txt"] = "\n".join(times) + "\n"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, text in files.items():
            z.writestr(name, text)
    return buf.getvalue()


def test_stations_list_daytime_weekday_routes_and_fold_express(monkeypatch):
    monkeypatch.setattr(subway, "_check", lambda out: None)
    out = subway.build(feed())
    assert {s["name"]: s["routes"] for s in out["stations"]}["Stop 0"] == ["1", "6"]
    assert sorted(l["route"] for l in out["lines"]) == ["1", "6"]
    assert set(out["routes"]) == {"1", "6"}
    one = next(l for l in out["lines"] if l["route"] == "1")
    assert one["path"] == [[40.7, -73.99], [40.702, -73.99]]   # the straight middle point is simplified away


def test_a_broken_feed_is_refused():
    with pytest.raises(SystemExit, match="looks broken"):
        subway.build(feed())


def test_simplify_keeps_a_corner():
    pts = [(0.0, 0.0), (0.0, 0.001), (0.001, 0.001)]
    assert subway.simplify(pts) == pts
