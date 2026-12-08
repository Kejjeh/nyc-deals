import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { boroughs, familyBadges, forPlace, formatDays, formatTime, inWindow, isFresh, matches, matchesHappyHour, money, nycIsoDate, nycNow,
  nycWeekday, offersLine, priceLine, windowText } from "../../docs/app.js";

const Family = createRequire(import.meta.url)("../../docs/family.js");

test("days read like a menu", () => {
  assert.equal(formatDays(["mon", "tue", "wed", "thu", "fri"]), "Mon–Fri");
  assert.equal(formatDays(["mon", "tue", "wed", "thu", "fri", "sun"]), "Mon–Fri, Sun");
  assert.equal(formatDays(["sat", "sun"]), "Sat, Sun");
  assert.equal(formatDays(["tue", "thu"]), "Tue, Thu");
});

const deal = { meal: "lunch", days: ["mon", "tue"], borough: "Manhattan", deal_price: 39 };
const any = { kind: "all", meal: "any", day: "any", borough: "any", maxPrice: null };

test("filters: meal, day, today, borough and price", () => {
  assert.ok(matches(deal, any, "wed"));
  assert.ok(!matches(deal, { ...any, meal: "dinner" }, "wed"));
  assert.ok(matches(deal, { ...any, day: "tue" }, "wed"));
  assert.ok(!matches(deal, { ...any, day: "today" }, "wed"));
  assert.ok(matches(deal, { ...any, day: "today" }, "mon"));
  assert.ok(!matches(deal, { ...any, borough: "Queens" }, "wed"));
  assert.ok(!matches(deal, { ...any, maxPrice: 30 }, "wed"));
  assert.ok(matches(deal, { ...any, maxPrice: 45 }, "wed"));
});

test("a deal with no borough only shows under All boroughs", () => {
  assert.ok(!matches({ ...deal, borough: null }, { ...any, borough: "Manhattan" }, "mon"));
  assert.deepEqual(boroughs([{ borough: "Queens" }, { borough: null }, { borough: "Brooklyn" }, { borough: "Queens" }]), ["Brooklyn", "Queens"]);
});

test("the price line spells out a required supplement and the per-course price", () => {
  assert.equal(priceLine({ deal_price: 49, price: 39, required_supplements: 10, courses: 3, price_per_course: 49 / 3 }),
    "$49 ($39 + $10 required) · 3 courses · $16.33 a course");
  assert.equal(priceLine({ deal_price: 60, price: 60, required_supplements: 0, courses: null, price_per_course: null }), "");
  assert.equal(priceLine({ deal_price: 30, price: 30, required_supplements: 0, courses: 2, price_per_course: 15 }), "$30 · 2 courses · $15 a course");
  assert.equal(money(12.5), "$12.50");
});

test("today is New York's day, not the viewer's", () => {
  // 03:00 UTC on Tuesday 2026-11-24 is still Monday evening in New York.
  assert.equal(nycWeekday(new Date("2026-11-24T03:00:00Z")), "mon");
});

test("a page not rebuilt for weeks still hides Deals past the window", () => {
  assert.ok(isFresh({ checked_on: "2026-10-23" }, "2026-11-22", 30));   // 30 days: shown
  assert.ok(!isFresh({ checked_on: "2026-10-22" }, "2026-11-22", 30));  // 31 days: hidden
  assert.equal(nycIsoDate(new Date("2026-11-24T03:00:00Z")), "2026-11-23");
});

test("a #place= link from another site shows that restaurant's Deals only", () => {
  const deals = [{ id: "a", place_id: "ChIJaaaaaaaaaa" }, { id: "b", place_id: "ChIJbbbbbbbbbb" }, { id: "c", place_id: null }];
  assert.deepEqual(forPlace(deals, "ChIJbbbbbbbbbb").map((d) => d.id), ["b"]);
  assert.equal(forPlace(deals, null).length, 3);
});

