"""match_places.building_number missed restaurants whose NYC Eats address starts with a venue
("Inside Radio Hotel, 2420 Amsterdam Ave, ..."), so Radio Restaurant got no free place_id."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("match_places", Path(__file__).parents[1] / "scripts" / "match_places.py")
mp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mp)


def test_building_number_plain():
    assert mp.building_number("233 8th Ave, New York, NY 10011") == "233"
    assert mp.building_number("37-10 Main St, Queens, NY 11354") == "3710"


def test_building_number_after_a_venue_prefix():
    assert mp.building_number("Inside Radio Hotel, 2420 Amsterdam Ave, New York, NY 10033, USA") == "2420"


def test_building_number_none_when_absent():
    assert mp.building_number("W 33rd St, New York, NY 10119, USA") is None
    assert mp.building_number(None) is None
