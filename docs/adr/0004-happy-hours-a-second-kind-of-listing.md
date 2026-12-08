# 0004. Happy Hours, a second kind of listing

Date: 2026-12-08. Status: accepted (owner: "Happy hours: fold into nyc-deals as a second category. It has the same shape and audience", 2026-12-08; amended the same day: "Should we lift the dollar rule? Just add filters? 10, 15, 20, 25+").

## Context

The owner's other sites needed somewhere to put happy hours. They share this site's audience (cheap, good food in NYC) and its hardest problem (offers go stale and roundups are out of date: of the first roundup candidates checked, Maison Premiere's own site says its oyster happy hour "is not currently offered", and Trinity Place's own page gives different hours from the roundup that listed it). A Happy Hour is not a Set Menu, so it can't be a Deal under the Deal Cap.

## Decision

- A **Happy Hour** is its own record (`deals/happy_hour.py`) in its own file, `data/happy_hours.json`: days, a `start` and `end` in New York "HH:MM" (null start means from opening, null end until close; an end before the start runs past midnight), a `where` (e.g. "bar only"), and **Offers**: each discounted item with its happy hour price and kind (`drink` or `food`). A place with two windows (weekday and Friday, or Monday all night) has two rows.
- **No price cap.** Every Happy Hour with at least one published price is listed. The page filters by its cheapest Offer: something $10, $15, $20 or $25 or less, or any ($25+), and **opens on $10** so the list still reads as cheap (owner decision, 2026-12-08; this replaced a $10 listing cap set earlier that day). A happy hour that only says "$2 off" or "half price" has no price to filter on, so the row needs at least one stated price; the rest goes in `notes`.
- Everything else is the Deal machinery, unchanged: Proof must be the restaurant's own page, `validate()` refuses a Discovery Source (happy hour roundups added: downtownny.com, opentable.com, amny.com, insidehook.com, metro.us, gayot.com), the weekly Recheck and `recheck.py --accept` cover both files, the 30-day stale rule applies, and the Recheck List names both. An id may appear only once across both files, because `data/checks.json` is keyed by id.
- Rankings attach by place_id, as for Deals (ADR 0002).
- **place_ids for free first.** `scripts/match_places.py` takes a place_id from NYC Eats' published data when exactly one NYC Eats row has the same building number, the same ZIP and a name at least 0.80 similar (containment counts). NYC Eats' ids are Google place_ids from its own trusted matches, so this is the same join without a billed call. It works for Set Menus too. What it can't match goes to the billed `lookup_places.py`, with the owner's OK as before.
- `docs/links.json` keeps its format and gains one site key, `happy_hour` ("Happy hour from $1"). `family.js` draws every key in `sites`, so the other sites show it with no change. A place with a Happy Hour is listed even when no other site knows it.
- The page shows both kinds, in two sections, with a Show filter (everything, set menus, happy hours), "Happy hour now" under Day, and its own happy hour price filter (the set menu price filter doesn't apply to happy hours). A meal filter (lunch, dinner, brunch) is about Set Menus and hides Happy Hours.

## Consequences

- Happy hours change more often than set menus, so expect more of them on the Recheck List.
- Many restaurants post happy hours only as an image or on Instagram. Those can't be checked by text and are left out.
- The seed rows (2026-12-08) were checked by Claude against each restaurant's own page, not yet by the owner, and have no stored Proof fingerprint. The first weekly Recheck lists them as "no baseline"; `recheck.py --accept <id>` stores the page.
