"""Dates are New York dates, whatever clock the machine runs on.

The bug: the scripts took `date.today()`. GitHub's runners are on UTC, so a weekly recheck delayed past
7pm in New York stamped Checked On with tomorrow's date and dropped the last evening of Restaurant Week.
(The 2026-12-21 run was scheduled for 9am and started at 4:53pm.)
"""
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from deals import freshness, store
from deals.freshness import new_york_today
from deals.recheck import Fetched
from scripts import build, recheck

EVENING = datetime(2026, 12, 22, 0, 30, tzinfo=timezone.utc)  # 7:30pm on Dec 21 in New York


@pytest.fixture
def evening(monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return EVENING.astimezone(tz)
    monkeypatch.setattr(freshness, "datetime", Clock)


@pytest.fixture
def files(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "ROOT", tmp_path)
    for name in ("SET_MENUS", "HAPPY_HOURS", "CHECKS", "RECHECK_LIST", "SITE_DATA", "LINKS"):
        monkeypatch.setattr(store, name, tmp_path / getattr(store, name).name)
    # These two bind their default path when defined, so the real data/checks.json has to be swapped out here.
    save, load = store.save_checks, store.load_checks
    monkeypatch.setattr(store, "save_checks", lambda checks: save(checks, store.CHECKS))
    monkeypatch.setattr(store, "load_checks", lambda: load(store.CHECKS))
    row = {"id": "a-lunch", "restaurant": "A", "address": "1 St", "meal": "lunch", "days": ["mon"], "price": 39,
           "courses": 3, "proof_url": "https://a.example/m", "seen_on": "2026-12-01", "checked_on": "2026-12-01"}
    store.write_json(store.SET_MENUS, {"set_menus": [row]})
    return tmp_path


def test_the_new_york_date_in_winter_and_in_summer():
    assert new_york_today(EVENING) == date(2026, 12, 21)
    assert new_york_today(datetime(2026, 12, 22, 5, 0, tzinfo=timezone.utc)) == date(2026, 12, 22)
    assert new_york_today(datetime(2026, 7, 2, 3, 59, tzinfo=timezone.utc)) == date(2026, 7, 1)
    assert new_york_today(datetime(2026, 7, 2, 4, 0, tzinfo=timezone.utc)) == date(2026, 7, 2)


def test_a_naive_time_is_refused():
    with pytest.raises(ValueError, match="aware"):
        new_york_today(datetime(2026, 12, 22, 0, 30))


def test_an_evening_recheck_is_dated_today_in_new_york(evening, files, monkeypatch):
    monkeypatch.setattr(recheck, "fetch", lambda url: Fetched(200, b"<p>$39</p>", "text/html", None))
    recheck.main([])
    assert store.load_checks()["a-lunch"].checked_on == "2026-12-21"
    recheck.main(["--accept", "a-lunch"])
    assert store.read_json(store.SET_MENUS)["set_menus"][0]["checked_on"] == "2026-12-21"


def test_a_season_is_still_running_on_its_last_evening(evening, files):
    data_dir = files / "nyc-restaurants" / "docs" / "data"
    data_dir.mkdir(parents=True)
    season = {"season_start": "2026-12-01", "program_end": "2026-12-21", "snapshot_date": "2026-12-14", "restaurants": [
        {"slug": "b", "name": "B", "meal_types_raw": ["$30 Lunch Price"], "links": {"menu": "https://b.example/m"}}]}
    (data_dir / "s.json").write_text(json.dumps(season), encoding="utf-8")
    (data_dir / "seasons.json").write_text(json.dumps({"seasons": [
        {"code": "s", "file": "s.json", "start": "2026-12-01", "end": "2026-12-21"}]}), encoding="utf-8")
    build.main(["--local", str(files)])
    data = store.read_json(store.SITE_DATA)
    assert data["today"] == "2026-12-21"
    assert "rw-b-lunch-30" in [d["id"] for d in data["deals"]]


def test_no_script_reads_the_machines_date():
    root = Path(__file__).resolve().parent.parent
    used = [p.name for d in ("deals", "scripts") for p in sorted((root / d).glob("*.py"))
            if re.search(r"(?<!`)\bdate\.today\(\)", p.read_text(encoding="utf-8"))]
    assert used == []


def test_a_machine_with_no_time_zone_database_is_told_what_to_install():
    # Windows has none, so a checkout that pulled this change without reinstalling lands here.
    code = "import sys; sys.modules['tzdata'] = None; import deals.freshness"
    run = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).resolve().parent.parent,
                         env={**os.environ, "PYTHONTZPATH": ""}, capture_output=True, text=True)
    assert run.returncode != 0
    assert "pip install -r requirements.txt" in run.stderr
