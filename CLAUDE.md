# Agent guide

## What this is

A public, year-round list of New York City fixed-price menus that are cheap enough to count as Deals, and a second list of Happy Hours (ADR 0004). Each Deal and Happy Hour links to the restaurant's own menu as Proof and shows Rankings from the owner's other sites. A static site (`docs/`, GitHub Pages) built from committed JSON by Python 3.13 standard library code. No database, no framework. **Current state: built; no research Deals yet; 148 Happy Hours (Bronx first, then near the 1/2/3 and 4/5/6 in Manhattan and Brooklyn), checked by Claude on each restaurant's own page, 2026-12-08.** The site shows Restaurant Week Deals only while a season runs. Read `HANDOFF.md` for what's next. `GLOSSARY.md` is the domain glossary; use its terms exactly (Set Menu, Deal, Deal Cap, Deal Price, Availability, Proof, Discovery Source, Recheck, Checked On, Stale Deal, Recheck List, Ranking, Happy Hour, Offer, Cheapest Offer).

## Commands (all verified from repo root)

```bash
pip install -r requirements.txt            # pytest, plus tzdata on Windows (rerun if a script asks for it)
python -m pytest -q                        # ~0.8s, offline. Expect: 132 passed
python scripts/build.py                    # -> docs/data.json, docs/links.json + data/recheck_list.md (fetches what the other sites publish: Rankings and the season index; free)
python scripts/build.py --local ..         # the same from repo-named checkouts (../omakase/docs/...), without network
python scripts/build_subway.py             # MTA GTFS (free) -> docs/subway.json, the map's subway layer. Rerun when the MTA changes service
python scripts/recheck.py                  # fetch every research Proof page (Set Menus and Happy Hours) -> data/checks.json (free)
python scripts/find_happy_hours.py --eats <nyc-eats restaurants.json> --borough Bronx [--near-lines 1,2,3,4,5,6]   # free crawl of restaurants' own sites -> research/candidates/ (run on the owner's PC; the cloud can't reach them)
python scripts/match_places.py [--write]   # free place_ids from NYC Eats' published data (same building, ZIP, name >= 0.80)
python scripts/recheck.py --accept ID ...  # owner has checked this Proof page: store it, Checked On = today
python scripts/lookup_places.py            # dry run: who needs a place_id, and the cost
python scripts/lookup_places.py --spend    # BILLED (~$0.032 per restaurant). Only with the owner's OK for that run
python -m http.server -d docs 8000         # view the site (file:// can't fetch data.json)
```

## Architecture map

