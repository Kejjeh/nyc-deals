"""Happy Hours, the second kind of listing (GLOSSARY.md, ADR 0004).

A Happy Hour is a recurring window (days, and a start and end time) in which a
restaurant or bar sells listed drinks or food for less. There is no price cap:
every one with a published price is listed (owner decision, 2026-12-08, replacing a
$10 cap the same day); the page filters by its cheapest Offer. Like a Deal, it is shown
only with Proof on the restaurant's own page, and drops off when nobody has
confirmed it for 30 days: the same Recheck, Checked On and Stale rules.

Times are New York wall-clock "HH:MM". `start` None means "from opening" and
`end` None means "until close", as the restaurant's page says; an `end` earlier
than `start` runs past midnight into the next day.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, fields
from pathlib import Path

from deals.model import DAYS, _iso, _number, check_proof_url

# The page's happy hour price filter, by cheapest Offer: "Up to $10" ... "Up to $25", then any.
# It opens on $10 so the list still reads as cheap (owner decision, 2026-12-08; ADR 0004).
HAPPY_HOUR_PRICE_STEPS = (10, 15, 20, 25)
HAPPY_HOUR_DEFAULT_MAX = 10
KINDS = ("drink", "food")


@dataclass(frozen=True)
class Offer:
    item: str
    price: float
    kind: str


@dataclass(frozen=True)
class HappyHour:
    id: str
    restaurant: str
    address: str
    days: tuple[str, ...]
    start: str | None
    end: str | None
    offers: tuple[Offer, ...]
    proof_url: str
    seen_on: str
    checked_on: str
    where: str = ""
    proof_hash: str | None = None
    place_id: str | None = None
    lat: float | None = None
    lng: float | None = None
    google_name: str | None = None
    place_match: str | None = None
    discovered_via: str | None = None
    notes: str = ""
    source: str = "research"
    extra: dict = field(default_factory=dict, compare=False)

    @property
    def cheapest(self) -> float:
        return min(o.price for o in self.offers)

    def cheapest_of(self, kind: str) -> float | None:
        prices = [o.price for o in self.offers if o.kind == kind]
        return min(prices) if prices else None


def happy_hour_verdict(h: HappyHour) -> tuple[bool, str]:
    """(is it listed, why). Every well-formed Happy Hour has a priced Offer (validate), and
    there is no price cap, so each is listed; the build still counts any left out by reason."""
    if not h.offers:
        return False, "no priced Offer"
    return True, "Happy Hour"


def _time(value, name: str, hid: str) -> None:
    if value is None:
        return
    if not isinstance(value, str) or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value):
        raise ValueError(f"{hid}: {name} must be HH:MM (24-hour) or null, not {value!r}")


def validate(h: HappyHour) -> HappyHour:
    """Refuse a record that is not well formed, naming the field."""
    if not h.id or not h.restaurant:
        raise ValueError(f"happy hour needs an id and a restaurant: {h!r}")
    if not h.days:
        raise ValueError(f"{h.id}: no days; a Happy Hour needs at least one")
    for d in h.days:
        if d not in DAYS:
            raise ValueError(f"{h.id}: day {d!r} is not one of {DAYS}")
    _time(h.start, "start", h.id)
    _time(h.end, "end", h.id)
    if h.start is not None and h.start == h.end:
        raise ValueError(f"{h.id}: start and end are both {h.start}")
    if not h.offers:
        raise ValueError(f"{h.id}: no Offers; list each discounted item with its price")
    for o in h.offers:
        if not isinstance(o.item, str) or not o.item.strip():
            raise ValueError(f"{h.id}: an Offer needs an item")
        if not _number(o.price) or o.price <= 0:
            raise ValueError(f"{h.id}: {o.item}: price must be a positive number of dollars, not {o.price!r}")
        if o.kind not in KINDS:
            raise ValueError(f"{h.id}: {o.item}: kind {o.kind!r} is not one of {KINDS}")
    check_proof_url(h.id, h.proof_url)
    _iso(h.seen_on, "seen_on", h.id)
    _iso(h.checked_on, "checked_on", h.id)
    return h


_FIELDS = {f.name for f in fields(HappyHour)} - {"extra", "source"}
_OFFER_FIELDS = {f.name for f in fields(Offer)}


def from_json(row: dict) -> HappyHour:
    hid = row.get("id", "?")
    unknown = set(row) - _FIELDS
    if unknown:
        raise ValueError(f"{hid}: unknown field {sorted(unknown)[0]!r}")
    row = dict(row)
    row["days"] = tuple(row.get("days") or ())
    offers = []
    for o in row.get("offers") or ():
        if not isinstance(o, dict) or set(o) != _OFFER_FIELDS:
            raise ValueError(f"{hid}: each Offer has exactly {sorted(_OFFER_FIELDS)}, not {o!r}")
        offers.append(Offer(**o))
    row["offers"] = tuple(offers)
    try:
        return validate(HappyHour(**row))
    except TypeError as e:
        raise ValueError(f"{hid}: {e}") from None


def load_happy_hours(path: Path) -> list[HappyHour]:
    path = Path(path)
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = [from_json(r) for r in data["happy_hours"]]
    seen: set[str] = set()
    for h in rows:
        if h.id in seen:
            raise ValueError(f"{path}: duplicate id {h.id!r}")
        seen.add(h.id)
    return rows
