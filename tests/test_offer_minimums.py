"""The page said happy hours "start from $1" when the $1 was for one of 6 oysters or 7 wings that
must be bought together. An Offer's price is what one real purchase costs: with a minimum order,
the price is the minimum times the price each, and the item says so ("6 oysters ($1.50 each, 6 minimum)")."""
import json
import re
from pathlib import Path

ROWS = json.loads((Path(__file__).parents[1] / "data" / "happy_hours.json").read_text(encoding="utf-8"))["happy_hours"]
EACH = re.compile(r"\(\$(\d+(?:\.\d+)?) each, (\d+) minimum\)")


def test_minimum_orders_are_priced_as_one_purchase():
    bad = []
    for r in ROWS:
        for o in r["offers"]:
            if "minimum" not in o["item"].lower():
                continue
            m = EACH.search(o["item"])
            if not m or abs(float(m.group(1)) * int(m.group(2)) - o["price"]) > 0.005:
                bad.append((r["id"], o["item"], o["price"]))
    assert not bad, bad
