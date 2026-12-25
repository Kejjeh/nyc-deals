# Handoff

## State (2026-11-22)

Built from the design session of 2026-11-21/22 (decisions in `GLOSSARY.md` and `docs/adr/`). 56 tests pass. `data/set_menus.json` is empty, and no Restaurant Week season is running, so the site shows its empty state. Rankings on 2026-11-22:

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

Bronx (added later the same day): Royal Fusion, Bronx Alehouse and Suyo Gastrofusion. Suyo also needs `lookup_places.py --spend` (4 lookups in all, about $0.13). Checked and left out in the Bronx: Charlie's Bar & Kitchen and iNine Bistro (times or prices missing from their own pages), The Bronx Public (no times), Hacienda Agave (no times in its PDF), Clinton Hall Bronx, Beatstro, City Island Lobster House, Rambling House, An Beal Bocht, Talavera Cantina, Sobro Garden, Maisonetta and Zero Otto Nove (no happy hour on their sites), Casa Del Mar (its domain is no longer the restaurant's).

All 20 were accepted 2026-12-08 (PR 12).

### More happy hours near the owner (2026-12-08, second pass)

The owner lives in the Bronx, is often in Manhattan and sometimes in Brooklyn. Priority: 1) the Bronx, 2) Manhattan near the 1/2/3 or 4/5/6, 3) Brooklyn near the same lines. `scripts/find_happy_hours.py` crawled every NYC Eats restaurant's own site in those areas on the owner's PC (`research/candidates/`: Bronx 34 of 583 sites mention a happy hour, Manhattan within 400 m of a 1/2/3/4/5/6 station 465 of 2,356, Brooklyn 35 of 246). Claude added the ones whose own page gives days, times and prices: 69 rows (Bronx 15 rows for 10 restaurants, Brooklyn 10, Manhattan 44 for 37 restaurants). 66 got place_ids free from NYC Eats; The Rutherford has no building number in NYC Eats.

Rosa's at Park and Tin Marín, left out in the first pass, are in now: their food menu pages carry the happy hour. Bondi Sushi's site states one happy hour for the chain, so each of its 5 Manhattan locations has a row with that note.

