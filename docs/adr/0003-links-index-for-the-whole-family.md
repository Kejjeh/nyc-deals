# 0003. A published Links index, so every site can link to the others by place_id

Date: 2026-12-06. Status: accepted (owner, in the "how the repos fit together" thread: "Yes" to making this repo's place_id index the shared lookup).

## Context

ADR 0002 built the only join across the owner's sites: `data/rankings.json`, every restaurant reduced to `{place_id: badges}`. Only this site used it. NYC Eats, the award roster and the Omakase lists could not say "this restaurant is #12 on the omakase list" or "has a $65 Deal", and a name match finds only about 86% of the roster's award winners in NYC Eats.

## Decision

- `scripts/build.py` also writes `docs/links.json` (`deals/links.py`): `{sites: {key: {name, url}}, places: {place_id: {key: label}}}`. Site keys: `eats`, `roster`, `omakase`, `italian`, `deal`. Each URL is a template ending `#place={place_id}`.
- Only places that two or more sites know, or that have a Deal, are listed (656 on 2026-12-06, 63 KB). A place one site alone knows has nothing to link to.
- Every badge in `data/rankings.json` now carries its site `key` and a deep link. A badge without a known key fails the build rather than publishing an index with holes.
- Each site carries an identical copy of `docs/family.js` (copy-not-package): it reads `#place=` from the hash, fetches `/nyc-deals/links.json` (same origin, so `connect-src 'self'` holds), and draws the other sites' badges as links. When the index cannot be loaded, the site shows no badges and works as before.
- Each site opens the restaurant a `#place=<place_id>` link names. Here, that filters the list to that restaurant's Deals.
- Badges stay separate labels; nothing is combined (owner decision, 2026-11-22).

## Consequences

- The index is as fresh as the last `build_rankings.py` (local checkouts) and the weekly `build.py`. Deals in it refresh weekly; Rankings only when `build_rankings.py` is re-run.
- The roster and the Omakase lists need the place_id in their own published data to show badges and to open `#place=` links. Those are changes in those repos.

## Amendment, 2026-12-25: Rankings refresh weekly too

`build.py` now reads the Rankings from the published sites itself (ADR 0005), so the whole index refreshes weekly and `data/rankings.json` is gone.

## Amendment, 2026-12-08: more indexes in the same shape

A site that publishes its own index as `{site: {name, url}, places: {place_id: {label}}}` joins by one entry in `EXTRA` in `docs/family.js`. `loadLinks()` fetches `links.json` and every `EXTRA` index in parallel and merges each as one more site key, so each site's own badge code is unchanged. One that cannot be loaded is left out. The first is `grade`, the health inspection grade from Kejjeh/nyc-health-grades (`/nyc-health-grades/grades.json`). This page shows those badges next to a Deal's Rankings.

Amended 2026-12-25: `family.js` first reads `/nyc-food/family.json`, where the hub's daily build joins these indexes in a fifth of their size (nyc-food ADR 0003). When that can't be had it reads them itself, as above. So a change to `links.json` reaches the other sites' badges with the hub's next build, up to a day later.
