# Handoff

## State (2026-11-22)

Built from the design session of 2026-11-21/22 (decisions in `GLOSSARY.md` and `docs/adr/`). 56 tests pass. `data/set_menus.json` is empty, and no Restaurant Week season is running, so the site shows its empty state. `data/rankings.json` was built from the local checkouts on 2026-11-22. Counts:

| Source | Badges | Left out |
|---|---|---|
| Omakase omakase | 174 | 15 untrusted Google matches |
| Omakase italian | 145 | 7 untrusted Google matches |
| NYC Eats | 9,588 | none |
| NYC award roster | 524 | 541 no award, 180 no place_id, 121 closed, 54 sharing 27 place_ids |

Not yet on GitHub: no remote, no Pages, and the weekly Action has never run.

## Happy Hours (2026-12-08)

Later that day the owner lifted the $10 listing rule: every happy hour with published prices is listed, and the page filters by its cheapest item, opening on $10 or less (ADR 0004, amended).

Added as a second category (ADR 0004). 17 rows for 13 restaurants are in `data/happy_hours.json`, each checked by Claude against the restaurant's own page on 2026-12-08 (WebFetch; the cloud network can't fetch those pages directly, so no Proof fingerprint is stored yet). 13 have place_ids from NYC Eats via `match_places.py`; Mezze on the River, Beckett's (2 rows) and Conwell Coffee & Cocktail Hall need the billed `lookup_places.py --spend` (3 lookups, about $0.10), with the owner's OK.

Checked and left out: Maison Premiere (its site says the oyster happy hour is not offered), The Lions Bar and Golden HOF (happy hour only as an image), La Nacional (PDF prices can't be matched to items), Paris Cafe (no days), Felice and Fresh Salt (no prices), Mad Dog & Beans (page doesn't say which of its two locations).

Bronx (added later the same day): Royal Fusion, Bronx Alehouse and Suyo Gastrofusion. Suyo also needs `lookup_places.py --spend` (4 lookups in all, about $0.13). Checked and left out in the Bronx: Charlie's Bar & Kitchen and iNine Bistro (times or prices missing from their own pages), The Bronx Public (no times), Hacienda Agave (no times in its PDF), Rosa's at Park (a week-by-week calendar, no prices), Clinton Hall Bronx, Beatstro, City Island Lobster House, Rambling House, An Beal Bocht, Tin Marín, Talavera Cantina, Sobro Garden, Maisonetta and Zero Otto Nove (no happy hour on their sites), Casa Del Mar (its domain is no longer the restaurant's).

Next: the owner opens each proof_url and runs `python scripts/recheck.py --accept <ids>` (until then the weekly Recheck lists them as "no baseline"). Run `research/Happy_Hours_Research_Prompt.md` monthly for more.

## Next, in order

1. **Owner:** create the public repo `Kejjeh/nyc-deals`, push, and turn on Pages from `main` / `docs`.
2. **Owner:** run `research/Deals_Research_Prompt.md` in a deep-research session. Check each candidate's Proof page, then add the confirmed ones to `data/set_menus.json`.
3. `python scripts/recheck.py --accept <ids>`, then `python scripts/lookup_places.py` (dry run), then `--spend` with the owner's OK (~$0.032 each). Then `python scripts/build.py`.
4. Watch the first weekly Recheck run. It commits to `main` and opens the "Recheck List" issue.

## Open owner decisions

- **Brunch cap.** There is none, so no brunch menu is a Deal. The summer 2026 Restaurant Week export had 181 restaurants with brunch prices.
- **Program rules assumed for Restaurant Week**, worth confirming before the winter 2027 season:
  - weekday prices run Monday to Friday, with no Saturday;
  - every menu has 2 or more courses (the export has course counts for only 3 of 636).

## Known limits

- A Proof page that changes something unrelated to the menu (a new banner) shows as "changed" and goes on the Recheck List. The owner then re-accepts it.
- Rankings are as fresh as the last `build_rankings.py` run.
