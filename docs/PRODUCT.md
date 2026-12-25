# Product principles

What NYC Deals is for, and how to choose when two good options conflict. The words are defined in `GLOSSARY.md`; the reasons are in `docs/adr/`.

Lines marked **(inferred)** were read from the code and history, not from anything the owner wrote. Owner: correct or delete them.

## Who it is for

Someone in New York who wants to eat or drink well for less, tonight or this week. The page answers three questions:

1. What is cheap enough to count, near me, on the day I'm going?
2. Is the offer still real?
3. Is the place any good?

## Principles

1. **Proof or it isn't listed.** Every row links to the restaurant's own page or, for a Restaurant Week row with no menu link, to the program's listing. A roundup finds candidates and proves nothing.
2. **Old means gone.** A row nobody has confirmed in 30 days leaves the site by itself, even if the weekly job never ran.
3. **The price is what you would pay.** Count a supplement you can't avoid. Count a minimum order. Before tax and tip.
4. **Unknown is not zero.** A missing borough, location, course count or closing time is shown as unknown or left out, never guessed.
5. **Cheap and good are two facts.** Rankings from the other sites sit side by side and are never blended into one score.
6. **An unreachable page is not a changed page.** A bad week for the network takes no row away early.
7. **Say what was left out.** The build prints every reason and every count.
8. **Free to run.** No server, no database. A billed lookup happens only with the owner's OK for that run.

## Owner's calls

Change these only when the owner says so.

- The caps: $45 lunch, $75 dinner, none yet for brunch, so brunch is never a Deal.
- 30 days to stale.
- No price cap on happy hours; the page opens on $10 or less.
- Savings shown only for Restaurant Week, and only verified ones.
- Every `lookup_places.py --spend` run.

## Out of scope

- Booking, ordering or accounts.
- Offers that say only "$2 off" or "half price", with no price to compare.
- Its own ratings or reviews. **(inferred)**
- Restaurants outside New York City. **(inferred)**