test("family.js reads a place_id from the hash and nothing else", () => {
  assert.equal(Family.placeFromHash("#place=ChIJ0yKXaB9awokR6WFqdEE9aBY"), "ChIJ0yKXaB9awokR6WFqdEE9aBY");
  assert.equal(Family.placeFromHash("#q=sushi&place=ChIJ0yKXaB9awokR6WFqdEE9aBY"), "ChIJ0yKXaB9awokR6WFqdEE9aBY");
  assert.equal(Family.placeFromHash("#place=<script>"), null);
  assert.equal(Family.placeFromHash("#q=sushi"), null);
  assert.equal(Family.placeFromHash(""), null);
});

test("family.js badges: other sites only, deep links on the family's origin only", () => {
  const links = {
    sites: {
      eats: { name: "NYC Eats", url: "https://kejjeh.github.io/nyc-eats/#place={place_id}" },
      roster: { name: "NYC award roster", url: "https://kejjeh.github.io/nyc-restaurants/#place={place_id}" },
      evil: { name: "Elsewhere", url: "https://example.com/#place={place_id}" },
    },
    places: { P1234567890: { eats: "NYC Eats score 4.50", roster: "Michelin star", evil: "x" } },
  };
  const got = Family.badgesFor(links, "P1234567890", ["eats"]);
  assert.deepEqual(got, [{ key: "roster", site: "NYC award roster", label: "Michelin star",
                           url: "https://kejjeh.github.io/nyc-restaurants/#place=P1234567890" }]);
  assert.deepEqual(Family.badgesFor(links, "unknown_place", []), []);
  assert.deepEqual(Family.badgesFor(null, "P1234567890", []), []);
});

test("family.js: a missing or broken index is null, never an error", async () => {
  assert.equal(await Family.loadLinks(async () => ({ ok: false })), null);
  assert.equal(await Family.loadLinks(async () => { throw new Error("offline"); }), null);
  assert.equal(await Family.loadLinks(async () => ({ ok: true, json: async () => ({ nope: 1 }) })), null);
  const ok = { sites: {}, places: {} };
  assert.deepEqual(await Family.loadLinks(async () => ({ ok: true, json: async () => ok })), ok);
});

// ---------------------------------------------------------------- Happy Hours (ADR 0004)

const hh = { days: ["mon", "tue", "wed", "thu", "fri"], start: "16:00", end: "18:00", borough: "Brooklyn", cheapest: 6,
  offers: [{ item: "Beer", price: 6, kind: "drink" }, { item: "Oysters, each", price: 1.5, kind: "food" }] };

test("happy hour times read like a menu", () => {
  assert.equal(formatTime("16:30"), "4:30pm");
  assert.equal(formatTime("12:00"), "12pm");
  assert.equal(formatTime("00:00"), "12am");
  assert.equal(windowText(hh), "4–6pm");
  assert.equal(windowText({ start: "11:00", end: "18:30" }), "11am–6:30pm");
  assert.equal(windowText({ start: null, end: "19:00" }), "until 7pm");
  assert.equal(windowText({ start: "22:00", end: null }), "from 10pm");
  assert.equal(windowText({ start: null, end: null }), "all day");
  assert.equal(offersLine(hh), "Beer $6 · Oysters, each $1.50");
});

test("happy hour now: inside the window on its days only, end not included", () => {
  assert.ok(inWindow(hh, "mon", "16:00"));
  assert.ok(inWindow(hh, "fri", "17:59"));
  assert.ok(!inWindow(hh, "fri", "18:00"));
  assert.ok(!inWindow(hh, "sat", "17:00"));
  assert.ok(inWindow({ ...hh, start: null }, "mon", "12:00"));  // "until 6pm": on, if open
  assert.ok(inWindow({ ...hh, start: null, end: null }, "mon", "23:00"));
});

