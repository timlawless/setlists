import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';

// The lookup lives in sql/find-progression-link.ts (an Edge Function that cannot be imported here because it uses Deno). It sits
// between two marker comments and uses no Deno or imports, so these tests load that exact block, remove the TypeScript types and run it.
const src = readFileSync(new URL('../sql/find-progression-link.ts', import.meta.url), 'utf8');
const a = src.indexOf('// BEGIN ranking'), b = src.indexOf('// END ranking');
assert.ok(a > -1 && b > a, 'the block markers must be in sql/find-progression-link.ts');
const js = stripTypeScriptTypes(src.slice(a, b) + '\nexport { pageFromUrl, judge, sameWord, unwrap, fromBody, resolveDucky, lookupTabs, queryFor, mainArtist, scoreArtist, scoreTitle, words };\n');
const { pageFromUrl, judge, sameWord, unwrap, fromBody, resolveDucky, lookupTabs, queryFor, mainArtist, scoreArtist, scoreTitle, words } = await import('data:text/javascript;base64,' + Buffer.from(js).toString('base64'));

// Real addresses: the Songsterr bass page Tim linked and the pages DuckDuckGo's "ducky" link took him to, or that Tavily returned for him.
const SS_BASS = 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-bass-tab-s81318';
const SS_LIVE = 'https://www.songsterr.com/a/wsa/tom-petty-and-the-heartbreakers-runnin-down-a-dream-live-at-the-fillmore-1997-bass-tab-s7241193';
const UG_CHORDS = 'https://tabs.ultimate-guitar.com/tab/the-black-crowes/hard-to-handle-chords-1021438';
const UG_BASS = 'https://tabs.ultimate-guitar.com/tab/tom-petty/runnin-down-a-dream-bass-94700';
const UG_TABS = 'https://tabs.ultimate-guitar.com/tab/tom-petty/runnin-down-a-dream-tabs-581579';
const TYPED = "Runnin' Down a Dream";

test('addresses that are tab pages are recognised, with query and trailing slash ignored', () => {
  assert.deepEqual(pageFromUrl(SS_BASS), { source: 'Songsterr', kind: 'Bass tab', url: SS_BASS, id: 'songsterr:81318', artistText: '', titleText: '', slugText: 'tom-petty-runnin-down-a-dream' });
  assert.equal(pageFromUrl('https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-tab-s81318').kind, 'Guitar tab');
  assert.deepEqual(pageFromUrl(UG_CHORDS), { source: 'Ultimate Guitar', kind: 'Chords', url: UG_CHORDS, id: 'ug:1021438', artistText: 'the black crowes', titleText: 'hard to handle', slugText: '' });
  assert.equal(pageFromUrl(UG_BASS).kind, 'Bass tab');
  assert.equal(pageFromUrl(UG_TABS).kind, 'Guitar tab');
  assert.equal(pageFromUrl(UG_BASS + '/?utm=1#top').url, UG_BASS);
});

test('anything that is not a tab page is rejected: search pages, listings, artist pages, other sites, drum tabs, http', () => {
  for (const bad of [
    'https://www.songsterr.com?pattern=Tom+Petty&inst=bass', 'https://www.songsterr.com/a/wsa/tom-petty-tabs-a4665?inst=bass',
    'https://www.songsterr.com/a/wsa/runnin-down-a-dream-tabs-a477410', 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-drum-tab-s81318',
    'https://www.ultimate-guitar.com/artist/tom_petty_9673?filter=chords', 'https://www.ultimate-guitar.com/forum/showthread.php?t=2444089',
    'https://tabs.ultimate-guitar.com/tab/tom-petty/runnin-down-a-dream-ukulele-1', 'http://tabs.ultimate-guitar.com/tab/a/b-chords-1',
    'https://genius.com/Tom-petty-runnin-down-a-dream-lyrics', 'https://musicnotes.com/sheetmusic/tom-petty/runnin-down-a-dream/MN0274663', '', 'not an address',
  ]) assert.equal(pageFromUrl(bad), null, bad);
});

