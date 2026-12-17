import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { stripTypeScriptTypes } from 'node:module';

// The ranking lives in sql/find-progression-link.ts (an Edge Function that cannot be imported here because it uses Deno). It sits
// between two marker comments and uses no Deno or imports, so these tests load that exact block, remove the TypeScript types and run it.
const src = readFileSync(new URL('../sql/find-progression-link.ts', import.meta.url), 'utf8');
const a = src.indexOf('// BEGIN ranking'), b = src.indexOf('// END ranking');
assert.ok(a > -1 && b > a, 'the ranking block markers must be in sql/find-progression-link.ts');
const js = stripTypeScriptTypes(src.slice(a, b) + '\nexport { rankSongs, searchPatterns, scoreArtist, scoreTitle, words, lookupSongsterr };\n');
const { rankSongs, searchPatterns, scoreArtist, scoreTitle, words, lookupSongsterr } = await import('data:text/javascript;base64,' + Buffer.from(js).toString('base64'));

// A hand-copied subset of a real Songsterr search response (Tom Petty, Runnin' Down a Dream), with its full track lists, plus unrelated songs.
const real = JSON.parse(readFileSync(new URL('./fixtures/songsterr-runnin-down-a-dream.json', import.meta.url), 'utf8'));
const ids = (r) => r.map((x) => x.id.replace('songsterr:', ''));

