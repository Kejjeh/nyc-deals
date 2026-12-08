# Monthly research prompt: NYC Happy Hours

Paste everything below the line into a deep-research session once a month. The output is a list of **candidates**. None goes on the site until its Proof page has been opened and its row added to `data/happy_hours.json` (ADR 0004).

---

Find restaurants and bars in New York City (all five boroughs) that currently run a **happy hour**: a recurring window of days and times in which listed drinks or food cost less.

**What counts**
- The happy hour is on the restaurant's **own** website or menu (a page, or a PDF it links to), as text. Roundups (Eater, The Infatuation, Time Out, Downtown Alliance, OpenTable, amNY, InsideHook, Yelp, Google) may lead you to it, but the restaurant's own page is the only Proof. Skip one shown only as an image or only on Instagram.
- It states its days and times, and at least one item with a happy hour price. The site lists every one with prices and filters by the cheapest item, opening on $10 or less.
- Roundups go stale: check that the restaurant's own page still shows it. Some say "not currently offered".

**Report, for each one** (one row per window: weekday and Friday hours are two rows)
- id (kebab-case, e.g. `clover-club-hh`), restaurant, street address with ZIP
- days (`mon`..`sun`), start and end as 24-hour `HH:MM` (null for "from opening" or "until close")
- where, if limited ("bar only", "dine-in only")
- offers: each item, its happy hour price in dollars, and `drink` or `food`. "$2 off" and "half price" go in notes, not offers. With a minimum order (6 oysters, 7 wings), the price is the whole minimum order, with the price each in the item: "6 oysters ($1.50 each, 6 minimum)", 9
- proof_url: the restaurant's own https page, exactly where the happy hour is shown
- discovered_via: the roundup that led you there, if any
- notes: anything a reader needs (holidays excluded, minimum order, conflicting times on the page)

Give the rows as JSON objects matching `data/happy_hours.json`, with seen_on and checked_on set to the date you opened the page.