test("a late window runs past midnight into the next day", () => {
  const late = { days: ["fri"], start: "22:00", end: "01:00" };
  assert.ok(inWindow(late, "fri", "23:30"));
  assert.ok(inWindow(late, "sat", "00:30"));
  assert.ok(!inWindow(late, "sat", "01:00"));
  assert.ok(!inWindow(late, "fri", "00:30"));  // that is Thursday night's, and Thursday has none
});

test("filters: kind, meal, day, now, borough and price on happy hours", () => {
  const monAt5 = { day: "mon", time: "17:00" };
  assert.ok(matchesHappyHour(hh, any, monAt5));
  assert.ok(!matchesHappyHour(hh, { ...any, kind: "deals" }, monAt5));
  assert.ok(matchesHappyHour(hh, { ...any, kind: "happy_hours" }, monAt5));
  assert.ok(!matchesHappyHour(hh, { ...any, meal: "lunch" }, monAt5));
  assert.ok(matchesHappyHour(hh, { ...any, day: "now" }, monAt5));
  assert.ok(!matchesHappyHour(hh, { ...any, day: "now" }, { day: "mon", time: "19:00" }));
  assert.ok(!matchesHappyHour(hh, { ...any, day: "sat" }, monAt5));
  assert.ok(matchesHappyHour(hh, { ...any, day: "today" }, monAt5));
  assert.ok(!matchesHappyHour(hh, { ...any, borough: "Queens" }, monAt5));
  assert.ok(matchesHappyHour(hh, { ...any, hhMax: 10 }, monAt5));
  assert.ok(!matchesHappyHour({ ...hh, cheapest: 12 }, { ...any, hhMax: 10 }, monAt5));
  assert.ok(matchesHappyHour({ ...hh, cheapest: 12 }, { ...any, hhMax: 15 }, monAt5));
  assert.ok(matchesHappyHour({ ...hh, cheapest: 30 }, { ...any, hhMax: null }, monAt5));  // "Any ($25+)"
  assert.ok(matchesHappyHour({ ...hh, cheapest: 30 }, { ...any, maxPrice: 10 }, monAt5));  // the set menu price filter doesn't apply
});

test("set menus hide under Happy hours and under Happy hour now", () => {
  assert.ok(!matches(deal, { ...any, kind: "happy_hours" }, "mon"));
  assert.ok(!matches(deal, { ...any, day: "now" }, "mon"));
  assert.ok(matches(deal, { ...any, kind: "deals" }, "mon"));
});

test("boroughs come from both lists", () => {
  assert.deepEqual(boroughs([{ borough: "Queens" }], [{ borough: "Brooklyn" }, { borough: null }]), ["Brooklyn", "Queens"]);
});

test("now is New York's day and clock", () => {
  // 03:30 UTC on Tuesday 2026-12-08 is 10:30pm Monday in New York.
  assert.deepEqual(nycNow(new Date("2026-12-08T03:30:00Z")), { day: "mon", time: "22:30" });
});

test("a Deal shows family badges its Rankings don't already carry, such as the health grade", () => {
  const links = {
    sites: {
      eats: { name: "NYC Eats", url: "https://kejjeh.github.io/nyc-eats/#place={place_id}" },
      deal: { name: "NYC Deals", url: "https://kejjeh.github.io/nyc-deals/#place={place_id}" },
      grade: { name: "NYC health grades", url: "https://kejjeh.github.io/nyc-health-grades/#place={place_id}" },
    },
    places: { ChIJ0Zb6HANZwokRnGIntPyqjLQ: { eats: "NYC Eats score 4.50", deal: "$45 lunch", grade: "Health grade A" } },
  };
  const d = { place_id: "ChIJ0Zb6HANZwokRnGIntPyqjLQ", rankings: [{ key: "eats", label: "NYC Eats score 4.50" }] };
  assert.deepEqual(familyBadges(Family, links, d).map((b) => b.label), ["Health grade A"]);
  assert.deepEqual(familyBadges(Family, null, d), []);
  assert.deepEqual(familyBadges(Family, links, { ...d, place_id: null }), []);
});