test('the typed song matches its page whatever the spelling, and the artist can be given in a longer or shorter form', () => {
  const ok = (url, t, ar) => { const v = judge(pageFromUrl(url), t, ar); assert.ok(v.ok, `${url} / ${t} / ${ar}: ${v.why}`); return v; };
  for (const [t, ar] of [[TYPED, 'Tom Petty'], ['Running Down a Dream', 'Tom Petty'], ['runnin down a dream', 'tom petty & the heartbreakers'], [TYPED, 'Tom Petty and the Heartbreakers']]) ok(SS_BASS, t, ar);
  ok(UG_CHORDS, 'Hard to Handle', 'The Black Crowes'); ok(UG_CHORDS, 'hard to handle', 'Black Crowes');
  ok('https://www.songsterr.com/a/wsa/crowded-house-dont-dream-its-over-tab-s12', "Don't Dream its over", 'Crowded House');
  ok('https://www.songsterr.com/a/wsa/zz-top-give-me-all-your-lovin-tab-s12', "Give Me All Your Lovin'", 'ZZ Top');
  ok('https://www.songsterr.com/a/wsa/hall-and-oates-maneater-bass-tab-s12', 'Maneater', 'Hall & Oates');
  const v = ok(SS_BASS, TYPED, 'Tom Petty');
  assert.deepEqual([v.title, v.artist], ["Runnin Down A Dream", 'Tom Petty']);
});

test('a different song, a different artist, a live version or a loose match is not accepted, and says why', () => {
  const no = (url, t, ar, why) => { const v = judge(pageFromUrl(url), t, ar); assert.equal(v.ok, false, `${url} / ${t}`); assert.match(v.why, why); };
  no(SS_BASS, 'Learning to Fly', 'Tom Petty', /different song/);
  no(SS_BASS, TYPED, 'Luke Combs', /different artist/);
  no(SS_LIVE, TYPED, 'Tom Petty and the Heartbreakers', /live, cover or other version/);
  no(UG_CHORDS, 'Hard to Handle', 'Chris Stapleton', /different artist/);
  assert.ok(judge(pageFromUrl(SS_LIVE), 'Runnin Down a Dream Live at the Fillmore 1997', 'Tom Petty and the Heartbreakers').ok, 'a live version is fine when it was asked for');
  assert.equal(scoreTitle('Dream', 'Dream On').score, 0);
  assert.equal(scoreArtist('Hall and Oates', 'Hall & Oates'), 50);
  assert.deepEqual(words("Runnin' Down a Dream"), words('Running Down a Dream'));
});

test('search-engine wrappers are unwrapped', () => {
  assert.equal(unwrap('https://duckduckgo.com/l/?uddg=' + encodeURIComponent(SS_BASS) + '&rut=abc'), SS_BASS);
  assert.equal(unwrap('https://www.google.com/url?q=' + encodeURIComponent(UG_CHORDS) + '&sa=U'), UG_CHORDS);
  assert.equal(unwrap('https://www.google.com/url?url=' + encodeURIComponent(UG_CHORDS)), UG_CHORDS);
  assert.equal(unwrap(SS_BASS), SS_BASS);
  assert.equal(unwrap('nonsense'), 'nonsense');
  assert.equal(fromBody(`<html><meta http-equiv="refresh" content="0; url=${SS_BASS}"></html>`), SS_BASS);
  assert.equal(fromBody('<a href="//duckduckgo.com/l/?uddg=' + encodeURIComponent(UG_BASS) + '&rut=1">x</a>'), UG_BASS);
  assert.equal(fromBody(`<script>window.location.replace("${SS_BASS.replace(/\//g, '\\/')}")</script>`), SS_BASS);
  assert.equal(fromBody('<html>an ordinary page</html>'), null);
});

// ---- DuckDuckGo answers (fake: no network)
const reply = (status, headers = {}, body = '') => ({ status, headers: { get: (n) => headers[n.toLowerCase()] ?? null }, text: async () => body });
const fakeDdg = (script) => {
  const calls = [];
  const doFetch = async (url, init) => {
    calls.push({ url, query: decodeURIComponent(new URL(url).searchParams.get('q') ?? ''), init });
    const r = script(url, calls.length);
    if (r instanceof Error) throw r;
    return r;
  };
  return { doFetch, calls };
};
const bySite = (map) => (url) => {
  const q = decodeURIComponent(new URL(url).searchParams.get('q') ?? '');
  const hit = Object.entries(map).find(([site]) => q.endsWith('site:' + site));
  return hit ? hit[1] : reply(500);
};
const redirect = (to) => reply(302, { location: to });

