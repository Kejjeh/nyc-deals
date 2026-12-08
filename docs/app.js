// NYC Deals site. Pure functions are exported for tests/js; the DOM code runs only in a browser.

export const DAY_ORDER = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
const DAY_NAMES = { mon: "Mon", tue: "Tue", wed: "Wed", thu: "Thu", fri: "Fri", sat: "Sat", sun: "Sun" };

/** "Mon–Fri, Sun": runs of three or more days collapse into a range. */
export function formatDays(days) {
  const idx = DAY_ORDER.map((d) => days.includes(d));
  const parts = [];
  for (let i = 0; i < 7; ) {
    if (!idx[i]) { i++; continue; }
    let j = i;
    while (j + 1 < 7 && idx[j + 1]) j++;
    const run = DAY_ORDER.slice(i, j + 1).map((d) => DAY_NAMES[d]);
    parts.push(run.length >= 3 ? `${run[0]}–${run[run.length - 1]}` : run.join(", "));
    i = j + 1;
  }
  return parts.join(", ");
}

export function money(x) {
  return Number.isInteger(x) ? `$${x}` : `$${x.toFixed(2)}`;
}

/** The weekday of a Date in New York, as "mon".."sun". */
export function nycWeekday(now = new Date()) {
  const name = now.toLocaleDateString("en-US", { weekday: "short", timeZone: "America/New_York" }).toLowerCase();
  return name.slice(0, 3);
}

/** New York's date as "YYYY-MM-DD". */
export function nycIsoDate(now = new Date()) {
  const parts = new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit" })
    .formatToParts(now).reduce((o, p) => ({ ...o, [p.type]: p.value }), {});
  return `${parts.year}-${parts.month}-${parts.day}`;
}

/** Is a Deal's Checked On within the window on `todayIso`? The build drops stale Deals; this
 * also drops them from a page that has not been rebuilt since (the weekly job did not run). */
export function isFresh(deal, todayIso, staleAfterDays) {
  const days = (Date.parse(`${todayIso}T00:00:00Z`) - Date.parse(`${deal.checked_on}T00:00:00Z`)) / 86400000;
  return days <= staleAfterDays;
}

/** Does a Deal pass the filters? `day` may be "any", "today" or a day code. */
export function matches(deal, f, today) {
  if (f.kind === "happy_hours" || f.day === "now") return false;  // "now" is about Happy Hour times
  if (f.meal !== "any" && deal.meal !== f.meal) return false;
  const day = f.day === "today" ? today : f.day;
  if (day !== "any" && !deal.days.includes(day)) return false;
  if (f.borough !== "any" && deal.borough !== f.borough) return false;
  if (f.maxPrice != null && deal.deal_price > f.maxPrice) return false;
  return true;
}

export function boroughs(...lists) {
  return [...new Set(lists.flat().map((d) => d.borough).filter(Boolean))].sort();
}

/** The Deals a `#place=<place_id>` link asks for: that restaurant's only, or all when none is asked. */
export function forPlace(deals, placeId) {
  return placeId ? deals.filter((d) => d.place_id === placeId) : deals;
}

/** Badges family.js knows for a Deal (its health grade, say) that its own Rankings don't already show. */
export function familyBadges(family, links, d) {
  if (!family || !links || !d.place_id) return [];
  const own = ["deal", "happy_hour", ...(d.rankings || []).map((r) => r.key)];
  return family.badgesFor(links, d.place_id, own);
}

/** The price line: Deal Price, with any required supplement spelled out. Empty when it would only repeat the price. */
export function priceLine(d) {
  if (!d.required_supplements && d.courses == null) return "";
  const per = d.price_per_course == null ? "" : ` · ${money(Math.round(d.price_per_course * 100) / 100)} a course`;
  const courses = d.courses == null ? "" : ` · ${d.courses} courses`;
  const supp = d.required_supplements ? ` (${money(d.price)} + ${money(d.required_supplements)} required)` : "";
  return `${money(d.deal_price)}${supp}${courses}${per}`;
}

// ---------------------------------------------------------------- Happy Hours (ADR 0004)

/** "16:30" -> "4:30pm", "12:00" -> "12pm". */
export function formatTime(hhmm) {
  const [h, m] = hhmm.split(":").map(Number);
  const suffix = h < 12 ? "am" : "pm";
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return `${h12}${m ? `:${String(m).padStart(2, "0")}` : ""}${suffix}`;
}

/** "4–6pm", "4:30pm–1am", "until 7pm", "from 10pm", "all day". Null start is opening, null end is close. */
export function windowText(h) {
  if (h.start == null && h.end == null) return "all day";
  if (h.start == null) return `until ${formatTime(h.end)}`;
  if (h.end == null) return `from ${formatTime(h.start)}`;
  const a = formatTime(h.start), b = formatTime(h.end);
  const sameHalf = a.slice(-2) === b.slice(-2);
  return `${sameHalf ? a.slice(0, -2) : a}–${b}`;
}

