import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';

// The matching lives in sql/find-progression-link.ts (an Edge Function that cannot be imported here because it uses Deno). It sits
// between two marker comments and uses no Deno or imports, so these tests load that exact block, remove the TypeScript types and run it.
const src = readFileSync(new URL('../sql/find-progression-link.ts', import.meta.url), 'utf8');
const a = src.indexOf('// BEGIN ranking'), b = src.indexOf('// END ranking');
assert.ok(a > -1 && b > a, 'the ranking block markers must be in sql/find-progression-link.ts');
const js = stripTypeScriptTypes(src.slice(a, b) + '\nexport { rankPages, parsePage, lookupTabs, queryFor, mainArtist, scoreArtist, scoreTitle, words };\n');
const { rankPages, parsePage, lookupTabs, queryFor, mainArtist, scoreArtist, scoreTitle, words } = await import('data:text/javascript;base64,' + Buffer.from(js).toString('base64'));

// Tim's three real Tavily answers for Tom Petty, Runnin' Down a Dream (page text trimmed, addresses, titles and scores kept).
// The site filter was not applied when he ran them, so they also hold the noise a real search can return.
const load = (name) => JSON.parse(readFileSync(new URL(`./fixtures/${name}.json`, import.meta.url), 'utf8')).results;
const songsterrBass = load('tavily-songsterr-bass'), ugBass = load('tavily-ultimate-guitar-bass'), ugChords = load('tavily-ultimate-guitar-chords');
const ids = (r) => r.map((x) => x.id);
const TYPED = "Runnin' Down a Dream", BAND = 'Tom Petty and the Heartbreakers';

