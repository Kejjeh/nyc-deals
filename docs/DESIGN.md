# Design principles

How NYC Deals should look and behave. What it is for is in `docs/PRODUCT.md`.

Lines marked **(inferred)** were read from the page and its code, not from anything the owner wrote. Owner: correct or delete them.

## Principles

1. **Price and name first.** They share the top line of every card. Days, place and proof follow in smaller text. **(inferred)**
2. **Best value on top.** Set menus sort by price per course. Happy hours sort by their cheapest item.
3. **Every card shows its proof and the date it was checked.**
4. **Read like a menu.** "Mon-Fri, 4-6pm" and "until 7pm", not codes or 24-hour times.
5. **Each filter means one thing.** The set menu price filter never touches happy hours, and the happy hour one never touches set menus.
6. **A link always lands on something.** A link from another site opens that one restaurant with every filter open. Leaving it puts the visitor's own filters back.
7. **An empty list explains itself.** "Nothing matches these filters" and "nothing confirmed right now" are different messages.
8. **Extras never block the list.** The other sites' badges, the map and Google's map can each fail, and the list still works.

## Always

- Days and times are New York's, whatever clock the visitor's computer has.
- Light and dark both work. The colours are the variables at the top of `docs/index.html`.
- Buttons are real buttons with `aria-pressed`. The count is announced when it changes.
- The map loads only when someone opens it. OpenStreetMap's credit stays visible.
- The view, map and subway choices are remembered on that device. **(inferred)**
- No framework and no build step for the page. Logic goes in pure functions in `docs/app.js`, tested in `tests/js`.
- Four files are shared copies: `docs/family.js`, `docs/google-map.html`, `docs/google-map.js` and `deals/google_ledger.py`. Keep them identical to the copies their headers name.
- A changed script gets a new `?v=` number in every file that loads it. **(inferred)**