/** New York's weekday and wall-clock "HH:MM". */
export function nycNow(now = new Date()) {
  const hhmm = now.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", hourCycle: "h23", timeZone: "America/New_York" });
  return { day: nycWeekday(now), time: hhmm };
}

/** Is a Happy Hour on at `day` and `time` ("HH:MM")? A window whose end is before its start runs past
 * midnight, so 00:30 on Saturday is inside Friday's 22:00–01:00. Unknown opening or closing times
 * count as open: the page says "if open". */
export function inWindow(h, day, time) {
  const prev = DAY_ORDER[(DAY_ORDER.indexOf(day) + 6) % 7];
  const wraps = h.start != null && h.end != null && h.end < h.start;
  if (wraps) return (h.days.includes(day) && time >= h.start) || (h.days.includes(prev) && time < h.end);
  if (!h.days.includes(day)) return false;
  return (h.start == null || time >= h.start) && (h.end == null || time < h.end);
}

/** Does a Happy Hour pass the filters? Day may be "any", "today", "now" or a day code. A meal filter
 * (lunch, dinner, brunch) is about Set Menus, so it hides Happy Hours. `hhMax` tests the cheapest Offer;
 * the Set Menu price filter (`maxPrice`) does not apply here. */
export function matchesHappyHour(h, f, now) {
  if (f.kind === "deals") return false;
  if (f.meal !== "any") return false;
  if (f.day === "now") { if (!inWindow(h, now.day, now.time)) return false; }
  else {
    const day = f.day === "today" ? now.day : f.day;
    if (day !== "any" && !h.days.includes(day)) return false;
  }
  if (f.borough !== "any" && h.borough !== f.borough) return false;
  if (f.hhMax != null && h.cheapest > f.hhMax) return false;
  return true;
}

/** "Oysters, each $1 · Margarita $10": every Offer at its happy hour price. */
export function offersLine(h) {
  return h.offers.map((o) => `${o.item} ${money(o.price)}`).join(" · ");
}

