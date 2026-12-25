"""Turn Set Menus into the public site's data, and say what was left out and why.

Only fresh Deals are published. Everything else is counted in the run log, and
the Recheck List (data/recheck_list.md) names each item the owner has to look at.
"""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timezone

from deals import geo
from deals.freshness import STALE_AFTER_DAYS, effective_checked_on, is_stale
from deals.happy_hour import HAPPY_HOUR_DEFAULT_MAX, HAPPY_HOUR_PRICE_STEPS, HappyHour, happy_hour_verdict
from deals.model import DEAL_CAPS, SetMenu, deal_verdict
from deals.rankings import attach

RECHECK_STATUSES = ("changed", "gone", "unreachable", "no baseline")


def _sort_key(d: dict):
    ppc = d["price_per_course"]
    return (ppc is None, ppc if ppc is not None else d["deal_price"], d["deal_price"], d["restaurant"])


def _hh_sort_key(h: dict):
    return (h["cheapest"], h["restaurant"], h["id"])


def _point(row) -> dict:
    """The map's coordinates, 5 decimals (about a metre); null when unknown, never 0."""
    ok = row.lat is not None and row.lng is not None
    return {"lat": round(row.lat, 5) if ok else None, "lng": round(row.lng, 5) if ok else None}


def build_site(menus: list[SetMenu], checks: dict, rankings_index: dict, today: date,
               happy_hours: list[HappyHour] = ()) -> tuple[dict, dict]:
    ranked, ranking_report = attach(list(menus) + list(happy_hours), rankings_index)
    counts: Counter = Counter()
    not_deals: Counter = Counter()
    stale, recheck, no_area = [], [], []
    deals = []
    for m in menus:
        counts[f"set menus ({m.source})"] += 1
        ok, why = deal_verdict(m)
        if not ok:
            not_deals[why] += 1
            continue
        check = checks.get(m.id)
        checked_on = effective_checked_on(m.checked_on, m.proof_hash, check)
        if m.source == "research" and check is not None and check.status in RECHECK_STATUSES:
            recheck.append((m, check.status))
        if is_stale(checked_on, today):
            stale.append((m, checked_on))
            continue
        area = geo.lookup(m.lat, m.lng)
        if area is None:
            no_area.append(m.id)
        deals.append({
            "id": m.id, "restaurant": m.restaurant, "address": m.address, "meal": m.meal, "days": list(m.days),
            "price": m.price, "required_supplements": m.required_supplements, "deal_price": m.deal_price,
            "courses": m.courses, "price_per_course": m.price_per_course,
            "borough": area.borough if area else None, "neighborhood": area.name if area else None,
            "proof_url": m.proof_url, "checked_on": checked_on, "source": m.source,
            "saving_usd": m.saving_usd, "notes": m.notes, "rankings": ranked[m.id], "place_id": m.place_id,
            **_point(m),
        })
    deals.sort(key=_sort_key)
    counts["Deals published"] = len(deals)
    hours, hh_left_out = [], Counter()
    for h in happy_hours:
        counts["happy hours (research)"] += 1
        ok, why = happy_hour_verdict(h)
        if not ok:
            hh_left_out[why] += 1
            continue
        check = checks.get(h.id)
        checked_on = effective_checked_on(h.checked_on, h.proof_hash, check)
        if check is not None and check.status in RECHECK_STATUSES:
            recheck.append((h, check.status))
        if is_stale(checked_on, today):
            stale.append((h, checked_on))
            continue
        area = geo.lookup(h.lat, h.lng)
        if area is None:
            no_area.append(h.id)
        hours.append({
            "id": h.id, "restaurant": h.restaurant, "address": h.address, "days": list(h.days),
            "start": h.start, "end": h.end, "where": h.where, "cheapest": h.cheapest,
            "cheapest_drink": h.cheapest_of("drink"), "cheapest_food": h.cheapest_of("food"),
            "offers": [{"item": o.item, "price": o.price, "kind": o.kind} for o in h.offers],
            "borough": area.borough if area else None, "neighborhood": area.name if area else None,
            "proof_url": h.proof_url, "checked_on": checked_on, "notes": h.notes,
            "rankings": ranked[h.id], "place_id": h.place_id,
            **_point(h),
        })
    hours.sort(key=_hh_sort_key)
    counts["Happy Hours published"] = len(hours)
    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "today": today.isoformat(),
        "caps": DEAL_CAPS,
        "stale_after_days": STALE_AFTER_DAYS,
        "happy_hour_prices": {"steps": list(HAPPY_HOUR_PRICE_STEPS), "default": HAPPY_HOUR_DEFAULT_MAX},
        "deals": deals,
        "happy_hours": hours,
    }
    report = {
        "counts": dict(counts), "not Deals": dict(not_deals), "Happy Hours left out": dict(hh_left_out),
        "stale": [(m.id, c, m.source) for m, c in stale], "recheck": [(m.id, s) for m, s in recheck],
        "no neighborhood": no_area, "rankings": ranking_report,
    }
    return data, report


def recheck_list_markdown(report: dict, today: date, ranking_problems: list[str] = ()) -> str:
    research_stale = [(i, c) for i, c, source in report["stale"] if source == "research"]
    rw_stale = [(i, c) for i, c, source in report["stale"] if source == "restaurant_week"]
    accept = "Check its Proof page, then confirm it with `python scripts/recheck.py --accept <id>`."
    lines = [f"# Recheck List ({today.isoformat()})", "", "Deals and Happy Hours the owner needs to look at.", ""]
    if ranking_problems:
        lines += ["## Rankings that could not be refreshed", "",
                  "The badges from the last build are still shown. If a smaller list is right, run "
                  "`python scripts/build.py --allow-shrink`.", ""]
        lines += [f"- {p}" for p in ranking_problems] + [""]
    if report["recheck"]:
        lines += ["## Proof page changed, gone or unreachable", "", accept, ""]
        lines += [f"- `{i}`: {s}" for i, s in report["recheck"]] + [""]
    if research_stale:
        lines += [f"## Stale (Checked On more than {STALE_AFTER_DAYS} days ago; off the site)", "", accept, ""]
        lines += [f"- `{i}`: last checked {c}" for i, c in research_stale] + [""]
    if rw_stale:
        lines += [f"## Restaurant Week, stale (season snapshot more than {STALE_AFTER_DAYS} days old; off the site)", "",
                  "Nothing to accept: these come back when nyc-restaurants publishes a newer snapshot.", ""]
        lines += [f"- `{i}`: snapshot {c}" for i, c in rw_stale] + [""]
    if not report["recheck"] and not report["stale"] and not ranking_problems:
        lines += ["Nothing to recheck.", ""]
    return "\n".join(lines)
