// An invented week for verify.mjs: a few made-up restaurants in the shape of the
// files in data/, plus what the other sites publish about them, and a Restaurant
// Week season that happens to be running. Only the coordinates are real, so the
// neighborhoods can be checked.
//
// EXPECTED is worked out by hand from the rows here and the rules in GLOSSARY.md.
// If you change a row, redo its sum. Never paste in what the page printed.
import { HOSTILE } from './rig.mjs';

// Wednesday 10 March 2027, 8:30pm in New York. In London and on a CI machine it
// is already Thursday, so a page that asks the computer for "today" gets it wrong.
export const NOW = new Date('2027-03-11T01:30:00Z');
export const TODAY = '2027-03-10';

const WEST_VILLAGE = { lat: 40.7337, lng: -74.0041 };
const GREENPOINT = { lat: 40.7290, lng: -73.9540 };
const BELMONT = { lat: 40.8546, lng: -73.8885 };   // Arthur Avenue, the Bronx
// Shaped like Google's: 27 characters. family.json files a place under the 8 before the last, so "---alder".
const pid = (name) => `ChIJ${name.padStart(22, '-')}x`;
export const ID = Object.fromEntries(['alder', 'birch', 'hazel', 'fern', 'gum', 'quarry'].map((n) => [n, pid(n)]));
const WEEKDAYS = ['mon', 'tue', 'wed', 'thu', 'fri'];
const site = (id) => ({ address: '1 Example St', proof_url: `https://${id}.example/menu`, seen_on: '2027-03-01', checked_on: '2027-03-01' });

const SET_MENUS = [
  // $39 for 3 courses: $13 a course, the best value here.
  { id: 'alder', restaurant: 'Alder Room', meal: 'lunch', days: WEEKDAYS, price: 39, courses: 3, place_id: ID.alder, ...site('alder'), ...WEST_VILLAGE },
  // $60 + $10 you can't avoid = $70 for 2 courses, $35 a course. Checked exactly 30 days ago: still shown.
  { id: 'birch', restaurant: `Birch ${HOSTILE}`, meal: 'dinner', days: ['thu', 'fri', 'sat'], price: 60, required_supplements: 10, courses: 2, place_id: ID.birch, ...site('birch'), checked_on: '2027-02-08', ...GREENPOINT },
  // $48 is over the $45 lunch cap: never a Deal.
  { id: 'cedar', restaurant: 'Cedar Hall', meal: 'lunch', days: WEEKDAYS, price: 48, courses: 3, ...site('cedar'), ...GREENPOINT },
  // Checked 31 days ago: stale, so off the site.
  { id: 'dogwood', restaurant: 'Dogwood', meal: 'dinner', days: WEEKDAYS, price: 45, courses: 3, ...site('dogwood'), checked_on: '2027-02-07', ...GREENPOINT },
];

