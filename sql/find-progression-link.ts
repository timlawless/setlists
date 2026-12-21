// Supabase Edge Function: find-progression-link
// Finds the best-matching tab page for a song on Songsterr and on Ultimate Guitar, for the Guitar chords and Bass line boxes in Song Details.
// For each site it asks DuckDuckGo the "ducky" (I'm feeling ducky) question, which answers with a redirect to the top search result, and
// reads where that redirect points. It then checks that the address really is a tab, chords or bass page of the right kind, and that the
// title and artist in the address match what was typed. Only a page that passes is returned, so the app can offer Open and Use.
// It never fetches the pages themselves and never returns tab notation or lyrics. No API key is needed.
// Songsterr's own search API is not used (it refuses requests from Supabase) and neither is a paid search service (free allowances ran out).
// DuckDuckGo has no official API for this: if it ever refuses the server, the app falls back to links opened from the person's own phone.
// Deploy as find-progression-link with Verify JWT OFF; this function validates the signed-in user itself.
import { createClient } from 'jsr:@supabase/supabase-js@2';

const cors = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, 'Content-Type': 'application/json' } });

// BEGIN ranking (no Deno and no imports: test/progression-ranking.test.mjs loads this exact block and drives it with recorded answers)
type Candidate = { id: string; source: string; kind: string; track: string; title: string; artist: string; url: string; note: string; views: number };
type Page = { source: string; kind: string; url: string; id: string; artistText: string; titleText: string; slugText: string };

const UA = 'SetlistApp/1.0 (+https://timlawless.github.io/setlists/)';
const base = (v: unknown): string =>
  String(v ?? '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
const unslug = (s: string): string => s.replace(/[-_]+/g, ' ').replace(/\s+/g, ' ').trim();
const titleCase = (s: string): string => s.replace(/\b[a-z]/g, (c) => c.toUpperCase());
// Words are compared loosely so spelling differences do not hide the right song: "&" is "and", apostrophes disappear,
// and a dropped final g is the same word (runnin' and running both become runnin).
const words = (v: unknown): string[] =>
  base(v).replace(/&/g, ' and ').replace(/['\u2019`]/g, '').replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter(Boolean)
    .map((w) => (w.length > 5 && w.endsWith('ing') ? w.slice(0, -1) : w));
// Two words are the same word when they are equal, or a likely typing slip apart: one letter missing or extra (words of 5 or more
// letters), two neighbouring letters swapped (6 or more) or one letter different (7 or more). Short words must match exactly, so
// night and light, or bigger and digger, stay different words.
function sameWord(a: string, b: string): boolean {
  if (a === b) return true;
  if (Math.abs(a.length - b.length) > 1) return false;
  if (a.length === b.length) {
    if (a.length < 6) return false;
    const diff: number[] = [];
    for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) diff.push(i);
    if (diff.length === 1) return a.length >= 7;
    return diff.length === 2 && diff[1] === diff[0] + 1 && a[diff[0]] === b[diff[1]] && a[diff[1]] === b[diff[0]];
  }
  const [s, l] = a.length < b.length ? [a, b] : [b, a];
  if (s.length < 5) return false;
  for (let i = 0; i < l.length; i++) if (l.slice(0, i) + l.slice(i + 1) === s) return true;
  return false;
}
const sameWords = (a: string[], b: string[]): boolean => a.length === b.length && a.every((w, i) => sameWord(w, b[i]));
const startsWithWords = (long: string[], short: string[]): boolean => short.length > 0 && short.length <= long.length && short.every((w, i) => sameWord(long[i], w));
const stripBrackets = (v: string): string => v.replace(/\([^)]*\)|\[[^\]]*\]/g, ' ').replace(/\s[-\u2013]\s.*$/, ' ');
const VARIANT = /\b(live|acoustic|cover|karaoke|tribute|remix|demo|instrumental|unplugged|rehearsal|version|lesson|backing|strings|session|medley)\b/;