Left out this pass: pages that are a dated week-by-week calendar (Wine:30, Mason Jar, Lupe's, Gosuke, Ryan Maguire's, Siena Cafe, Nacho Macho, Seven Sins), no prices (Mezcali, AperiBar, Cafe Luce, Lure Fishbar, Code Red's own times and prices are on two different pages, Sweet Catch, Yukka, Fiorentina), prices only as "$X off" (Handcraft, 5 Napkin, Emily, Bird in Hand), one page for several locations or another city (Olio e Più, Carnegie Diner), unclear price pairing (Mamasushi, Green Room PLG, Del Frisco's Grille). Third pass (same day): the remaining 129 Manhattan candidates were reviewed and 54 rows for 39 restaurants added (143 in all). Truncated pages were read with WebFetch (Leyla, Emporio, Bueno, Lucky Tiger). Radio Restaurant has no place_id (NYC Eats lists its address as "Inside Radio Hotel, ..."). Left out this pass: Bodrum (no days), Wolfe Tone's (its page gives three conflicting schedules), Mustang Harry's (two different times), White Oak Tavern (two different schedules), KRAAM (prices and times can't be paired), Casa Felix, Kashkaval Garden, Latitude 39, Park Ave Kitchen, Café Fleuri, Mezcali, Artesano, Osukaa and The Addison (no days or no prices), Shoo Shoo, Fumo and The Grey Dog (one page for several locations), Philippe Chow (DC page), Adrienne's (West Palm page), IKON (2-for-1, no price), and the dated weekly calendars (District Tap House, Zona Tribeca, Havana Social, The Warren, Bedford Falls, Home Kitchen, Fort Washington Public House, Cantina, Corner Social, Cafe Bloom).

Fourth pass (2026-12-08 evening): the Brooklyn crawl was widened to 800 m of the 1/2/3/4/5 (`research/candidates/brooklyn-12345-800m.json`: 57 of 453 sites mention a happy hour, 22 not seen before). 5 added: Belli, Xochitl (Boerum Hill), Black Forest (Smith St), Table 87 (Atlantic Ave), Carib-Soul BK. Samyan's happy hour is on a sites.google.com page, which `validate()` refuses as a Discovery Source. Left out: Olea (no prices on its page), Walter's and Emily ("half off"/"$ off" only), No. 7, Cafe Rue Dix, Medusa, Underhill, ippudo V (no times or prices). A web search of Brooklyn roundups found bars (Crown Inn, Branded Saloon, Plan B, Rockwell Place) whose own sites weren't findable; worth a look by hand. Beckett's was renamed to Beckett's Sports Bar, the name on its own site, and matched in a billed lookup with The Rutherford (2 calls, owner OK). Every happy hour now has a place_id.

Next: run `python scripts/recheck.py --accept <ids>` for any row whose proof isn't stored yet (on the owner's PC; the cloud can't reach restaurant sites). Run `research/Happy_Hours_Research_Prompt.md` or `find_happy_hours.py` monthly for more.

### Happy hours re-read (2026-12-24)

The December 21 Recheck marked 59 of 148 happy hours "changed" and could not reach one more. Claude re-read those pages (WebFetch, and Chrome for a few). 54 rows have a new Checked On: 50 still say the same, and The Clam, Leonetta, Foursome and Carib-Soul BK were corrected. The owner accepted these 54 once, on 2026-12-25; the rule in `GLOSSARY.md` (only an unchanged Recheck or the owner renews Checked On) stays, and issue 26 is still open. Six could not be confirmed and keep their old date, so they drop off the site 30 days after it: El Vez (2 rows), Dos Caminos Lexington (3) and Toast 125. The stored fingerprints were not touched (`recheck.py --accept` needs the owner's PC), so these rows stay on the Recheck List.

## Map (2026-12-08)

The page has a List / Map switch (remembered per browser). The map shows whatever the filters show, as dots (happy hours orange, set menus green) with a popup linking to the card (`#place=`) and the restaurant's page; a "Near me" button; and the subway in MTA colors, with a choice of all lines, only the 1 2 3 and 4 5 6, or none. Stations appear from zoom 13. Leaflet is vendored in `docs/vendor/`; tiles were CARTO's free basemap until 2026-12-09 (see below). `docs/subway.json` comes from the MTA's GTFS feed via `scripts/build_subway.py` (fall 2026 pick); rerun it when service changes. `data.json` now carries `lat`/`lng` (null when unknown).


### Free map tiles and the Google map (2026-12-09)

CARTO's free tiles began stamping "API KEY REQUIRED" on every tile in 2026, so the map looked broken. The free map now uses OpenStreetMap's own tiles (`tile.openstreetmap.org`: no key, light use with the attribution shown; the tile request sends the site's origin as Referer, as their policy asks; dark mode darkens the tiles with a CSS filter).

The map also has a Free map / Google / Side by side switch while the owner compares the two. Google's map runs in `docs/google-map.html` + `docs/google-map.js`, an iframe with its own Content-Security-Policy, so this page's policy only adds `frame-src 'self'`. The page sends it the dots, subway and fit with postMessage; a click comes back and shows the restaurant below the map. Those two files are the same in nyc-deals and nyc-eats: keep them identical. Until `KEY` in `google-map.js` is set, the Google side says it has no key. The key must be a browser key restricted to the Maps JavaScript API and the websites `https://kejjeh.github.io/*`, never the Places key. Dynamic Maps loads are free up to 10,000 a month per Google's pricing page, then billed; they happen in visitors' browsers, so the shared ledger can't count them: a daily quota on the key's map loads in the Cloud console is the guard.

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
- Rankings are read from the other sites on every build (ADR 0005), so at most a week behind them.
