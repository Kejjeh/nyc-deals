// Runs the real build on the invented restaurants in world.mjs, then opens the
// real page on what it wrote and uses it the way a person would. Then opens the
// page on the data that is committed now.
//
//   node .claude/skills/verify/verify.mjs
//
// Offline and free. There is no layout engine here, so it cannot see CSS; SKILL.md
// step 3 covers that. Exit 0 all passed, 1 a check failed, 2 a tool is missing.
import { spawnSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';
import { Browser, loadJsdom, reporter } from './rig.mjs';
import { EXPECTED, FAMILY_FILES, FILES, ID, NOW, TODAY } from './world.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..', '..');
const BASE = 'https://kejjeh.github.io/nyc-deals/';

// app.js is an ES module; running one inside jsdom needs this flag, so start again with it.
if (!vm.SourceTextModule) {
  const again = spawnSync(process.execPath, ['--experimental-vm-modules', '--no-warnings', fileURLToPath(import.meta.url)],
    { stdio: 'inherit', env: { ...process.env, TZ: 'UTC' } });
  process.exit(again.status ?? 1);
}
process.exitCode = 1;       // until done() says otherwise: a run that dies early has not passed
const jsdom = loadJsdom('nyc-deals');
const python = [process.env.PYTHON, 'python3', 'python'].filter(Boolean).find((p) => spawnSync(p, ['-c', 'import zoneinfo']).status === 0);
if (!python) { console.error('Python 3.13 is missing (set PYTHON to its path).'); process.exit(2); }

const report = reporter();
const { check } = report;
const scratch = mkdtempSync(join(tmpdir(), 'nyc-deals-verify-'));
try {
  if (build()) { await usePage(); await linkAndMap(); await troubles(); allowShrink(); }
  await committedData();
} catch (e) {
  check('the run gets to the end', false, e?.stack || e);
} finally {
  rmSync(scratch, { recursive: true, force: true });
}
report.done();

/* ---------- the pipeline ---------- */

function build() {
  report.title('Build the site from invented restaurants');
  // The scripts write beside themselves, so a scratch copy keeps the repo clean. config.py holds a key: leave it.
  for (const d of ['deals', 'scripts']) cpSync(join(ROOT, d), join(scratch, d), { recursive: true, filter: (f) => !f.endsWith('config.py') });
  mkdirSync(join(scratch, 'data'));
  symlinkSync(join(ROOT, 'data', 'geo'), join(scratch, 'data', 'geo'), 'junction');
  for (const [name, body] of Object.entries(FILES)) {
    mkdirSync(dirname(join(scratch, name)), { recursive: true });
    writeFileSync(join(scratch, name), JSON.stringify(body));
  }
  const run = runBuild();
  check('build.py finishes', run.status === 0, run.stderr);
  if (run.status !== 0) return false;
  check('it says why Cedar Hall is not a Deal', run.stdout.includes('over the $45 lunch cap ($48): 1'), run.stdout);
  const list = readFileSync(join(scratch, 'data', 'recheck_list.md'), 'utf8');
  check('the Recheck List names the two stale rows and the changed page', ['`dogwood`: last checked 2027-02-07', '`jade`: last checked 2027-02-07', '`fern`: changed'].every((s) => list.includes(s)), list);
  const kept = run.stdout.split('\n').filter((l) => l.includes('Rankings kept from the last build'));
  check('a list that lost 40% of its places and one that is missing are refused, by name; one that lost 20% is not',
    kept.length === 2 && EXPECTED.problems.every((p) => kept.some((l) => l.includes(p)) && list.includes(`- ${p}`)), kept.join('\n') || run.stdout);
  const { places } = readLinks();
  check('links.json tells the other sites about a Deal and a happy hour', places[ID.birch]?.deal === '$70 dinner deal' && places[ID.hazel]?.happy_hour === 'Happy hour from $12', JSON.stringify(places));
  return true;
}

function runBuild(...more) {
  return spawnSync(python, ['scripts/build.py', '--today', TODAY, '--local', join(scratch, 'sites'), ...more],
    { cwd: scratch, encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } });
}
function readLinks() { return JSON.parse(readFileSync(join(scratch, 'docs', 'links.json'), 'utf8')); }

/** Last, because it replaces what the pages above were opened on. */
function allowShrink() {
  report.title('Accept the shorter list');
  check('until then its old badge is published', readLinks().places[ID.hazel]?.bagels === EXPECTED.hazelBadges[0]);
  const run = runBuild('--allow-shrink');
  const places = run.status === 0 ? readLinks().places : {};
  check('--allow-shrink drops it, and still keeps the missing one', places[ID.hazel] && !('bagels' in places[ID.hazel]) && places[ID.birch]?.ramen === 'Ramen list #2 of 2', run.stderr || JSON.stringify(places));
}