| File | Role |
|---|---|
| `deals/model.py` | Set Menu record, validation, the Deal test. `DEAL_CAPS` lives here (owner decision) |
| `deals/restaurant_week.py` | nyc-restaurants season export -> Set Menus (ADR 0001) |
| `deals/happy_hour.py` | Happy Hour record, validation, the page's price steps (no cap; owner decision, ADR 0004) |
| `deals/recheck.py` | Proof page fingerprint and Recheck classification |
| `deals/freshness.py` | Checked On and the 30-day stale rule |
| `deals/rankings.py` | Each source -> `{place_id: badge}`; attach badges to Deals (ADR 0002) |
| `deals/family.py` | Reads each source from what its site publishes, on every build; keeps the last published badges of one that fails (ADR 0005) |
| `deals/links.py` | `docs/links.json`: the place_id index every site of the family reads (ADR 0003) |
| `docs/family.js` | Badges from the other sites + `#place=` links, from nyc-food's `family.json` (its ADR 0003), else `links.json` and the other indexes. Copied identically into the other five sites |
| `deals/google_ledger.py` | Counts each billed lookup in the Google ledger shared with omakase, nyc-restaurants and nyc-eats |
| `deals/geo.py` | Neighborhood from coordinates (copied from Omakase; NTA file in `data/geo/`) |
| `deals/subway.py` | MTA GTFS -> subway lines and stations for the map (weekday daytime service; 6X/7X/FX folded into 6/7/F) |
| `docs/vendor/leaflet-1.9.4/` | Leaflet, vendored from npm (integrity checked), loaded only when the map opens. Tiles: CARTO a/b/c (in the page's CSP `img-src`) |
| `deals/site.py` | Builds the site's data and the Recheck List; counts everything left out |
| `scripts/*.py` | The commands above |
| `data/set_menus.json` | **Source of truth**: research Set Menus, each added after the owner checked its Proof |
| `data/happy_hours.json` | **Source of truth**: research Happy Hours. Ids must not repeat across the two files (checks.json is keyed by id) |
| `data/checks.json`, `data/recheck_list.md`, `docs/data.json`, `docs/links.json` | Generated. Never hand-edit |
| `research/Deals_Research_Prompt.md`, `research/Happy_Hours_Research_Prompt.md` | The monthly research prompts |
| `.github/workflows/recheck.yml` | Weekly: recheck, rebuild, commit, update the one "Recheck List" issue |

## Conventions and gotchas

- **Owner decisions** (2026-11-22). Never change them without the owner:
  - caps of $45 lunch and $75 dinner;
  - no brunch cap yet, so brunch is never a Deal;
  - 30 days to stale;
  - Proof must be the restaurant's own page;
  - Rankings shown separately, never combined;
  - savings only for Restaurant Week (verified);
  - (2026-12-08) Happy Hours are a second category in this repo, every one with a published price is listed (no cap); the page filters by Cheapest Offer at $10/$15/$20/$25/any and opens on $10.
- **Adding a research Set Menu.** Take a candidate from the research output. The owner opens its proof_url; add the row to `data/set_menus.json`, then run `recheck.py --accept <id>` so the Proof is stored. Then run `match_places.py --write` (free), then `lookup_places.py` for what it couldn't match: dry run first, and `--spend` only with the owner's OK. A Happy Hour is added the same way, to `data/happy_hours.json`.
- `validate()` refuses a Discovery Source (Eater, Infatuation, Yelp, Google, ...) as proof_url, an http link, unknown fields and duplicate ids. Fix the row; don't loosen the check.
- **Join key** for Rankings is the Google place_id, never the name (ADR 0002). The build prints Deals with no place_id and Deals with no Ranking.
- A Recheck that can't reach a page (timeout, 429, 5xx, dropped connection) is "unreachable", never "gone", and never moves Checked On. Each Check carries the last unchanged date forward from the previous `checks.json`, so a bad week can't take back an earlier confirmation either.
- `courses_basis` (the Restaurant Week course rule) is set only by the importer; a research row naming it is refused. The page also hides any Deal past 30 days on its own, in case the weekly rebuild didn't run.
- **Home-screen app**: `docs/app.webmanifest` and `docs/icons/` (plain PNGs, no service worker, so the page always loads fresh data). The page's Content-Security-Policy needs `manifest-src 'self'`, or `default-src 'none'` blocks the manifest; `tests/test_home_screen.py` checks both.
- `docs/data.json` changes on every build (its `generated_at`). That's expected.
- **Do not read into context:** `data/geo/nyc_nta_2020.geojson` (2.4 MB), `docs/subway.json`, `docs/vendor/`. Inspect them with `python -c`.

## Check your work end to end

Run the `verify` skill first (`node .claude/skills/verify/verify.mjs`, ~2 s, offline): it runs the real build on made-up restaurants, then opens the real page and uses it. Expect `VERIFY PASSED`. What to build, how it should look and what is worth protecting: `docs/PRODUCT.md`, `docs/DESIGN.md`, `docs/SECURITY.md`.

## Before you finish any task

1. `python -m pytest -q` -> `132 passed` (more if you added tests).
2. `python scripts/build.py` -> exits 0. Read the counts. Out of season, expect `no Restaurant Week season running: 1`.
3. `git diff --stat` -> only intended files, plus `docs/data.json`, `docs/links.json` and `data/recheck_list.md`.

## Lessons from past mistakes

When a review finds a mistake that could happen again, the fix PR adds a test for it. If a test can't catch it, the PR adds one line here instead. Keep this list short, and drop a line once a test covers it.

- Dates are New York's. CI runs in UTC, where it is already tomorrow from 7 pm (8 pm in summer). Use `new_york_today()`, never `date.today()` (#23).
- A free outside service can change without notice: the old map tiles started printing "API KEY REQUIRED". Look at the live map, not only at a green build (#18).

## Model routing

Safe for Sonnet: adding confirmed Set Menus, docs, site styling, tests, running the free commands. Escalate to Opus: `deal_verdict`, freshness, Recheck classification, the rankings join, the Restaurant Week import rules, and anything that contradicts an ADR or an owner decision.

## Secrets

The Google Places key lives in the `GOOGLE_PLACES_KEY` environment variable or in `scripts/config.py`, which is gitignored (copy `scripts/config.example.py`). Never commit it, print it, or paste it anywhere.