// 50 = same title, 45 = same title once (brackets) and " - ..." are ignored, 20 = one title starts with the other
function scoreTitle(actual: string, wanted: string): { score: number; variant: boolean } {
  const aw = words(actual), ww = words(wanted);
  const variant = VARIANT.test(base(actual)) && !VARIANT.test(base(wanted));
  if (sameWords(aw, ww)) return { score: 50, variant: false };
  const ac = words(stripBrackets(actual)), wc = words(stripBrackets(wanted));
  if (ac.length && sameWords(ac, wc)) return { score: 45, variant };
  if ((aw.length >= 3 && startsWithWords(ww, aw)) || (ww.length >= 1 && startsWithWords(aw, ww))) return { score: 20, variant };
  return { score: 0, variant };
}
const artistWords = (v: string): string[] => {
  const w = words(String(v).replace(/\b(feat|ft|featuring)\b.*$/i, ' '));
  return w[0] === 'the' ? w.slice(1) : w;
};
// 50 = same artist, 40 = one name starts with the other ("Tom Petty" and "Tom Petty and the Heartbreakers"), 30 = they share a named artist
function scoreArtist(actual: string, wanted: string): number {
  const aw = artistWords(actual), ww = artistWords(wanted);
  if (!aw.length || !ww.length) return 0;
  if (sameWords(aw, ww)) return 50;
  if (startsWithWords(aw, ww) || startsWithWords(ww, aw)) return 40;
  const parts = (v: string) => String(v).split(/\s*(?:,|\/|\band\b|&)\s*/i).map((x) => artistWords(x).join(' ')).filter(Boolean);
  const mine = parts(wanted);
  return parts(actual).some((p) => mine.some((m) => sameWords(p.split(' '), m.split(' ')))) ? 30 : 0;
}
// "Tom Petty and the Heartbreakers" is searched as "Tom Petty": pages are filed under either name.
const mainArtist = (artist: string): string => artist.split(/\s+(?:and the|& the|feat\.?|ft\.?|featuring|with)\s+/i)[0].trim() || artist;