test('the redirect is read from a direct answer, a relative one, a wrapped one and one that takes two steps', async () => {
  let f = fakeDdg(() => redirect(SS_BASS));
  assert.deepEqual(await resolveDucky(f.doFetch, 'q'), { target: SS_BASS, status: 302, trail: '302' });
  f = fakeDdg(() => redirect('http://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-bass-tab-s81318'));
  assert.equal((await resolveDucky(f.doFetch, 'q')).target, SS_BASS, 'http is changed to https');
  f = fakeDdg(() => redirect('/l/?uddg=' + encodeURIComponent(UG_BASS)));
  assert.equal((await resolveDucky(f.doFetch, 'q')).target, UG_BASS, 'a wrapper on the search engine\'s own address');
  f = fakeDdg((_u, n) => (n === 1 ? redirect('https://duckduckgo.com/y.js?x=1') : redirect(UG_CHORDS)));
  const two = await resolveDucky(f.doFetch, 'q');
  assert.deepEqual([two.target, two.trail, f.calls.length], [UG_CHORDS, '302 > 302', 2]);
  f = fakeDdg(() => reply(200, {}, `<meta http-equiv="refresh" content="0;url=${SS_BASS}">`));
  assert.equal((await resolveDucky(f.doFetch, 'q')).target, SS_BASS);
});

test('the request is a plain GET that does not follow the redirect, with an honest identifier', async () => {
  const f = fakeDdg(() => redirect(SS_BASS));
  await resolveDucky(f.doFetch, "Runnin' Down a Dream Tom Petty bass tab site:songsterr.com");
  const c = f.calls[0];
  assert.equal(c.query, "!ducky Runnin' Down a Dream Tom Petty bass tab site:songsterr.com");
  assert.ok(c.url.startsWith('https://duckduckgo.com/?q='));
  assert.equal(c.init.method, 'GET');
  assert.equal(c.init.redirect, 'manual');
  assert.match(c.init.headers['User-Agent'], /^SetlistApp\/1\.0 \(\+https:\/\/timlawless\.github\.io\/setlists\/\)$/);
});

test('an answer without a usable redirect gives no target, with the status', async () => {
  for (const r of [reply(202), reply(403), reply(429), reply(500), reply(200, {}, '<html>an ordinary results page</html>'), reply(302, {})]) {
    const out = await resolveDucky(fakeDdg(() => r).doFetch, 'q');
    assert.equal(out.target, null); assert.equal(out.status, r.status);
  }
  const loop = await resolveDucky(fakeDdg(() => redirect('https://duckduckgo.com/again')).doFetch, 'q');
  assert.equal(loop.target, null); assert.equal(loop.trail, '302 > 302 > 302 > 302');
  assert.equal((await resolveDucky(fakeDdg(() => redirect('https://example.com/x')).doFetch, 'q')).target, 'https://example.com/x', 'another site is returned for the caller to reject');
});

test('searches are worded for each site and kind, with the main artist and without brackets', () => {
  assert.equal(mainArtist('Tom Petty and the Heartbreakers'), 'Tom Petty');
  assert.equal(mainArtist('Hall & Oates'), 'Hall & Oates');
  assert.equal(queryFor('Songsterr', TYPED, 'Tom Petty and the Heartbreakers', 'bass'), "Runnin' Down a Dream Tom Petty bass tab site:songsterr.com");
  assert.equal(queryFor('Ultimate Guitar', TYPED, 'Tom Petty', 'bass'), "Runnin' Down a Dream Tom Petty bass tab site:tabs.ultimate-guitar.com");
  assert.equal(queryFor('Ultimate Guitar', 'Hard to Handle (Live)', 'The Black Crowes', 'guitar'), 'Hard to Handle The Black Crowes chords site:tabs.ultimate-guitar.com');
  assert.equal(queryFor('Songsterr', TYPED, 'Tom Petty', 'guitar'), "Runnin' Down a Dream Tom Petty guitar tab site:songsterr.com");
});