test('a Songsterr bass page is recognised, with its artist taken from the address when the page title is cut short', () => {
  const p = (n) => parsePage(songsterrBass.find((r) => r.url.endsWith(n)));
  assert.deepEqual(p('bass-tab-s81318'), { source: 'Songsterr', kind: 'Bass tab', title: "Runnin' Down a Dream", artist: 'Tom Petty', url: 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-bass-tab-s81318', id: 'songsterr:81318', version: 1, views: 0 });
  assert.equal(p('bass-tab-s23436').title, "Runnin' Down A Dream", 'the &#39; in the page text is read as an apostrophe');
  const live = p('bass-tab-s7241193');
  assert.equal(live.title, "Runnin' Down a Dream (Live at the Fillmore, 1997)");
  assert.equal(live.artist, 'Tom Petty And The Heartbreakers');
});

test('Ultimate Guitar bass, chords and tab pages are recognised, with version and view count when the text has them', () => {
  const find = (rows, n) => parsePage(rows.find((r) => r.url.endsWith(n)));
  assert.deepEqual(find(ugBass, 'bass-94700'), { source: 'Ultimate Guitar', kind: 'Bass tab', title: 'Runnin Down A Dream', artist: 'Tom Petty', url: 'https://tabs.ultimate-guitar.com/tab/tom-petty/runnin-down-a-dream-bass-94700', id: 'ug:94700', version: 1, views: 32395 });
  assert.equal(find(ugBass, 'bass-1810610').version, 2);
  assert.equal(find(ugChords, 'chords-1051760').kind, 'Chords');
  assert.equal(find(ugChords, 'tabs-581579').kind, 'Guitar tab');
});

test('everything that is not a tab page is rejected: search pages, listings, artist pages, forums, lyrics, paid sheet music, other sites', () => {
  const all = [...songsterrBass, ...ugBass, ...ugChords];
  const kept = all.filter((r) => parsePage(r)).map((r) => r.url);
  assert.equal(kept.length, 9, kept.join('\n')); // 4 Songsterr bass pages, 2 Ultimate Guitar bass pages, 1 Songsterr page repeated in the second answer, UG chords and tab
  for (const bad of ['?pattern=', '-tabs-a4665', '-tabs-a477410', '/artist/', '/forum/', 'genius.com', 'musicnotes.com', 'wikipedia', 'guitartuna', 'scribd', 'chordu', 'milpartituras', 'scrapsfromtheloft']) {
    assert.ok(!kept.some((u) => u.includes(bad)), `${bad} must not pass`);
  }
  assert.equal(parsePage({ url: 'https://www.songsterr.com/a/wsa/foo-drum-tab-s1', title: 'Foo Drum Tab by Bar' }), null);
  assert.equal(parsePage({ url: 'http://tabs.ultimate-guitar.com/tab/a/b-chords-1', title: 'x' }), null, 'only https');
  assert.equal(parsePage({ url: 'https://tabs.ultimate-guitar.com/tab/a/b-ukulele-1', title: 'x' }), null);
  assert.equal(parsePage({ url: 'https://www.songsterr.com/a/wsa/some-other-slug-bass-tab-s9', title: 'Unrelated Title Bass Tab by Someone' }), null, 'the artist cannot be told apart from the title');
});

test('Songsterr bass: the main tab and the (With strings) tab are offered, live versions are not, and the typed spelling breaks the tie', () => {
  const r = rankPages(songsterrBass, TYPED, BAND, 'bass');
  assert.deepEqual(ids(r), ['songsterr:81318', 'songsterr:23436']);
  assert.equal(r[0].url, 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-bass-tab-s81318');
  const typedWrong = rankPages(songsterrBass, 'Running Down a Dream', 'Tom Petty', 'bass');
  assert.deepEqual(ids(typedWrong).sort(), ['songsterr:23436', 'songsterr:81318'], 'a different spelling still finds both');
});

test('a live version is offered when it is all there is, and ranks below a studio tab', () => {
  const liveOnly = songsterrBass.filter((r) => /s7241193|s7302770/.test(r.url));
  assert.deepEqual(ids(rankPages(liveOnly, TYPED, BAND, 'bass')), ['songsterr:7241193']);
  assert.deepEqual(ids(rankPages(liveOnly, 'Runnin Down a Dream Live 1997', BAND, 'bass'))[0], 'songsterr:7302770');
});

test('Ultimate Guitar bass: the original comes before (ver 2), and the view count is kept', () => {
  const r = rankPages(ugBass, TYPED, 'Tom Petty', 'bass');
  assert.deepEqual(ids(r).filter((x) => x.startsWith('ug:')), ['ug:94700', 'ug:1810610']);
  assert.equal(r.find((x) => x.id === 'ug:94700').note, '32,395 views');
  assert.equal(r.find((x) => x.id === 'ug:1810610').note, 'ver 2');
});

test('both sites together: at most four, taking turns, Songsterr first, nothing from other sites', () => {
  const r = rankPages([...songsterrBass, ...ugBass], TYPED, BAND, 'bass');
  assert.deepEqual(ids(r), ['songsterr:81318', 'ug:94700', 'songsterr:23436', 'ug:1810610']);
  assert.deepEqual(r.map((x) => x.source), ['Songsterr', 'Ultimate Guitar', 'Songsterr', 'Ultimate Guitar']);
  assert.ok(r.every((x) => x.track === x.kind && x.url.startsWith('https://')));
});

test('guitar view: chords come before a tab, bass pages are left out', () => {
  const r = rankPages(ugChords, TYPED, 'Tom Petty', 'guitar');
  assert.deepEqual(ids(r), ['ug:1051760', 'ug:581579']);
  assert.deepEqual(r.map((x) => x.kind), ['Chords', 'Guitar tab']);
  assert.deepEqual(rankPages(ugChords, TYPED, 'Tom Petty', 'bass'), []);
  assert.deepEqual(rankPages(ugBass, TYPED, 'Tom Petty', 'guitar'), []);
});

test('spelling, punctuation and artist variations still match; a wrong artist or song does not', () => {
  for (const [t, ar] of [['Running Down a Dream', 'Tom Petty'], ['runnin down a dream', 'tom petty & the heartbreakers'], ["Runnin' Down a Dream (Live)", BAND]]) {
    assert.ok(ids(rankPages([...songsterrBass, ...ugBass], t, ar, 'bass')).includes('ug:94700'), `${t} / ${ar}`);
  }
  assert.deepEqual(rankPages([...songsterrBass, ...ugBass], TYPED, 'Luke Combs', 'bass'), []);
  assert.deepEqual(rankPages([...songsterrBass, ...ugBass], 'Learning to Fly', 'Tom Petty', 'bass'), []);
  assert.deepEqual(words("Runnin' Down a Dream"), words('Running Down a Dream'));
  assert.equal(scoreArtist('Hall and Oates', 'Hall & Oates'), 50);
  assert.equal(scoreArtist('Tom Petty', 'Tom Petty and the Heartbreakers'), 40);
  assert.equal(scoreTitle('Dream', 'Dream On').score, 0);
  assert.equal(rankPages('nonsense', TYPED, BAND, 'bass').length, 0);
});

test('searches are worded for each site, with the main artist and without brackets', () => {
  assert.equal(mainArtist(BAND), 'Tom Petty');
  assert.equal(mainArtist('Hall & Oates'), 'Hall & Oates');
  assert.equal(queryFor('Songsterr', TYPED, BAND, 'bass'), "Runnin' Down a Dream Tom Petty bass tab");
  assert.equal(queryFor('Ultimate Guitar', TYPED, BAND, 'bass'), "Runnin' Down a Dream Tom Petty bass tab");
  assert.equal(queryFor('Ultimate Guitar', "Runnin' Down a Dream (Live)", 'Tom Petty', 'guitar'), "Runnin' Down a Dream Tom Petty chords");
  assert.equal(queryFor('Songsterr', TYPED, 'Tom Petty', 'guitar'), "Runnin' Down a Dream Tom Petty guitar tab");
});

// ---- asking Tavily (fake answers: no network)
const fake = (answerFor) => {
  const calls = [];
  const doFetch = async (url, init) => {
    const body = JSON.parse(init.body); calls.push({ url, init, body });
    const a = answerFor(body);
    return { status: a.status, ok: a.status >= 200 && a.status < 300, json: async () => { if (a.badJson) throw new Error('not json'); return { results: a.results ?? [] }; } };
  };
  return { doFetch, calls };
};
const bySite = (body) => (body.include_domains[0] === 'songsterr.com' ? { status: 200, results: songsterrBass } : { status: 200, results: ugBass });

test('one search per site, in the shape Tavily expects, then everything merged and ranked', async () => {
  const f = fake(bySite);
  const r = await lookupTabs(f.doFetch, 'tvly-test', TYPED, BAND, 'bass');
  assert.equal(f.calls.length, 2);
  for (const c of f.calls) {
    assert.equal(c.url, 'https://api.tavily.com/search');
    assert.equal(c.init.method, 'POST');
    assert.equal(c.init.headers.Authorization, 'Bearer tvly-test');
    assert.equal(c.init.headers['Content-Type'], 'application/json');
    assert.deepEqual({ ...c.body, query: undefined, include_domains: undefined }, { query: undefined, search_depth: 'basic', max_results: 20, include_domains: undefined, include_answer: false, include_raw_content: false });
  }
  assert.deepEqual(f.calls.map((c) => c.body.include_domains), [['songsterr.com', 'www.songsterr.com'], ['ultimate-guitar.com', 'tabs.ultimate-guitar.com']]);
  assert.deepEqual(f.calls.map((c) => c.body.query), ["Runnin' Down a Dream Tom Petty bass tab", "Runnin' Down a Dream Tom Petty bass tab"]);
  assert.deepEqual(ids(r.candidates), ['songsterr:81318', 'ug:94700', 'songsterr:23436', 'ug:1810610']);
  assert.equal(r.cacheable, true);
  assert.equal(r.note, undefined);
});

test('if one site\'s search fails the other\'s pages are still offered, but nothing is kept for next time', async () => {
  const r = await lookupTabs(fake((b) => (b.include_domains[0] === 'songsterr.com' ? { status: 500 } : { status: 200, results: ugBass.filter((x) => x.url.includes('ultimate-guitar.com')) })).doFetch, 'k', TYPED, BAND, 'bass');
  assert.deepEqual(ids(r.candidates), ['ug:94700', 'ug:1810610']);
  assert.equal(r.cacheable, false);
});

test('when every search fails the message says why and nothing is kept', async () => {
  const run = (status) => lookupTabs(fake(() => ({ status })).doFetch, 'k', TYPED, BAND, 'bass');
  let r = await run(429); assert.match(r.note, /busy right now \(429\)/); assert.equal(r.cacheable, false); assert.equal(r.status, 429);
  r = await run(401); assert.match(r.note, /did not accept the key \(401\).*TAVILY_API_KEY/);
  r = await run(403); assert.match(r.note, /did not accept the key \(403\)/);
  r = await run(500); assert.match(r.note, /returned 500/);
  const down = await lookupTabs(async () => { throw new Error('network'); }, 'k', TYPED, BAND, 'bass');
  assert.match(down.note, /could not be reached/);
  assert.deepEqual(down.candidates, []);
});

test('nothing relevant, or an unreadable answer, gives a plain "no tab page" message that is kept briefly', async () => {
  let r = await lookupTabs(fake(() => ({ status: 200, results: [] })).doFetch, 'k', TYPED, BAND, 'bass');
  assert.match(r.note, /No close tab page was found/); assert.equal(r.cacheable, true);
  r = await lookupTabs(fake(() => ({ status: 200, badJson: true })).doFetch, 'k', TYPED, BAND, 'bass');
  assert.match(r.note, /No close tab page was found/);
  r = await lookupTabs(fake(bySite).doFetch, 'k', 'Learning to Fly', 'Tom Petty', 'bass');
  assert.deepEqual(r.candidates, []);
});

// ---- ordering rules that the real answers above do not exercise
const ugPage = (id, kind, extra = '') => ({ url: `https://tabs.ultimate-guitar.com/tab/band/song-${kind}-${id}`, title: `SONG ${kind.toUpperCase()} by Band @ Ultimate-Guitar.Com`, content: extra });

test('Ultimate Guitar: a lower version number wins over more views; equal versions go by views; at most two per site', () => {
  const rows = [ugPage(1, 'bass', '(ver 2) 9,000 views'), ugPage(2, 'bass', '(ver 1) 10 views'.replace('(ver 1)', '')), ugPage(3, 'bass', '500 views'), ugPage(4, 'bass', '(ver 3) 99,999 views')];
  const r = rankPages(rows, 'Song', 'Band', 'bass');
  assert.deepEqual(ids(r), ['ug:3', 'ug:2'], 'version 1 pages first (500 views before 10 views); only two kept');
  const r2 = rankPages([ugPage(1, 'bass', '(ver 2) 9,000 views'), ugPage(4, 'bass', '(ver 3) 99,999 views')], 'Song', 'Band', 'bass');
  assert.deepEqual(ids(r2), ['ug:1', 'ug:4'], 'ver 2 before ver 3 although ver 3 has more views');
});

test('a quotation or ampersand written as an HTML entity in a Songsterr title is read correctly', () => {
  const p = parsePage({ url: 'https://www.songsterr.com/a/wsa/ac-dc-rock-roll-bass-tab-s1', title: 'Rock &amp; Roll Bass Tab by AC&#39;DC - Songsterr', content: '' });
  assert.equal(p?.title, 'Rock & Roll');
  assert.equal(p?.artist, 'Ac Dc');
});

test('Songsterr drum pages are never offered', () => {
  assert.equal(parsePage({ url: 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-drum-tab-s81318', title: "Runnin' Down a Dream Drum Tab by Tom Petty - Songsterr" }), null);
});

// ---- the "no close tab page" message explains itself
test('when nothing matches, the message says what was found on each site and which pages came closest', async () => {
  const r = await lookupTabs(fake(bySite).doFetch, 'k', 'Learning to Fly', 'Tom Petty', 'bass');
  assert.deepEqual(r.candidates, []);
  assert.match(r.note, /^No close tab page was found on Songsterr or Ultimate Guitar\. \(Songsterr: 10 pages, 4 tab pages, 4 of the right kind; Ultimate Guitar: 10 pages, 3 tab pages, 3 of the right kind\. Closest: .*\(title 0, artist 50\).*\)$/);
  assert.match(r.detail, /Closest: (Songsterr|Ultimate Guitar) "[^"]+" by "Tom Petty" \(title 0, artist 50\)/);
});

test('the message tells a wrong-kind answer from an empty one, and names a site whose search failed', async () => {
  let r = await lookupTabs(fake(bySite).doFetch, 'k', TYPED, 'Tom Petty', 'guitar');
  assert.match(r.note, /Ultimate Guitar: 10 pages, 3 tab pages, 0 of the right kind/);
  assert.ok(!/Closest/.test(r.note), 'no closest page when no page is of the right kind');
  r = await lookupTabs(fake((b) => (b.include_domains[0] === 'songsterr.com' ? { status: 500 } : { status: 200, results: [] })).doFetch, 'k', TYPED, 'Tom Petty', 'bass');
  assert.match(r.note, /Songsterr: search failed \(500\); Ultimate Guitar: 0 pages, 0 tab pages, 0 of the right kind\./);
  assert.equal(r.cacheable, false);
});

test('a successful answer keeps the same explanation in `detail` (for the function logs) and shows no message', async () => {
  const r = await lookupTabs(fake(bySite).doFetch, 'k', TYPED, BAND, 'bass');
  assert.equal(r.note, undefined);
  assert.match(r.detail, /^Songsterr: 10 pages, 4 tab pages, 4 of the right kind; Ultimate Guitar: 10 pages, 3 tab pages, 3 of the right kind\. Closest: /);
});
