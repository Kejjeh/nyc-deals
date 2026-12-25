---
name: verify
description: Prove that a change to NYC Deals works end to end, from the data files to the running page. Use after any change to deals/, scripts/build.py, data/ or docs/ (index.html, app.js, family.js), before opening or merging a PR, when reviewing someone else's PR, and whenever you are about to say that the site works.
---

# Verify NYC Deals

`python -m pytest` checks the rules one function at a time. Nothing there loads the page, so a renamed control, a stale filter or a list that never fills passes all of it. This does load it.

## 1. Build and use the site offline (about 2 seconds)

```bash
node .claude/skills/verify/verify.mjs
```

It runs the real `scripts/build.py --local` on a few made-up restaurants and made-up copies of the other sites, in a scratch copy, and opens the real `index.html` on what that wrote. One of those sites has lost too many places and one is missing, so the build has to refuse them and keep the last badges. It reads the cards, uses every filter, follows a link from another site, opens both maps, takes the data away, and lets the page go a month without a rebuild. Then it opens the page on the committed `docs/data.json`. The clock is set to a Wednesday evening in New York that is already Thursday elsewhere.

Pass: the last line is `VERIFY PASSED`. Exit 2 means a tool is missing; the message says which and how to get it.

When it fails, decide which of the two is wrong before editing either:

- **The site:** fix it.
- **The expectation,** because behaviour was meant to change: work the new answer out by hand from the rows in `world.mjs`. Never copy what the page printed.

The other sites are read from folders here, not from the web, so the run does not prove that their live addresses still answer.

If your change adds a filter, a field or an address the page reads, add it to `world.mjs` and `verify.mjs` in the same PR. An address the run doesn't know fails it and is named.

## 2. Run the tests

`python -m pytest -q`

## 3. Look at it, for anything visible

Step 1 has no layout engine. It cannot see CSS, dark mode, map tiles, Google's own map or whether the page's Content-Security-Policy blocks something. It never hovers over a map dot. For a change to markup, styles or the policy, open the page in whatever real browser this session has.

- `python -m http.server -d docs 8000`, then `http://localhost:8000/`. The other sites' badges need the live site, so expect four 404s here.
- Check a wide window and a phone width (375x812), List and Map, light and dark.
- If the browser can't reach localhost, look at the live site after the merge and say that is what you did.

## 4. Report

Say which steps ran, on which commit, and paste the last lines of step 1. Name anything you didn't check, such as "no real browser here, so layout is unchecked". A step you skipped is not a pass.