/* ---------- the page ---------- */

function browser(dirs, now) { return new Browser(jsdom, { base: BASE, dirs, family: { ...FAMILY_FILES }, now, report }); }
function titles(page, list) { return page.$$(`${list} .deal-head`).map((h) => `${h.querySelector('h3').textContent} ${h.querySelector('.price').textContent}`); }
function counts(page) { const m = /^(\d+) of (\d+) Deals · (\d+) of (\d+) Happy Hours/.exec(page.text('#count')); return m ? m.slice(1).map(Number).join() : page.text('#count'); }
function same(name, got, want) { check(name, JSON.stringify(got) === JSON.stringify(want), JSON.stringify(got)); }
function badges(page, card) { return [...card.querySelectorAll('.badge')].map((e) => page.text(e)); }
async function settle() { await new Promise((r) => setTimeout(r, 40)); }

async function usePage() {
  report.title('Read the list and filter it');
  const b = browser([join(scratch, 'docs'), join(ROOT, 'docs')], NOW);
  const page = await b.open(BASE);
  await b.until('the page fills', () => page.$$('#list .deal').length > 0);
  await b.until("another site's badge arrives", () => /Health grade A/.test(page.text('#list')));
  same('set menus: under the caps, fresh, best price per course first', titles(page, '#list'), EXPECTED.deals);
  same('happy hours: $10 or less, cheapest first', titles(page, '#hh-list'), EXPECTED.hours);
  same('each card has its badges: ranks counted right, no closed, shared, untrusted or repeated one',
    Object.fromEntries(page.$$('.deal').map((c) => [c.querySelector('h3').textContent, badges(page, c)])), EXPECTED.badges);
  const [alder, birch, quarry] = page.$$('#list .deal');
  check('a required supplement is spelled out', page.text(birch).includes(EXPECTED.birchLine), page.text(birch));
  check('Restaurant Week shows its badge and a checked saving', /Restaurant Week/.test(page.text(quarry)) && /About \$22 less/.test(page.text(quarry)), page.text(quarry));
  same('badges sit side by side, each linking to that restaurant', [...alder.querySelectorAll('.badge')].map((a) => a.href),
    ['nyc-eats', 'nyc-health-grades'].map((s) => `https://kejjeh.github.io/${s}/#place=${ID.alder}`));
  const [gum, fern] = page.$$('#hh-list .deal');
  same('days, hours, place and neighborhood read right', [gum, fern].map((c) => page.text(c.querySelector('.meta'))), [EXPECTED.gumMeta, EXPECTED.fernMeta]);
  check("each links its proof, dated by the last unchanged Recheck", fern.querySelector('.proof a').href === 'https://fern.example/menu' && /Checked Mar 8 /.test(page.text(fern)), page.text(fern));
  same('the borough choices come from the data', page.$$('#borough option').map((o) => o.textContent).join(), EXPECTED.boroughs);
  b.quiet('opening');

  const opening = { kind: 'all', meal: 'any', day: 'any', borough: 'any', max: 'any', hhmax: '10' };
  for (const [picked, deals, hours] of EXPECTED.filters) {
    for (const [id, v] of Object.entries({ ...opening, ...picked })) if (page.$(`#${id}`).value !== v) page.set(`#${id}`, v);
    const shown = `${page.$$('#list .deal').length},${page.$$('#hh-list .deal').length}`;
    check(`filter ${Object.entries(picked).map((x) => x.join('=')).join(' ')}: ${deals} and ${hours}`, counts(page) === `${deals},4,${hours},4` && shown === `${deals},${hours}`, `${page.text('#count')} (cards ${shown})`);
  }
  check('an empty result says so', !page.$('#none').hidden && page.$('#empty').hidden);
  b.quiet('filters');
  b.close();
}

