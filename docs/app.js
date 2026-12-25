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

const OPEN_FILTERS = { kind: "all", meal: "any", day: "any", borough: "any", maxPrice: null, hhMax: null };

/** The filters to show when the followed link changes. A link opens every filter, so a badge saying
 * "Happy hour from $12" never lands on an empty page under the opening $10 filter. `saved` holds the
 * visitor's own filters while a link is followed; they come back when it is left. */
export function filtersForPlace(current, placeId, saved) {
  if (placeId) return { filters: { ...OPEN_FILTERS }, saved: saved || current };
  return { filters: saved || current, saved: null };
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

// ---------------------------------------------------------------- Map
// Leaflet and the subway layer load only when the map is first opened (docs/vendor, docs/subway.json).

/** Rows the map can place: both coordinates known. A null coordinate is unknown, never 0,0. */
export function onMap(rows) {
  return rows.filter((r) => Number.isFinite(r.lat) && Number.isFinite(r.lng));
}

/** The lines the "Subway" choice asks for: "all", "123456" (the 1/2/3 and 4/5/6) or "off". */
export const SUBWAY_CHOICES = { all: null, "123456": ["1", "2", "3", "4", "5", "6"], off: [] };

/** Which map to show: the free one (OpenStreetMap), Google's, or both side by side. */
export const MAP_ENGINES = ["free", "google", "both"];

/** Where a map should look for these rows, and a key that changes only when that should change:
 * one restaurant up close, else the box around every row. Null with no rows. */
export function mapFit(placed, key) {
  if (!placed.length) return null;
  if (placed.length === 1) return { key, center: [placed[0].lat, placed[0].lng], zoom: 16 };
  const lats = placed.map((r) => r.lat), lngs = placed.map((r) => r.lng);
  return { key, bounds: [[Math.min(...lats), Math.min(...lngs)], [Math.max(...lats), Math.max(...lngs)]] };
}

/** The subway layer for a choice: the lines drawn and the stations shown, each station keeping only
 * the chosen routes. Routes are display names, so the S shuttles share one label. */
export function subwayLayer(subway, choice) {
  const only = SUBWAY_CHOICES[choice];
  if (!subway || (only && only.length === 0)) return { lines: [], stations: [] };
  const keep = (r) => !only || only.includes(r);
  const name = (r) => (subway.routes[r] ? subway.routes[r].name : r);
  const lines = subway.lines.filter((l) => keep(l.route)).map((l) => ({ ...l, color: subway.routes[l.route]?.color || "#808183" }));
  const stations = [];
  for (const s of subway.stations) {
    const routes = s.routes.filter(keep);
    if (routes.length) stations.push({ ...s, label: [...new Set(routes.map(name))].join(" ") });
  }
  return { lines, stations };
}

/** A map popup's text: name, price, when, and what's on offer. */
export function popupText(row) {
  if (row.offers) {
    return { title: row.restaurant, price: `Happy hour from ${money(row.cheapest)}`,
      when: `${formatDays(row.days)}, ${windowText(row)}${row.where ? ` · ${row.where}` : ""}`, detail: offersLine(row) };
  }
  return { title: row.restaurant, price: `${row.meal[0].toUpperCase() + row.meal.slice(1)} set menu ${money(row.deal_price)}`,
    when: formatDays(row.days), detail: priceLine(row) };
}

// ---------------------------------------------------------------- browser only
if (typeof document !== "undefined") {
  const $ = (id) => document.getElementById(id);
  const state = { kind: "all", meal: "any", day: "any", borough: "any", maxPrice: null, hhMax: 10, data: null, place: null, family: null,
    view: "list", subway: "all", engine: "free" };
  const VIEW_KEY = "nyc-deals.view", SUBWAY_KEY = "nyc-deals.subway", ENGINE_KEY = "nyc-deals.map";
  try {
    if (localStorage.getItem(VIEW_KEY) === "map") state.view = "map";
    if (MAP_ENGINES.includes(localStorage.getItem(ENGINE_KEY))) state.engine = localStorage.getItem(ENGINE_KEY);
    if (localStorage.getItem(SUBWAY_KEY) in SUBWAY_CHOICES) state.subway = localStorage.getItem(SUBWAY_KEY);
  } catch { /* storage blocked: defaults */ }
  // A link from another of the owner's sites opens one restaurant: #place=<place_id> (family.js).
  let savedFilters = null;   // the visitor's own filters, while a link is followed
  const readPlace = () => {
    const place = globalThis.Family ? globalThis.Family.placeFromHash(location.hash) : null;
    if (place === state.place) return;
    state.place = place;
    const { kind, meal, day, borough, maxPrice, hhMax } = state;
    const next = filtersForPlace({ kind, meal, day, borough, maxPrice, hhMax }, place, savedFilters);
    savedFilters = next.saved;
    Object.assign(state, next.filters);
    for (const id of ["kind", "meal", "day", "borough"]) $(id).value = state[id];
    $("max").value = String(state.maxPrice ?? "any");
    $("hhmax").value = String(state.hhMax ?? "any");
  };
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

  // ---------------------------------------------------------------- map (Leaflet, loaded on first open)
  const LEAFLET = "vendor/leaflet-1.9.4/";
  const NYC = [[40.70, -74.02], [40.88, -73.86]];
  const map = { ready: null, L: null, m: null, tiles: null, places: null, subway: null, subwayData: null, drawnSubway: null, fitKey: null, me: null };
  const gmap = { started: false, ready: false, last: null, rows: [] };
  let subwayLoad = null;
  const loadSubway = () => (subwayLoad ||= fetch("subway.json").then((r) => (r.ok ? r.json() : null)).catch(() => null)
    .then((sub) => { map.subwayData = sub; return sub; }));
  const shows = (engine) => state.engine === engine || state.engine === "both";

  function loadLeaflet() {
    if (map.ready) return map.ready;
    const css = document.createElement("link");
    css.rel = "stylesheet"; css.href = LEAFLET + "leaflet.css";
    document.head.append(css);
    const js = new Promise((ok, fail) => {
      const tag = document.createElement("script");
      tag.src = LEAFLET + "leaflet.js"; tag.onload = ok; tag.onerror = () => fail(new Error("leaflet"));
      document.head.append(tag);
    });
    map.ready = Promise.all([js, loadSubway()]).then(() => setUpMap());
    return map.ready;
  }

  function dark() {
    const t = document.documentElement.dataset.theme;
    return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  }

  function setUpMap() {
    const L = (map.L = globalThis.L);
    const m = (map.m = L.map("map", { zoomControl: true, attributionControl: true }).fitBounds(NYC));
    m.attributionControl.setPrefix('<a href="https://leafletjs.com" target="_blank" rel="noopener">Leaflet</a>');   // the credit, without its flag
    m.createPane("subway").style.zIndex = 350;   // under the restaurants (overlayPane is 400)
    // OpenStreetMap's own tiles: free, no key, for light use with the attribution shown (CARTO's began asking
    // for a key in 2026). Their policy wants the site's address in the Referer, which browsers send by default.
    map.tiles = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19, referrerPolicy: "strict-origin-when-cross-origin",
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors · Subway: MTA',
    }).addTo(m);
    map.subway = L.layerGroup().addTo(m);
    map.places = L.featureGroup().addTo(m);
    m.on("zoomend", () => drawSubway());
    m.on("locationfound", (e) => {
      if (map.me) map.me.remove();
      map.me = L.circleMarker(e.latlng, { radius: 7, color: "#fff", weight: 2, fillColor: "#2a7de1", fillOpacity: 1 }).addTo(m);
      $("near-me").disabled = false;
    });
    m.on("locationerror", () => { $("near-me").disabled = false; $("map-note").textContent = "Your location isn't available. Check the browser's permission for this site."; });
  }

  function drawSubway() {
    const L = map.L;
    const zoom = map.m.getZoom();
    const key = `${state.subway}|${zoom >= 13}`;
    if (map.drawnSubway === key) return;
    map.drawnSubway = key;
    map.subway.clearLayers();
    const { lines, stations } = subwayLayer(map.subwayData, state.subway);
    for (const l of lines) L.polyline(l.path, { pane: "subway", color: l.color, weight: 3, opacity: 0.85, interactive: false }).addTo(map.subway);
    if (zoom < 13) return;   // stations only when close enough to read them
    for (const s of stations) {
      const tip = document.createElement("span");
      tip.textContent = `${s.name} · ${s.label}`;
      L.circleMarker([s.lat, s.lng], { pane: "subway", radius: 3.5, color: "#1d1b17", weight: 1.5, fillColor: "#fff", fillOpacity: 1 })
        .bindTooltip(tip, { direction: "top", offset: [0, -4] }).addTo(map.subway);
    }
  }

  function popup(row) {
    const t = popupText(row);
    const box = document.createElement("div");
    box.className = "pop";
    box.append(text("strong", "", t.title), text("div", "pop-price", t.price), text("div", "", t.when));
    if (t.detail) box.append(text("div", "pop-detail", t.detail));
    const links = document.createElement("div");
    links.className = "pop-links";
    if (row.place_id) {
      const a = document.createElement("a");
      a.href = `#place=${encodeURIComponent(row.place_id)}`; a.textContent = "Details";
      a.addEventListener("click", () => setView("list"));
      links.append(a, " · ");
    }
    const proof = document.createElement("a");
    proof.href = row.proof_url; proof.rel = "noopener"; proof.target = "_blank"; proof.textContent = "Restaurant's page";
    links.append(proof);
    box.append(links);
    return box;
  }

  // ------------------------------------------------ Google's map (google-map.html in an iframe)
  function startGoogle() {
    if (gmap.started) return;
    gmap.started = true;
    addEventListener("message", (e) => {
      if (e.origin !== location.origin || e.source !== $("gmap").contentWindow || !e.data) return;
      const m = e.data;
      if (m.type === "gmap:ready") { gmap.ready = true; if (gmap.last) $("gmap").contentWindow.postMessage(gmap.last, location.origin); }
      if (m.type === "gmap:status") $("map-note").textContent = m.text;
      if (m.type === "gmap:located") {
        $("near-me").disabled = false;
        if (!m.ok) $("map-note").textContent = "Your location isn't available. Check the browser's permission for this site.";
      }
      if (m.type === "gmap:click" && gmap.rows[m.id]) showCard(gmap.rows[m.id]);
    });
    $("gmap").src = "google-map.html?v=3";
  }

  // A Google dot's card, over the map: the same box the free map's popup shows.
  function showCard(row) {
    gmap.shown = row;
    $("gmap-detail").replaceChildren(popup(row));
    $("map-card").hidden = false;
  }
  function hideCard() {
    gmap.shown = null;
    $("gmap-detail").replaceChildren();
    $("map-card").hidden = true;
  }

  async function drawGoogle(placed, fit) {
    startGoogle();
    const sub = await loadSubway();
    if (state.view !== "map" || !shows("google")) return;
    const accent = getComputedStyle(document.documentElement).getPropertyValue("--accent").trim();
    const { lines, stations } = subwayLayer(sub, state.subway);
    gmap.rows = placed;
    if (gmap.shown && !placed.includes(gmap.shown)) hideCard();
    gmap.last = {
      type: "gmap:show", subwayKey: state.subway, lines, stations, fit, me: null,
      dots: placed.map((r, id) => ({ id, lat: r.lat, lng: r.lng, title: r.restaurant, color: r.offers ? accent : "#2f6f5e", size: 7 })),
    };
    if (gmap.ready) $("gmap").contentWindow.postMessage(gmap.last, location.origin);
  }

  async function drawMap(rows) {
    $("map-note").textContent = "";
    $("map").hidden = !shows("free");
    $("gmap").hidden = !shows("google");
    $("maps").classList.toggle("both", state.engine === "both");
    for (const b of document.querySelectorAll("[data-engine]")) b.setAttribute("aria-pressed", String(b.dataset.engine === state.engine));
    const placed = onMap(rows);
    // Refit when what's asked for changes (a borough, a linked restaurant), not on every filter tweak.
    const fit = mapFit(placed, `${state.borough}|${state.place}`);
    const missing = rows.length - placed.length;
    if (missing) $("map-note").textContent = `${missing} without a known location aren't on the map.`;
    if (shows("google")) drawGoogle(placed, fit);
    else hideCard();
    if (!shows("free")) return;
    try { await loadLeaflet(); } catch {
      $("map-note").textContent = "The map could not be loaded. Try again in a minute, or use the list.";
      return;
    }
    if (state.view !== "map" || !shows("free")) return;
    const L = map.L;
    map.m.invalidateSize();
    drawSubway();
    map.places.clearLayers();
    for (const r of placed) {
      const hh = Boolean(r.offers);
      L.circleMarker([r.lat, r.lng], {
        radius: 7, weight: 2, color: dark() ? "#141311" : "#fffdf9",
        fillColor: hh ? getComputedStyle(document.documentElement).getPropertyValue("--accent").trim() : "#2f6f5e", fillOpacity: 0.95,
      }).bindPopup(popup(r), { maxWidth: 280 }).bindTooltip(r.restaurant, { direction: "top", offset: [0, -6] }).addTo(map.places);
    }
    if (fit && fit.key !== map.fitKey) {
      map.fitKey = fit.key;
      if (fit.center) map.m.setView(fit.center, fit.zoom);
      else map.m.fitBounds(fit.bounds, { padding: [24, 24], maxZoom: 16 });
    }
  }

  function setView(v) {
    state.view = v;
    try { localStorage.setItem(VIEW_KEY, v); } catch { /* fine */ }
    render();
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
    const asMap = state.view === "map";
    $("list").replaceChildren(...(asMap ? [] : shown.map(card)));
    $("hh-list").replaceChildren(...(asMap ? [] : shownHH.map(hhCard)));
    $("deals-head").hidden = asMap || shown.length === 0;
    $("hh-head").hidden = asMap || shownHH.length === 0;
    $("map-box").hidden = !asMap;
    for (const b of document.querySelectorAll("[data-view]")) b.setAttribute("aria-pressed", String(b.dataset.view === state.view));
    if (asMap) drawMap([...shown, ...shownHH]);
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
    for (const b of document.querySelectorAll("[data-view]")) b.addEventListener("click", () => setView(b.dataset.view));
    $("subway").value = state.subway;
    $("subway").addEventListener("change", (e) => {
      state.subway = e.target.value;
      try { localStorage.setItem(SUBWAY_KEY, state.subway); } catch { /* fine */ }
      if (map.m) { map.drawnSubway = null; drawSubway(); }
      if (gmap.started) render();
    });
    $("near-me").addEventListener("click", () => {
      const free = shows("free") && map.m, google = shows("google") && gmap.ready;
      if (!free && !google) return;
      $("near-me").disabled = true;
      if (free) map.m.locate({ setView: true, maxZoom: 15, timeout: 10000 });
      if (google) $("gmap").contentWindow.postMessage({ type: "gmap:locate" }, location.origin);
    });
    $("map-card-close").addEventListener("click", hideCard);
    for (const b of document.querySelectorAll("[data-engine]")) b.addEventListener("click", () => {
      state.engine = b.dataset.engine;
      try { localStorage.setItem(ENGINE_KEY, state.engine); } catch { /* fine */ }
      render();
      if (map.m) map.m.invalidateSize();
    });
    readPlace();
    addEventListener("hashchange", () => { readPlace(); render(); });
    render();
    // Other sites' badges not in the Rankings, such as the health grade (family.js). Extra, never required.
    if (globalThis.Family) globalThis.Family.loadLinks().then((links) => { state.family = links; if (links) render(); });
  }

  start();
}