test('the real tab comes first for guitar whichever way the title and artist are typed', () => {
  for (const [title, artist] of [["Running Down a Dream", 'Tom Petty and the Heartbreakers'], ["Running Down a Dream", 'Tom Petty'], ["Runnin' Down a Dream", 'Tom Petty and the Heartbreakers'], ["Runnin' Down a Dream", 'Tom Petty'], ['runnin down a dream', 'tom petty & the heartbreakers']]) {
    const r = rankSongs(real, title, artist, 'guitar');
    assert.equal(ids(r)[0], '81318', `${title} / ${artist}: ${ids(r)}`);
    assert.equal(r[0].url, 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-tab-s81318');
  }
});

test('the guitar track shown is the popular lead guitar, not the first guitar-like track', () => {
  const [top] = rankSongs(real, "Runnin' Down a Dream", 'Tom Petty', 'guitar');
  assert.equal(top.trackName, 'Mike Campbell | Lead Guitar');
  assert.equal(top.views, 56063);
});

test('bass gets the bass page address (the page Tim linked) and the bass track', () => {
  const [top] = rankSongs(real, 'Running Down a Dream', 'Tom Petty and the Heartbreakers', 'bass');
  assert.equal(top.url, 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-bass-tab-s81318');
  assert.equal(top.track, 'Electric Bass (finger)');
  assert.equal(top.trackName, 'Jeff Lynne | Synth Bass');
});

test('near-empty uploads, live versions, covers and swapped artist/title entries are left out', () => {
  for (const instrument of ['guitar', 'bass']) {
    const r = ids(rankSongs(real, "Runnin' Down a Dream", 'Tom Petty and the Heartbreakers', instrument));
    for (const bad of ['7735294', '7241193', '7302770', '672890', '3662880', '5689178', '4820745', '2545742', '266178', '87577', '38608']) assert.ok(!r.includes(bad), `${instrument}: ${bad} should not be offered (${r})`);
    assert.deepEqual(r, ['81318', '23436']);
  }
});

test('a legitimate alternative version is offered after the main one, and labelled by its title', () => {
  const r = rankSongs(real, "Runnin' Down a Dream", 'Tom Petty', 'bass');
  assert.deepEqual(ids(r), ['81318', '23436']);
  assert.match(r[1].title, /With strings/);
});

test('a live version wins when the typed title asks for it', () => {
  const rows = [
    { songId: 1, artist: 'Band', title: 'Song', tracks: [{ instrument: 'Distortion Guitar', views: 5000, name: 'Lead', hash: 'guitar_a' }], popularTrackGuitar: 0 },
    { songId: 2, artist: 'Band', title: 'Song (Live)', tracks: [{ instrument: 'Distortion Guitar', views: 4000, name: 'Lead', hash: 'guitar_b' }], popularTrackGuitar: 0 },
  ];
  assert.deepEqual(ids(rankSongs(rows, 'Song', 'Band', 'guitar')), ['1', '2']);
  assert.deepEqual(ids(rankSongs(rows, 'Song (Live)', 'Band', 'guitar')), ['2', '1']);
});

test('spelling and punctuation differences do not hide a song', () => {
  assert.deepEqual(words("Runnin' Down a Dream"), words('Running Down a Dream'));
  assert.deepEqual(words('Summer of ’69'), words('Summer of 69'));
  assert.equal(scoreArtist('Hall and Oates', 'Hall & Oates'), 50);
  assert.equal(scoreArtist('The Black Crowes', 'Black Crowes'), 50);
  assert.equal(scoreArtist('Tom Petty', 'Tom Petty and the Heartbreakers'), 40);
  assert.equal(scoreArtist('Wednesday 13, Thomas Earl Petty', 'Tom Petty'), 0);
  assert.equal(scoreTitle('Dont Stop Believin', "Don't Stop Believing").score, 50);
});

test('Songsterr entries with a wrong artist are not offered, even with the exact title', () => {
  assert.deepEqual(rankSongs(real, "Runnin' Down a Dream", 'Luke Combs', 'bass').map((x) => x.artist), ['Luke Combs']);
  assert.deepEqual(rankSongs(real, "Runnin' Down a Dream", 'Someone Else', 'bass'), []);
});

test('a mislabelled guitar track is not chosen, a song with no bass track is not offered for bass, junk is skipped', () => {
  const rows = [
    { songId: 10, artist: 'A', title: 'T', popularTrackGuitar: 0, tracks: [{ instrument: 'Lead 6 (voice)', views: 9000, name: 'Keys', hash: 'guitar_x' }, { instrument: 'Overdriven Guitar', views: 50, name: 'Gtr', hash: 'guitar_y' }] },
    { songId: 11, artist: 'A', title: 'T', isJunk: true, tracks: [{ instrument: 'Electric Bass (finger)', views: 99999, name: '', hash: 'bass_z' }], popularTrackBass: 0 },
  ];
  const g = rankSongs(rows, 'T', 'A', 'guitar');
  assert.equal(g[0].trackName, 'Gtr');
  assert.deepEqual(rankSongs(rows, 'T', 'A', 'bass'), []);
});

test('a short title is not matched to a longer different one, and results are capped at four', () => {
  assert.equal(scoreTitle('Dream', 'Dream On').score, 0);
  const many = Array.from({ length: 9 }, (_, i) => ({ songId: 100 + i, artist: 'A', title: 'T', popularTrackBass: 0, tracks: [{ instrument: 'Electric Bass (finger)', views: 1000 + i, name: '', hash: 'bass_q' }] }));
  assert.equal(rankSongs([...many, ...many], 'T', 'A', 'bass').length, 4);
  assert.deepEqual(rankSongs('nonsense', 'T', 'A', 'bass'), []);
});

test('the search also tries the main artist when a backing band is named', () => {
  assert.deepEqual(searchPatterns("Runnin' Down a Dream (Live)", 'Tom Petty and the Heartbreakers'), ["Tom Petty and the Heartbreakers Runnin' Down a Dream", "Tom Petty Runnin' Down a Dream"]);
  assert.deepEqual(searchPatterns('Maneater', 'Hall & Oates'), ['Hall & Oates Maneater']);
  assert.deepEqual(searchPatterns('Born to Run', 'Bruce Springsteen & the E Street Band'), ['Bruce Springsteen & the E Street Band Born to Run', 'Bruce Springsteen Born to Run']);
});

test('a popular live version does not outrank the studio version unless live was asked for', () => {
  const rows = [
    { songId: 1, artist: 'Band', title: 'Song', tracks: [{ instrument: 'Distortion Guitar', views: 5000, name: 'Lead', hash: 'guitar_a' }], popularTrackGuitar: 0 },
    { songId: 2, artist: 'Band', title: 'Song (Live)', tracks: [{ instrument: 'Distortion Guitar', views: 400000, name: 'Lead', hash: 'guitar_b' }], popularTrackGuitar: 0 },
  ];
  assert.deepEqual(ids(rankSongs(rows, 'Song', 'Band', 'guitar')), ['1', '2']);
  assert.equal(ids(rankSongs(rows, 'Song live', 'Band', 'guitar'))[0], '2');
});

test('of two equal matches the more viewed tab comes first, whatever order Songsterr listed them in', () => {
  const row = (id, views) => ({ songId: id, artist: 'Band', title: 'Song', tracks: [{ instrument: 'Electric Bass (finger)', views, name: '', hash: 'bass_a' }], popularTrackBass: 0 });
  assert.deepEqual(ids(rankSongs([row(1, 400), row(2, 5000), row(3, 900)], 'Song', 'Band', 'bass')), ['2', '3', '1']);
});

// ---- asking Songsterr (fake answers and a fake clock: no network, no waiting)
const fake = (answers) => {
  const calls = [], sleeps = [];
  const doFetch = async (url, init) => {
    calls.push({ url: decodeURIComponent(url), init });
    const a = answers.shift() ?? { status: 500 };
    return { status: a.status, ok: a.status >= 200 && a.status < 300, headers: { get: (n) => (a.headers ?? {})[n.toLowerCase()] ?? null }, json: async () => { if (a.badJson) throw new Error('not json'); return a.rows ?? []; } };
  };
  return { doFetch, calls, sleeps, sleep: async (ms) => { sleeps.push(ms); } };
};
const run = (f, title = 'Running Down a Dream', artist = 'Tom Petty and the Heartbreakers', instrument = 'bass') => lookupSongsterr(f.doFetch, f.sleep, title, artist, instrument);

test('a popular first answer is used on its own: one request, a browser-compatible identifier, the right address', async () => {
  const f = fake([{ status: 200, rows: real }]);
  const r = await run(f);
  assert.equal(f.calls.length, 1);
  assert.equal(f.calls[0].url, 'https://www.songsterr.com/api/songs?pattern=Tom Petty and the Heartbreakers Running Down a Dream&size=20');
  assert.match(f.calls[0].init.headers['User-Agent'], /^Mozilla\/5\.0 \(compatible; SetlistApp\/1\.0/);
  assert.equal(r.candidates[0].url, 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-bass-tab-s81318');
  assert.equal(r.cacheable, true);
  assert.deepEqual(f.sleeps, []);
});

test('the second search (main artist alone) is only sent when the first found no popular tab, and its answers are merged', async () => {
  const f = fake([{ status: 200, rows: [] }, { status: 200, rows: real }]);
  const r = await run(f);
  assert.equal(f.calls.length, 2);
  assert.equal(f.calls[1].url, 'https://www.songsterr.com/api/songs?pattern=Tom Petty Running Down a Dream&size=20');
  assert.equal(r.candidates[0].id, 'songsterr:81318');
  const one = fake([{ status: 200, rows: [] }]);
  await run(one, 'Maneater', 'Hall & Oates');
  assert.equal(one.calls.length, 1, 'no second search when the artist has no backing band to drop');
});

test('a 429 is retried once after the pause Songsterr asks for, and the retry can succeed', async () => {
  const f = fake([{ status: 429, headers: { 'retry-after': '2' } }, { status: 200, rows: real }]);
  const r = await run(f);
  assert.deepEqual(f.sleeps, [2000]);
  assert.equal(f.calls.length, 2);
  assert.equal(f.calls[0].url, f.calls[1].url);
  assert.equal(r.candidates[0].id, 'songsterr:81318');
});

test('the pause is never longer than 3 seconds, and is 1.5 seconds when Songsterr does not say', async () => {
  let f = fake([{ status: 429, headers: { 'retry-after': '120' } }, { status: 200, rows: real }]); await run(f);
  assert.deepEqual(f.sleeps, [3000]);
  f = fake([{ status: 429 }, { status: 200, rows: real }]); await run(f);
  assert.deepEqual(f.sleeps, [1500]);
  f = fake([{ status: 429, headers: { 'retry-after': 'Wed, 21 Oct 2026 07:28:00 GMT' } }, { status: 200, rows: real }]); await run(f);
  assert.deepEqual(f.sleeps, [1500]);
});

test('two 429s in a row give a clear message, nothing is kept for next time, and the second search is not sent on top', async () => {
  const f = fake([{ status: 429 }, { status: 429 }]);
  const r = await run(f);
  assert.equal(f.calls.length, 2);
  assert.deepEqual(r.candidates, []);
  assert.equal(r.cacheable, false);
  assert.equal(r.status, 429);
  assert.match(r.note, /limiting requests right now \(429\)/);
});

test('other failures are reported with their number and are not kept', async () => {
  const f = fake([{ status: 503 }]);
  const r = await run(f);
  assert.equal(f.calls.length, 1);
  assert.match(r.note, /returned 503/);
  assert.equal(r.cacheable, false);
});

test('if the second search is refused, the first search\'s results are still offered', async () => {
  const rows = [{ songId: 5, artist: 'Tom Petty', title: 'Running Down a Dream', popularTrackBass: 0, tracks: [{ instrument: 'Electric Bass (finger)', views: 5, name: '', hash: 'bass_a' }] }];
  const f = fake([{ status: 200, rows }, { status: 429 }, { status: 429 }]);
  const r = await run(f);
  assert.equal(f.calls.length, 3);
  assert.deepEqual(r.candidates.map((x) => x.id), ['songsterr:5']);
  assert.equal(r.cacheable, true);
});

test('an unreadable answer counts as no match, not as a crash', async () => {
  const r = await run(fake([{ status: 200, badJson: true }, { status: 200, badJson: true }]));
  assert.deepEqual(r.candidates, []);
  assert.match(r.note, /No close Songsterr tab match/);
});