async function linkAndMap() {
  report.title('Follow a link from another site, then use the map');
  const b = browser([join(scratch, 'docs'), join(ROOT, 'docs')], NOW);
  let page = await b.open(`${BASE}#place=${ID.hazel}`);
  await b.until('the link opens that restaurant, though it is over $10', () => titles(page, '#hh-list').join() === 'Hazel from $12');
  check('and only that one', page.$$('.deal').length === 1 && page.$('#hhmax').value === 'any', page.text('#count'));
  same('a refused list still shows the last rank it gave', badges(page, page.$('.deal')), EXPECTED.hazelBadges);
  page.click('#count a');
  await b.until('"Show everything" brings the opening filters back', () => counts(page) === '4,4,3,4' && page.$('#hhmax').value === '10');

  const dots = () => page.$$('#map .leaflet-overlay-pane path');
  page.click('[data-view="map"]');
  await b.until(`the map shows ${EXPECTED.dots} dots`, () => dots().length === EXPECTED.dots);
  check('in place of the list', page.$$('.deal').length === 0 && !page.$('#map-box').hidden);
  const lines = page.$$('#map .leaflet-subway-pane path').length;
  page.set('#subway', 'off');
  check('the subway can be hidden', lines > 20 && page.$$('#map .leaflet-subway-pane path').length === 0, lines);
  page.set('#hhmax', 'any');
  await b.until('a place with no location is counted, not guessed', () => /^1 without a known location/.test(page.text('#map-note')) && dots().length === EXPECTED.dots);
  page.set('#borough', 'Bronx');
  await b.until('filters apply to the map', () => dots().length === 1);
  page.click(dots()[0]);
  check('a dot opens its card', /^Ivy Cellar ?Happy hour from \$9 ?Thu, all day/.test(page.text('.leaflet-popup .pop')), page.text('.leaflet-popup'));
  page.set('#borough', 'Manhattan');
  await b.until('and the other dots come back', () => dots().length === 4);
  page.click(dots()[3]);
  await b.until('and open theirs', () => /^Fern Bar/.test(page.text('.leaflet-popup .pop')));
  page.click('.leaflet-popup .pop-links a');
  await b.until('Details goes to that restaurant in the list', () => titles(page, '#hh-list').join() === 'Fern Bar from $6' && page.$$('.deal').length === 1);
  b.quiet('link and free map');

  page.click('[data-view="map"]'); page.click('[data-engine="google"]');
  await b.until('the Google map opens in its own page', () => /google-map\.html/.test(page.$('#gmap').getAttribute('src') || '') && !page.$('#gmap').hidden && page.$('#map').hidden);
  // Google itself is never asked. This plays the iframe's side of the conversation (docs/google-map.js).
  const frame = page.$('#gmap').contentWindow; const sent = [];
  frame.postMessage = (m) => sent.push(m);
  const say = (data) => page.window.dispatchEvent(new page.window.MessageEvent('message', { data, origin: page.window.location.origin, source: frame }));
  await settle(); say({ type: 'gmap:ready' });
  same('it is sent the same restaurant', sent.at(-1)?.dots?.map((d) => d.title), ['Fern Bar']);
  say({ type: 'gmap:click', id: 0 });
  check('a click there shows the same card', !page.$('#map-card').hidden && /Fern Bar/.test(page.text('#gmap-detail')), page.text('#map-card'));
  b.quiet('Google map');

  page = await b.open(BASE);
  await b.until('the next visit opens on the map last used', () => page.$('[data-view="map"]').getAttribute('aria-pressed') === 'true' && !page.$('#gmap').hidden);
  b.quiet('return visit');
  b.close();
}

async function troubles() {
  report.title('When something is down');
  const b = browser([join(scratch, 'docs'), join(ROOT, 'docs')], NOW);
  b.down.add('/nyc-food/family.json');
  let page = await b.open(BASE);
  await b.until("without the joined badge file, each site's own file is read", () => /Health grade C/.test(page.text('#list .deal')));
  b.down.add('/nyc-deals/links.json'); b.down.add('/nyc-health-grades/grades.json');
  page = await b.open(BASE);
  await b.until('without the other sites the list still works', () => titles(page, '#list').length === 4);
  b.down.add('/nyc-deals/data.json');
  page = await b.open(BASE);
  await b.until('without its data the page says so', () => /could not be loaded/.test(page.text('#empty')) && !page.$('#empty').hidden);
  // A page nobody rebuilt: a month later it must hide everything by itself.
  b.down.clear();
  b.now = new Date('2027-04-20T16:00:00Z');
  page = await b.open(BASE);
  await b.until('a page not rebuilt for a month hides its old rows', () => counts(page) === '0,0,0,0' && !page.$('#empty').hidden);
  b.quiet('outages');
  b.close();
}

async function committedData() {
  report.title('Open the page on the committed data');
  const data = JSON.parse(readFileSync(join(ROOT, 'docs', 'data.json'), 'utf8'));
  const b = browser([join(ROOT, 'docs')], new Date(`${data.today}T17:00:00Z`));
  const page = await b.open(BASE);
  await b.until('it loads', () => page.$('#updated').textContent !== '');
  page.set('#hhmax', 'any');
  check(`every row is on the page (${data.deals.length} set menus, ${data.happy_hours.length} happy hours)`,
    page.$$('#list .deal').length === data.deals.length && page.$$('#hh-list .deal').length === data.happy_hours.length, page.text('#count'));
  const bad = page.$$('.deal').filter((c) => !c.querySelector('h3').textContent.trim() || !/\$\d/.test(c.querySelector('.price').textContent) || !c.querySelector('.proof a').href.startsWith('https://'));
  check('each with a name, a price and a proof link', !bad.length, bad.map((c) => page.text(c)).join(' | '));
  b.quiet('committed data');
  b.close();
}