test('both sites answer: a Songsterr and an Ultimate Guitar page, checked against the typed song', async () => {
  const f = fakeDdg(bySite({ 'songsterr.com': redirect(SS_BASS), 'tabs.ultimate-guitar.com': redirect(UG_BASS) }));
  const r = await lookupTabs(f.doFetch, TYPED, 'Tom Petty and the Heartbreakers', 'bass');
  assert.deepEqual(r.candidates.map((x) => x.id), ['songsterr:81318', 'ug:94700']);
  assert.deepEqual(r.candidates[0], { id: 'songsterr:81318', source: 'Songsterr', kind: 'Bass tab', track: 'Bass tab', title: 'Runnin Down A Dream', artist: 'Tom Petty', url: SS_BASS, views: 0, note: '' });
  assert.equal(r.candidates[1].url, UG_BASS);
  assert.equal(r.cacheable, true); assert.equal(r.note, undefined);
  assert.match(r.detail, /Songsterr: Runnin Down A Dream by Tom Petty accepted; Ultimate Guitar: Runnin Down A Dream by Tom Petty accepted/);
  assert.equal(f.calls.length, 2);
});

test('guitar view accepts a chords page or a guitar tab and rejects a bass page', async () => {
  let r = await lookupTabs(fakeDdg(bySite({ 'songsterr.com': redirect('https://www.songsterr.com/a/wsa/the-black-crowes-hard-to-handle-tab-s5'), 'tabs.ultimate-guitar.com': redirect(UG_CHORDS) })).doFetch, 'Hard to Handle', 'The Black Crowes', 'guitar');
  assert.deepEqual(r.candidates.map((x) => [x.source, x.kind]), [['Songsterr', 'Guitar tab'], ['Ultimate Guitar', 'Chords']]);
  r = await lookupTabs(fakeDdg(bySite({ 'songsterr.com': redirect(SS_BASS), 'tabs.ultimate-guitar.com': redirect(UG_CHORDS) })).doFetch, 'Hard to Handle', 'The Black Crowes', 'bass');
  assert.deepEqual(r.candidates, []);
  assert.match(r.note, /No close tab page was found/);
  assert.match(r.detail, /Ultimate Guitar: top result was a chords, not the kind asked for/);
});

