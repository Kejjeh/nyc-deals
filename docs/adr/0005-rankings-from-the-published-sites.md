# 0005. Rankings are read from what the other sites publish, on every build

Date: 2026-12-25. Status: accepted. Replaces the "local checkouts" part of ADR 0002; its join rules stand.

## Context

`scripts/build_rankings.py` read checkouts of the other repos on the owner's PC and committed `data/rankings.json`. Nobody ran it after 2026-12-07. By 2026-12-25, 794 of 877 pizza labels, 90 of 128 ramen, 52 of 88 dim sum and all 48 bagel labels were wrong, and 98 newer bagel places had none. Those labels go out in `docs/links.json`, so every site of the family showed them.

ADR 0002 needed the checkouts because the other sites did not publish their place_ids. Since ADR 0003 they do, trusted matches only.

## Decision

- `scripts/build.py` reads the eight files the sites serve to their own pages (`deals/family.py`, `SOURCES`) each time it runs. The weekly Action already runs it, so Rankings refresh every Monday with no PC, key or billed call.
- `scripts/build_rankings.py` and `data/rankings.json` are gone. `--local DIR` reads repo-named checkouts instead of the web, for work without network.
- A source that can't be read, or has lost more than 20% of the places it had, keeps the badges of the `docs/links.json` already published. The other sources still refresh. The run prints a warning and the Recheck List issue says which source and why. `--allow-shrink` accepts a list that really got smaller.

## Consequences

- Rankings are at most a week behind the sites they come from. How fresh those are is each site's own matter.
- A kept source has no badge for a place that only that source knew last week; it is back at the next good read.
