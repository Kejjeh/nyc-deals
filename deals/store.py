"""Reading and writing the committed data files."""
from __future__ import annotations

import json
from pathlib import Path

from deals.recheck import Check

ROOT = Path(__file__).resolve().parent.parent
SET_MENUS = ROOT / "data" / "set_menus.json"
HAPPY_HOURS = ROOT / "data" / "happy_hours.json"
CHECKS = ROOT / "data" / "checks.json"
RANKINGS = ROOT / "data" / "rankings.json"
RECHECK_LIST = ROOT / "data" / "recheck_list.md"
SITE_DATA = ROOT / "docs" / "data.json"
LINKS = ROOT / "docs" / "links.json"  # published for the other sites (deals/links.py)
SEASON_INDEX = "https://kejjeh.github.io/nyc-restaurants/data/seasons.json"


def read_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: Path, data: dict) -> None:
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def load_checks(path: Path = CHECKS) -> dict[str, Check]:
    if not Path(path).exists():
        return {}
    return {k: Check(**v) for k, v in read_json(path)["checked"].items()}


def save_checks(checks: dict[str, Check], path: Path = CHECKS) -> None:
    write_json(path, {"_doc": "Last Recheck of each research Set Menu's Proof page. Written by scripts/recheck.py.",
                      "checked": {k: c.to_json() for k, c in sorted(checks.items())}})


def update_row(path: Path, row_id: str, **fields) -> None:
    """Set fields on one row of set_menus.json or happy_hours.json, keeping every other row and key as it was."""
    data = read_json(path)
    key = "set_menus" if "set_menus" in data else "happy_hours"
    rows = [r for r in data[key] if r["id"] == row_id]
    if len(rows) != 1:
        raise SystemExit(f"{path}: no row with id {row_id!r}")
    rows[0].update(fields)
    write_json(path, data)


update_set_menu = update_row


def load_research(set_menus: Path | None = None, happy_hours: Path | None = None):
    """(Set Menus, Happy Hours) from the research files. An id may appear once across both,
    because data/checks.json keys every Recheck by id."""
    from deals.happy_hour import load_happy_hours
    from deals.model import load_set_menus
    menus = load_set_menus(set_menus or SET_MENUS)
    hours = load_happy_hours(happy_hours or HAPPY_HOURS)
    both = {m.id for m in menus} & {h.id for h in hours}
    if both:
        raise ValueError(f"id used in both set_menus.json and happy_hours.json: {sorted(both)[0]!r}")
    return menus, hours


def research_files() -> list[Path]:
    """The two hand-maintained research files whose rows have Proof pages."""
    return [SET_MENUS, HAPPY_HOURS]