// ---- reading an address: which site and which kind of page it is (addresses that are not tab pages never pass)
function pageFromUrl(raw: string): Page | null {
  const url = String(raw ?? '').split(/[?#]/)[0].replace(/\/$/, '');
  let m = /^https:\/\/www\.songsterr\.com\/a\/wsa\/([a-z0-9-]+?)-(bass-tab|drum-tab|tab)-s(\d+)$/.exec(url);
  if (m) return m[2] === 'drum-tab' ? null : { source: 'Songsterr', kind: m[2] === 'bass-tab' ? 'Bass tab' : 'Guitar tab', url, id: `songsterr:${m[3]}`, artistText: '', titleText: '', slugText: m[1] };
  m = /^https:\/\/tabs\.ultimate-guitar\.com\/tab\/([a-z0-9_-]+)\/([a-z0-9-]+)-(chords|tabs|bass)-(\d+)$/.exec(url);
  if (m) return { source: 'Ultimate Guitar', kind: m[3] === 'bass' ? 'Bass tab' : m[3] === 'tabs' ? 'Guitar tab' : 'Chords', url, id: `ug:${m[4]}`, artistText: unslug(m[1]), titleText: unslug(m[2]), slugText: '' };
  return null;
}
type Verdict = { ok: boolean; why: string; title: string; artist: string; titleScore: number; artistScore: number };
// Does this page match the typed song? A Songsterr address is artist-title in one piece, so every split point is tried and the best one kept.
function judge(p: Page, title: string, artist: string): Verdict {
  const tries: { a: string; t: string }[] = p.slugText
    ? (() => { const tokens = unslug(p.slugText).split(' '); return tokens.slice(1).map((_, i) => ({ a: tokens.slice(0, i + 1).join(' '), t: tokens.slice(i + 1).join(' ') })); })()
    : [{ a: p.artistText, t: p.titleText }];
  let best: Verdict = { ok: false, why: 'the address does not name a song', title: '', artist: '', titleScore: 0, artistScore: 0 }, bestTotal = -1;
  for (const x of tries) {
    const t = scoreTitle(x.t, title), a = scoreArtist(x.a, artist), total = t.score + a - (t.variant ? 20 : 0);
    if (total <= bestTotal) continue;
    bestTotal = total;
    const why = t.variant ? 'a live, cover or other version' : t.score < 20 ? 'a different song' : a < 30 ? 'a different artist' : total < 60 ? 'not a close enough match' : '';
    best = { ok: !why, why, title: titleCase(x.t), artist: titleCase(x.a), titleScore: t.score, artistScore: a };
  }
  return best;
}

// ---- asking DuckDuckGo where its "ducky" redirect points
type Reply = { status: number; headers: { get(name: string): string | null }; text(): Promise<string> };
type FetchLike = (url: string, init: { method: string; redirect: string; headers: Record<string, string>; signal?: AbortSignal }) => Promise<Reply>;
type Resolved = { target: string | null; status: number; trail: string };
type Lookup = { candidates: Candidate[]; note?: string; detail: string; cacheable: boolean; status: number };
const SITES = [
  { name: 'Songsterr', host: 'songsterr.com' },
  { name: 'Ultimate Guitar', host: 'tabs.ultimate-guitar.com' },
];
function queryFor(site: string, title: string, artist: string, instrument: string): string {
  const t = stripBrackets(title).replace(/\s+/g, ' ').trim() || title, a = mainArtist(artist);
  const host = SITES.find((s) => s.name === site)?.host ?? '';
  const what = instrument === 'bass' ? 'bass tab' : site === 'Ultimate Guitar' ? 'chords' : 'guitar tab';
  return `${t} ${a} ${what} site:${host}`;
}
// Search engines sometimes send the person through their own address first; this finds the real destination inside it.
function unwrap(u: string): string {
  try {
    const x = new URL(u);
    if (/(^|\.)duckduckgo\.com$/.test(x.hostname) && x.searchParams.get('uddg')) return x.searchParams.get('uddg') as string;
    if (/(^|\.)google\.[a-z.]+$/.test(x.hostname) && x.pathname === '/url') return x.searchParams.get('url') || x.searchParams.get('q') || u;
  } catch { /* not an address */ }
  return u;
}
function fromBody(body: string): string | null {
  const meta = /<meta[^>]+http-equiv=["']refresh["'][^>]*content=["'][^"']*url=([^"']+)["']/i.exec(body);
  if (meta) return meta[1].replace(/&amp;/g, '&');
  const uddg = /uddg=([^&"'\s<]+)/.exec(body);
  if (uddg) { try { return decodeURIComponent(uddg[1]); } catch { return null; } }
  const js = /location\.(?:replace|assign)\(\s*["']([^"']+)["']|location\.href\s*=\s*["']([^"']+)["']/.exec(body);
  return js ? (js[1] ?? js[2]).replace(/\\u0026/g, '&').replace(/\\\//g, '/') : null;
}
async function resolveDucky(doFetch: FetchLike, query: string, signal?: AbortSignal): Promise<Resolved> {
  let url = `https://duckduckgo.com/?q=${encodeURIComponent('!ducky ' + query)}`;
  const trail: string[] = [];
  for (let hop = 0; hop < 4; hop++) {
    const r = await doFetch(url, { method: 'GET', redirect: 'manual', headers: { 'User-Agent': UA, Accept: 'text/html,*/*' }, signal });
    trail.push(String(r.status));
    let next: string | null = null;
    if (r.status >= 300 && r.status < 400) next = r.headers.get('location');
    else if (r.status === 200) next = fromBody((await r.text().catch(() => '')).slice(0, 40000));
    if (!next) return { target: null, status: r.status, trail: trail.join(' > ') };
    let abs: string;
    try { abs = unwrap(new URL(next, url).toString()); } catch { return { target: null, status: r.status, trail: trail.join(' > ') }; }
    const host = new URL(abs).hostname;
    if (!/(^|\.)duckduckgo\.com$/.test(host) && !/(^|\.)google\./.test(host)) return { target: abs.replace(/^http:/, 'https:'), status: r.status, trail: trail.join(' > ') };
    url = abs; // still on the search engine's own address: follow once more
  }
  return { target: null, status: 0, trail: trail.join(' > ') };
}

async function lookupTabs(doFetch: FetchLike, title: string, artist: string, instrument: string, signal?: AbortSignal): Promise<Lookup> {
  const wantBass = instrument === 'bass';
  const answers = await Promise.all(SITES.map((s) =>
    resolveDucky(doFetch, queryFor(s.name, title, artist, instrument), signal).catch(() => ({ target: null, status: 0, trail: 'not reached' } as Resolved))));
  const candidates: Candidate[] = [], notes: string[] = [];
  answers.forEach((a, i) => {
    const site = SITES[i].name;
    if (!a.target) { notes.push(`${site}: DuckDuckGo gave no redirect (${a.trail || a.status})`); return; }
    const p = pageFromUrl(a.target);
    if (!p || p.source !== site) { notes.push(`${site}: top result was not a tab page (${new URL(a.target).hostname})`); return; }
    if (wantBass ? p.kind !== 'Bass tab' : p.kind === 'Bass tab') { notes.push(`${site}: top result was a ${p.kind.toLowerCase()}, not the kind asked for`); return; }
    const v = judge(p, title, artist);
    if (!v.ok) { notes.push(`${site}: top result "${v.title}" by "${v.artist}" was ${v.why} (title ${v.titleScore}, artist ${v.artistScore})`); return; }
    notes.push(`${site}: ${v.title} by ${v.artist} accepted`);
    candidates.push({ id: p.id, source: p.source, kind: p.kind, track: p.kind, title: v.title, artist: v.artist, url: p.url, views: 0, note: '' });
  });
  const detail = notes.join('; ');
  const gotAny = answers.some((a) => a.target);
  if (!gotAny) {
    const status = answers[0].status || answers[1].status;
    return { candidates: [], cacheable: false, status, detail, note: `DuckDuckGo did not give the server a usable answer (${answers.map((a) => a.trail).join(' and ') || 'no reply'}). The "Open best match" links below use your own phone instead.` };
  }
  return { candidates, cacheable: true, status: 200, detail, note: candidates.length ? undefined : `No close tab page was found. (${detail})` };
}
// END ranking

const cache = new Map<string, { at: number; ttl: number; candidates: Candidate[] }>();
const TTL_FOUND = 6 * 60 * 60 * 1000, TTL_EMPTY = 10 * 60 * 1000;
Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: cors });
  if (req.method !== 'POST') return json({ error: 'Use POST' }, 405);

  const supabase = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_ANON_KEY')!);
  const token = (req.headers.get('Authorization') ?? '').replace(/^Bearer\s+/i, '');
  const { data: auth, error: authErr } = await supabase.auth.getUser(token);
  if (authErr || !auth?.user) return json({ error: 'Please sign in first' }, 401);

  let body: { title?: string; artist?: string; instrument?: string };
  try { body = await req.json(); } catch { return json({ error: 'Bad request' }, 400); }
  const title = String(body.title ?? '').trim().slice(0, 120);
  const artist = String(body.artist ?? '').trim().slice(0, 120);
  const instrument = body.instrument === 'bass' ? 'bass' : 'guitar';
  if (!title || !artist) return json({ candidates: [], note: 'A song title and artist are needed.' });

  const key = `${instrument}|${title}|${artist}`.toLowerCase();
  const cached = cache.get(key);
  if (cached && Date.now() - cached.at < cached.ttl) return json({ candidates: cached.candidates, source: 'DuckDuckGo' });

  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 15000);
  try {
    const result = await lookupTabs(fetch as unknown as FetchLike, title, artist, instrument, ctl.signal);
    // visible in the Supabase function logs (Edge Functions, find-progression-link, Logs)
    console.log(`find-progression-link: ${instrument} "${title}" / "${artist}": ${result.candidates.length} result(s). ${result.detail}`);
    if (result.cacheable) {
      if (cache.size > 300) cache.delete(cache.keys().next().value as string);
      cache.set(key, { at: Date.now(), ttl: result.candidates.length ? TTL_FOUND : TTL_EMPTY, candidates: result.candidates });
    }
    return json({ candidates: result.candidates, source: 'DuckDuckGo', note: result.note });
  } catch (error) {
    return json({ candidates: [], source: 'DuckDuckGo', note: (error as Error).name === 'AbortError' ? 'The tab lookup took too long to answer.' : 'The tab lookup is temporarily unavailable.' });
  } finally { clearTimeout(timer); }
});