const drink = (item, price) => ({ item, price, kind: 'drink' });
const HAPPY_HOURS = [
  // Over at 7pm, so not on now.
  { id: 'gum', restaurant: 'Gum Tree', days: ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'], start: null, end: '19:00', offers: [drink('Lager', 5), { item: `Oysters, each ${HOSTILE}`, price: 1.5, kind: 'food' }], place_id: ID.gum, ...site('gum'), ...GREENPOINT },
  // Confirmed by the owner in January; the weekly Recheck found the page unchanged on 8 March, then changed.
  { id: 'fern', restaurant: 'Fern Bar', days: WEEKDAYS, start: '17:00', end: '21:00', where: 'bar only', offers: [drink('Lager', 6)], place_id: ID.fern, ...site('fern'), checked_on: '2027-01-15', proof_hash: 'page-as-confirmed', ...WEST_VILLAGE },
  // Thursday only: on today only for a page that lost New York's date.
  { id: 'ivy', restaurant: 'Ivy Cellar', days: ['thu'], start: null, end: null, offers: [drink('House wine', 9)], ...site('ivy'), ...BELMONT },
  // Runs past midnight; hidden by the opening $10 filter; no known location.
  { id: 'hazel', restaurant: 'Hazel', days: ['tue', 'wed'], start: '20:00', end: '01:00', offers: [drink('Cocktail', 12)], notes: `Ask for it ${HOSTILE}`, place_id: ID.hazel, ...site('hazel') },
  { id: 'jade', restaurant: 'Jade Room', days: WEEKDAYS, start: '16:00', end: '18:00', offers: [drink('Lager', 4)], ...site('jade'), checked_on: '2027-02-07', ...BELMONT },
];

const FAMILY = 'https://kejjeh.github.io/';

// The other sites, as checkouts in one folder: what build.py --local reads.
const rated = (name, composite_rating, google_trusted = true) => ({ name, composite_rating, google_trusted, place_id: ID[name] || pid(name) });
const SITES = {
  // Out of order on purpose. Gum's Google match is not trusted: it holds its rank and gets no badge.
  // The unrated one is not counted, so Fern is 3rd of 4.
  'omakase/docs/pizza/data.json': [rated('fern', 4.2), rated('gum', 4.9, false), rated('p-one', 4.0), rated('p-two', 4.5), rated('p-three', null)],
  // The last build knew 5 bagel places. 2 are gone, 40%: a broken export, so the old badges stay.
  'omakase/docs/bagels/data.json': [rated('b-one', 4.8), rated('b-two', 4.7), rated('b-three', 4.6)],
  // 1 of 5 is gone, exactly 20%: that is news, so Gum Tree loses its badge.
  'omakase/docs/dimsum/data.json': [rated('d-one', 4.8), rated('d-two', 4.7), rated('d-three', 4.6), rated('d-four', 4.5)],
  'omakase/docs/omakase/data.json': [rated('o-one', 4.8)],
  'omakase/docs/italian/data.json': [rated('i-one', 4.8)],
  // No ramen file at all: it can't be read, so the old badges stay.
  'nyc-eats/docs/data/restaurants.json': { restaurants: [{ id: ID.alder, score: 4.5 }, { id: ID.fern, score: null }] },
  'nyc-restaurants/docs/data/venues.json': { venues: [
    { slug: 'quarry', place_id: ID.quarry, status: 'open', top_honor_label: 'Michelin Bib Gourmand' },
    { slug: 'gum', place_id: ID.gum, status: 'closed', top_honor_label: 'Michelin 1 Star' },
    // Two venues with one place_id: one match is wrong, so neither gets a badge.
    { slug: 'birch', place_id: ID.birch, status: 'open', top_honor_label: 'NYT Top 100' },
    { slug: 'birch-bakery', place_id: ID.birch, status: 'open', top_honor_label: 'James Beard winner' }] },
  'nyc-restaurants/docs/data/seasons.json': { seasons: [{ code: 'made-up', start: '2027-03-01', end: '2027-03-14', file: 'made-up.json' }] },
  'nyc-restaurants/docs/data/made-up.json': { season_start: '2027-03-01', program_end: '2027-03-14', snapshot_date: '2027-03-02', restaurants: [
    { slug: 'quarry', name: 'Quarry House', address: '2 Example St', meal_types_raw: ['$30 Lunch Price', '$60 Dinner Price'], sunday: false, ...WEST_VILLAGE,
      google: { place_id: ID.quarry }, links: { menu: 'https://quarry.example/rw' }, gap_basis: 'verified', gap_usd: 22, rw_price: 30 }] },
};
const was = (key, label, ...names) => names.map((n, i) => [ID[n] || pid(n), { [key]: `${label} list #${i + 1} of ${names.length}` }]);

/** What goes in the scratch copy: the research, the links.json of the last build, and the other sites under sites/. */
export const FILES = {
  'data/set_menus.json': { set_menus: SET_MENUS },
  'data/happy_hours.json': { happy_hours: HAPPY_HOURS },
  'data/checks.json': { checked: { fern: {
    url: 'https://fern.example/menu', status: 'changed', fingerprint: 'something-else', checked_on: '2027-03-09', http: 200,
    last_unchanged_on: '2027-03-08', last_unchanged_fingerprint: 'page-as-confirmed' } } },
  'docs/links.json': { sites: {}, places: Object.fromEntries([
    ...was('bagels', 'Bagels', 'b-one', 'b-two', 'b-three', 'hazel', 'b-four'),
    ...was('dimsum', 'Dim sum', 'd-one', 'd-two', 'd-three', 'd-four', 'gum'),
    ...was('ramen', 'Ramen', 'r-one', 'birch')]) },
  ...Object.fromEntries(Object.entries(SITES).map(([name, body]) => [`sites/${name}`, body])),
};

/** Files other sites on the same address publish. family.json joins them all and is read first: 8 characters
 *  a place, then per site a number a place (0 = no label, else 1 + its place in `values`). When it can't be
 *  had, each site's own file is read. The neighborhood index is missing on purpose: badges are extra. */
const GRADES = { name: 'NYC health grades', url: `${FAMILY}nyc-health-grades/#place={place_id}` };
export const FAMILY_FILES = {
  '/nyc-food/family.json': {
    sites: { eats: { name: 'NYC Eats', url: `${FAMILY}nyc-eats/#place={place_id}` }, grade: GRADES },
    ids: '---alder' + '----fern' + '---hazel',
    labels: {
      eats: { values: ['NYC Eats score 1.00'], at: [1, 0, 0] },      // the card has this site's badge already: not shown twice
      grade: { values: ['Health grade B', `Health grade A ${HOSTILE}`], at: [2, 1, 0] } } },
  '/nyc-health-grades/grades.json': { site: GRADES, places: { [ID.alder]: { label: 'Health grade C' }, [ID.fern]: { label: 'Health grade B' } } },
  '/nyc-food/places.json': null,
};

export const EXPECTED = {
  // $13, $35 a course, then Restaurant Week (no course count published) by price.
  deals: ['Alder Room $39', `Birch ${HOSTILE} $70`, 'Quarry House $30', 'Quarry House $60'],
  // $1.50, $6, $9. Hazel's cheapest is $12, over the $10 the page opens on.
  hours: ['Gum Tree from $1.50', 'Fern Bar from $6', 'Ivy Cellar from $9'],
  birchLine: '$70 ($60 + $10 required) · 2 courses · $35 a course',
  gumMeta: 'Happy hour · Mon–Sun, until 7pm · Greenpoint, Brooklyn',
  fernMeta: 'Happy hour · Mon–Fri, 5–9pm · bar only · West Village, Manhattan',
  // The sources the build refuses: bagels lost 40%, ramen has no file. Dim sum lost 20% and is accepted.
  problems: ['bagels (omakase/bagels/data.json): lost 2 of the 5 places it had', 'ramen (omakase/ramen/data.json): could not be read (FileNotFoundError'],
  // Rankings in the build's order, then what family.json adds.
  badges: {
    'Alder Room': ['NYC Eats score 4.50', `Health grade A ${HOSTILE}`],
    [`Birch ${HOSTILE}`]: ['Ramen list #2 of 2'],
    'Quarry House': ['Restaurant Week', 'Michelin Bib Gourmand'],
    'Gum Tree': [],
    'Fern Bar': ['Pizza list #3 of 4', 'Health grade B'],
    'Ivy Cellar': [],
  },
  hazelBadges: ['Bagels list #4 of 5'],
  boroughs: 'All boroughs,Bronx,Brooklyn,Manhattan',
  // [what a person picks, Deals shown, Happy Hours shown]
  filters: [
    [{ borough: 'Brooklyn' }, 1, 1],                       // Birch; Gum Tree
    [{ day: 'today' }, 3, 2],                              // Wednesday: not Birch, not Ivy Cellar
    [{ day: 'now', hhmax: 'any' }, 0, 2],                  // 8:30pm: Fern Bar and Hazel
    [{ meal: 'lunch' }, 2, 0],                             // Alder, Quarry; a meal hides happy hours
    [{ max: '45' }, 2, 3],                                 // $39 and $30; happy hours have their own price filter
    [{ hhmax: 'any' }, 4, 4],
    [{ kind: 'happy_hours' }, 0, 3],
    [{ kind: 'deals', borough: 'Bronx' }, 0, 0],           // nothing, and the page says so
  ],
  dots: 7,          // 4 Deals + 3 happy hours; with every price shown, Hazel is the one with no location
};