// ---------------------------------------------------------------- browser only
if (typeof document !== "undefined") {
  const $ = (id) => document.getElementById(id);
  const state = { kind: "all", meal: "any", day: "any", borough: "any", maxPrice: null, hhMax: 10, data: null, place: null, family: null };
  // A link from another of the owner's sites opens one restaurant: #place=<place_id> (family.js).
  const readPlace = () => { state.place = globalThis.Family ? globalThis.Family.placeFromHash(location.hash) : null; };
  const fmtDate = (s) => new Date(s + "T12:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });

  function text(tag, cls, value) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    n.textContent = value;
    return n;
  }

  function card(d) {
    const li = document.createElement("li");
    li.className = "deal";
    const head = document.createElement("div");
    head.className = "deal-head";
    head.append(text("h3", "", d.restaurant), text("span", "price", money(d.deal_price)));
    li.append(head);
    const where = [d.neighborhood, d.borough].filter(Boolean).join(", ") || "Neighborhood unknown";
    li.append(text("p", "meta", `${d.meal[0].toUpperCase() + d.meal.slice(1)} · ${formatDays(d.days)} · ${where}`));
    const line = priceLine(d);
    if (line) li.append(text("p", "line", line));
    const more = familyBadges(globalThis.Family, state.family, d);
    if (d.rankings.length || more.length || d.source === "restaurant_week") {
      const badges = document.createElement("div");
      badges.className = "badges";
      if (d.source === "restaurant_week") badges.append(text("span", "badge rw", "Restaurant Week"));
      for (const r of [...d.rankings, ...more]) {
        const a = document.createElement("a");
        a.className = "badge"; a.href = r.url; a.rel = "noopener"; a.textContent = r.label; a.title = r.site;
        badges.append(a);
      }
      li.append(badges);
    }
    if (d.saving_usd != null) li.append(text("p", "saving", `About ${money(d.saving_usd)} less than ordering the same meal off the regular menu (checked by nyc-restaurants).`));
    if (d.notes) li.append(text("p", "note", d.notes));
    const proof = document.createElement("p");
    proof.className = "proof";
    const a = document.createElement("a");
    a.href = d.proof_url; a.rel = "noopener"; a.textContent = "the menu";
    proof.append(`Checked ${fmtDate(d.checked_on)} against `, a);
    li.append(proof);
    return li;
  }

  function badgeRow(rankings) {
    const badges = document.createElement("div");
    badges.className = "badges";
    for (const r of rankings) {
      const a = document.createElement("a");
      a.className = "badge"; a.href = r.url; a.rel = "noopener"; a.textContent = r.label; a.title = r.site;
      badges.append(a);
    }
    return badges;
  }

  function hhCard(h) {
    const li = document.createElement("li");
    li.className = "deal hh";
    const head = document.createElement("div");
    head.className = "deal-head";
    head.append(text("h3", "", h.restaurant), text("span", "price", `from ${money(h.cheapest)}`));
    li.append(head);
    const where = [h.neighborhood, h.borough].filter(Boolean).join(", ") || "Neighborhood unknown";
    const at = h.where ? ` · ${h.where}` : "";
    li.append(text("p", "meta", `Happy hour · ${formatDays(h.days)}, ${windowText(h)}${at} · ${where}`));
    li.append(text("p", "line offers", offersLine(h)));
    const badges = [...h.rankings, ...familyBadges(globalThis.Family, state.family, h)];
    if (badges.length) li.append(badgeRow(badges));
    if (h.notes) li.append(text("p", "note", h.notes));
    const proof = document.createElement("p");
    proof.className = "proof";
    const a = document.createElement("a");
    a.href = h.proof_url; a.rel = "noopener"; a.textContent = "the restaurant's page";
    proof.append(`Checked ${fmtDate(h.checked_on)} against `, a);
    li.append(proof);
    return li;
  }

  function render() {
    const now = nycNow();
    const deals = forPlace(state.data.deals, state.place);
    const hours = forPlace(state.data.happy_hours, state.place);
    const shown = deals.filter((d) => matches(d, state, now.day));
    const shownHH = hours.filter((h) => matchesHappyHour(h, state, now));
    $("count").textContent = `${shown.length} of ${state.data.deals.length} Deals · ${shownHH.length} of ${state.data.happy_hours.length} Happy Hours`;
    if (state.place) {
      const all = document.createElement("a");
      all.href = "#"; all.textContent = "Show everything";
      $("count").append(" for the restaurant you followed a link to · ", all);
    }
    $("list").replaceChildren(...shown.map(card));
    $("hh-list").replaceChildren(...shownHH.map(hhCard));
    $("deals-head").hidden = shown.length === 0;
    $("hh-head").hidden = shownHH.length === 0;
    const total = state.data.deals.length + state.data.happy_hours.length;
    $("none").hidden = shown.length + shownHH.length > 0 || total === 0;
    $("empty").hidden = total > 0;
  }

  async function start() {
    try {
      const res = await fetch("data.json", { cache: "no-store" });
      if (!res.ok) throw new Error(String(res.status));
      state.data = await res.json();
      const todayIso = nycIsoDate();
      state.data.deals = state.data.deals.filter((d) => isFresh(d, todayIso, state.data.stale_after_days));
      state.data.happy_hours = (state.data.happy_hours || []).filter((h) => isFresh(h, todayIso, state.data.stale_after_days));
    } catch (e) {
      $("empty").hidden = false;
      $("empty").textContent = "The list could not be loaded. Try again in a minute.";
      return;
    }
    const caps = state.data.caps;
    $("rule").textContent = `A Deal is a fixed-price menu of two or more courses at or under ${money(caps.lunch)} for lunch or ${money(caps.dinner)} for dinner, before tax and tip, counting any supplement you can't avoid. Every Deal links to the restaurant's own menu and drops off if nobody has confirmed it in ${state.data.stale_after_days} days. Happy hours are checked the same way; the list opens on those with something at ${money(state.data.happy_hour_prices.default)} or less.`;
    $("updated").textContent = `Updated ${fmtDate(state.data.today)}`;
    const sel = $("borough");
    for (const b of boroughs(state.data.deals, state.data.happy_hours)) sel.append(new Option(b, b));
    state.hhMax = state.data.happy_hour_prices.default;
    $("hhmax").value = String(state.hhMax);
    $("hhmax").addEventListener("change", (e) => { state.hhMax = e.target.value === "any" ? null : Number(e.target.value); render(); });
    $("kind").addEventListener("change", (e) => { state.kind = e.target.value; render(); });
    $("meal").addEventListener("change", (e) => { state.meal = e.target.value; render(); });
    $("day").addEventListener("change", (e) => { state.day = e.target.value; render(); });
    sel.addEventListener("change", (e) => { state.borough = e.target.value; render(); });
    $("max").addEventListener("change", (e) => { state.maxPrice = e.target.value === "any" ? null : Number(e.target.value); render(); });
    readPlace();
    addEventListener("hashchange", () => { readPlace(); render(); });
    render();
    // Other sites' badges not in the Rankings, such as the health grade (family.js). Extra, never required.
    if (globalThis.Family) globalThis.Family.loadLinks().then((links) => { state.family = links; if (links) render(); });
  }

  start();
}