test('a page for the wrong song, a live version or another site is not offered, and the note says why', async () => {
  const f = fakeDdg(bySite({ 'songsterr.com': redirect(SS_LIVE), 'tabs.ultimate-guitar.com': redirect('https://www.ultimate-guitar.com/artist/tom_petty_9673') }));
  const r = await lookupTabs(f.doFetch, TYPED, 'Tom Petty and the Heartbreakers', 'bass');
  assert.deepEqual(r.candidates, []);
  assert.equal(r.cacheable, true, 'a real "no match" is kept briefly');
  assert.match(r.note, /^No close tab page was found\. \(Songsterr: top result "Runnin Down A Dream Live At The Fillmore 1997" by "Tom Petty And The Heartbreakers" was a live, cover or other version/);
  assert.match(r.note, /Ultimate Guitar: top result was not a tab page \(www\.ultimate-guitar\.com\)/);
  const wrong = await lookupTabs(fakeDdg(bySite({ 'songsterr.com': redirect(SS_BASS), 'tabs.ultimate-guitar.com': redirect(UG_BASS) })).doFetch, 'Learning to Fly', 'Tom Petty', 'bass');
  assert.deepEqual(wrong.candidates, []);
  assert.match(wrong.detail, /was a different song/);
});

test('one site blocked: the other site\'s page is still offered; both blocked: a clear message and nothing is kept', async () => {
  let r = await lookupTabs(fakeDdg(bySite({ 'songsterr.com': reply(202), 'tabs.ultimate-guitar.com': redirect(UG_BASS) })).doFetch, TYPED, 'Tom Petty', 'bass');
  assert.deepEqual(r.candidates.map((x) => x.id), ['ug:94700']);
  assert.match(r.detail, /Songsterr: DuckDuckGo gave no redirect \(202\)/);
  assert.equal(r.cacheable, true);
  r = await lookupTabs(fakeDdg(() => reply(403)).doFetch, TYPED, 'Tom Petty', 'bass');
  assert.deepEqual(r.candidates, []);
  assert.equal(r.cacheable, false);
  assert.match(r.note, /^DuckDuckGo did not give the server a usable answer \(403 and 403\)\. The "Open best match" links below use your own phone instead\.$/);
  r = await lookupTabs(fakeDdg(() => new Error('network')).doFetch, TYPED, 'Tom Petty', 'bass');
  assert.equal(r.cacheable, false);
  assert.match(r.note, /not reached/);
});

test('a site\'s search that lands on the other site\'s page is not counted twice', async () => {
  const r = await lookupTabs(fakeDdg(bySite({ 'songsterr.com': redirect(UG_BASS), 'tabs.ultimate-guitar.com': redirect(UG_BASS) })).doFetch, TYPED, 'Tom Petty', 'bass');
  assert.deepEqual(r.candidates.map((x) => x.id), ['ug:94700']);
  assert.match(r.detail, /Songsterr: top result was not a tab page/);
});

test('a small typing slip does not hide the right page: Black Crows finds The Black Crowes', () => {
  assert.equal(scoreArtist('The Black Crowes', 'The Black Crows'), 50);
  assert.equal(scoreArtist('Black Crowes', 'The Black Crows'), 50);
  for (const url of [UG_CHORDS, 'https://www.songsterr.com/a/wsa/the-black-crowes-hard-to-handle-tab-s5']) {
    for (const [t, ar] of [['Hard to Handle', 'The Black Crows'], ['Hard to Handel', 'Black Crowes'], ['hard to handle', 'black crows']]) {
      const v = judge(pageFromUrl(url), t, ar); assert.ok(v.ok, `${url} / ${t} / ${ar}: ${v.why} (title ${v.titleScore}, artist ${v.artistScore})`);
    }
  }
  assert.equal(scoreArtist('Tom Petty and the Heartbreakers', 'Tom Petty and the Heartbreaker'), 50);
  assert.equal(scoreTitle('Dream Weaver', 'Dream Wevaer').score, 50, 'two neighbouring letters swapped');
});

test('short words, other artists and different songs are still told apart', () => {
  for (const [x, y] of [['night', 'light'], ['sally', 'sadly'], ['bigger', 'digger'], ['love', 'loves'], ['1996', '1997'], ['dream', 'drain'], ['from', 'form'], ['stop', 'spot'], ['night', 'ngiht'], ['crowes', 'crows'.slice(0, 4)]]) assert.equal(sameWord(x, y), false, `${x} / ${y}`);
  for (const [x, y] of [['crowes', 'crows'], ['dreams', 'dream'], ['handle', 'handel'], ['daniels', 'danielz']]) assert.equal(sameWord(x, y), true, `${x} / ${y}`);
  assert.equal(scoreArtist('Black Crowes', 'Black Keys'), 0);
  assert.equal(scoreTitle('Night Moves', 'Light Moves').score, 0);
  assert.equal(scoreTitle('Love', 'Loves').score, 0);
  assert.equal(judge(pageFromUrl(UG_CHORDS), 'Hard to Handle', 'The Black Keys').ok, false);
  assert.equal(judge(pageFromUrl(UG_CHORDS), 'Hard to Hold', 'The Black Crows').ok, false);
});

test('a slip in one of several named artists still finds the shared artist', () => {
  assert.equal(scoreArtist('Simon & Garfunkel', 'Garfunkle'), 30);
  assert.equal(scoreArtist('Simon & Garfunkel', 'Garfield'), 0);
});

test('a slip in a longer artist name still counts as "starts with"', () => {
  assert.equal(scoreArtist('Tom Pettty and the Heartbreakers', 'Tom Petty'), 40);
  assert.equal(scoreArtist('Tom Petty and the Heartbreakers', 'Tom Pettty'), 40);
});
