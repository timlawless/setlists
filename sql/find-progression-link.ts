// Supabase Edge Function: find-progression-link
// Finds the actual tab pages for a song on Songsterr and Ultimate Guitar, for the Guitar chords and Bass line boxes in Song Details.
// It asks the Tavily web-search API (a keyed service with a free monthly allowance) for pages on those two sites, keeps only addresses
// that really are a tab, chords or bass page, scores them against the typed title and artist, and returns a short list. It never
// fetches the pages themselves and never returns tab notation or lyrics. Songsterr's own search API is not used: it refuses requests
// from Supabase (429, then 403).
// Needs the secret TAVILY_API_KEY (Supabase, Edge Functions, Secrets). Deploy as find-progression-link with Verify JWT OFF;
// this function validates the signed-in user itself.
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
type Page = { source: string; kind: string; title: string; artist: string; url: string; id: string; version: number; views: number };

const base = (v: unknown): string =>
  String(v ?? '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
const norm = (v: unknown): string => base(v).replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim();
const slug = (v: unknown): string => norm(v).replace(/\s+/g, '-').replace(/^-|-$/g, '');
const decode = (v: unknown): string =>
  String(v ?? '').replace(/&#39;|&apos;/g, "'").replace(/&quot;/g, '"').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>');
const unslug = (s: string): string => s.replace(/[-_]+/g, ' ').replace(/\s+/g, ' ').trim();
const titleCase = (s: string): string => s.replace(/\b[a-z]/g, (c) => c.toUpperCase());
// Words are compared loosely so spelling differences do not hide the right song: "&" is "and", apostrophes disappear,
// and a dropped final g is the same word (runnin' and running both become runnin).
const words = (v: unknown): string[] =>
  base(v).replace(/&/g, ' and ').replace(/['\u2019`]/g, '').replace(/[^a-z0-9 ]/g, ' ').split(/\s+/).filter(Boolean)
    .map((w) => (w.length > 5 && w.endsWith('ing') ? w.slice(0, -1) : w));
const sameWords = (a: string[], b: string[]): boolean => a.length === b.length && a.every((w, i) => w === b[i]);
const startsWithWords = (long: string[], short: string[]): boolean => short.length > 0 && short.length <= long.length && short.every((w, i) => long[i] === w);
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
  return parts(actual).some((p) => mine.includes(p)) ? 30 : 0;
}
// "Tom Petty and the Heartbreakers" is searched as "Tom Petty": pages are filed under either name.
const mainArtist = (artist: string): string => artist.split(/\s+(?:and the|& the|feat\.?|ft\.?|featuring|with)\s+/i)[0].trim() || artist;

// Which kind of page an address is. Only real tab, chords and bass pages are kept; search pages, artist pages,
// forum threads, paid sheet music and other sites are not tab pages and never pass.
function parsePage(r: any): Page | null {
  const url = String(r?.url ?? '').split(/[?#]/)[0];
  const text = decode(`${r?.title ?? ''} ${r?.content ?? ''}`);
  let m = /^https:\/\/www\.songsterr\.com\/a\/wsa\/([a-z0-9-]+?)-(bass-tab|drum-tab|tab)-s(\d+)$/.exec(url);
  if (m) {
    if (m[2] === 'drum-tab') return null;
    const t = /^(.*?)\s+(?:Bass\s+)?Tab by /i.exec(decode(r?.title));
    const songTitle = t ? t[1].trim() : '';
    if (!songTitle) return null;
    const titleSlug = slug(songTitle);
    // the address is artist-title: the artist is what is left once the title (from the page title) is taken off the end
    if (!m[1].endsWith('-' + titleSlug)) return null;
    const artist = unslug(m[1].slice(0, -(titleSlug.length + 1)));
    return { source: 'Songsterr', kind: m[2] === 'bass-tab' ? 'Bass tab' : 'Guitar tab', title: songTitle, artist: titleCase(artist), url, id: `songsterr:${m[3]}`, version: 1, views: 0 };
  }
  m = /^https:\/\/tabs\.ultimate-guitar\.com\/tab\/([a-z0-9_-]+)\/([a-z0-9-]+)-(chords|tabs|bass)-(\d+)$/.exec(url);
  if (m) {
    const ver = /\(ver (\d+)\)/i.exec(text), views = /([\d,]{1,12})\s+views/i.exec(text);
    return {
      source: 'Ultimate Guitar', kind: m[3] === 'bass' ? 'Bass tab' : m[3] === 'tabs' ? 'Guitar tab' : 'Chords',
      title: titleCase(unslug(m[2])), artist: titleCase(unslug(m[1])), url, id: `ug:${m[4]}`,
      version: ver ? Number(ver[1]) : 1, views: views ? Number(views[1].replace(/,/g, '')) : 0,
    };
  }
  return null;
}

// Scores every page in the search answers and returns at most four: the best two from each site, taking turns (Songsterr first).
function rankPages(results: any[], title: string, artist: string, instrument: string): Candidate[] {
  const bass = instrument === 'bass', typed = decode(title).replace(/\u2019/g, "'").trim();
  const seen = new Set<string>();
  const scored = (Array.isArray(results) ? results : []).map((r, order) => ({ p: parsePage(r), order }))
    .filter((x) => x.p && (bass ? x.p.kind === 'Bass tab' : x.p.kind !== 'Bass tab'))
    .map((x) => {
      const p = x.p as Page, t = scoreTitle(p.title, title), a = scoreArtist(p.artist, artist);
      return { ...p, order: x.order, titleScore: t.score, artistScore: a, score: t.score + a - (t.variant ? 20 : 0), exact: p.title === typed, kindRank: p.kind === 'Chords' ? 0 : 1 };
    })
    .filter((x) => x.titleScore >= 20 && x.artistScore >= 30 && x.score >= 60)
    // best match first; for guitar, chords before a tab; the original version before "(ver 2)"; the more viewed; the typed spelling; then the search service's own order
    .sort((a, b) => b.score - a.score || a.kindRank - b.kindRank || a.version - b.version || b.views - a.views || Number(b.exact) - Number(a.exact) || a.order - b.order)
    .filter((x) => (seen.has(x.url) ? false : (seen.add(x.url), true)));
  const best = (source: string) => scored.filter((x) => x.source === source).slice(0, 2);
  const s = best('Songsterr'), u = best('Ultimate Guitar'), picked = [];
  for (let i = 0; i < 2; i++) { if (s[i]) picked.push(s[i]); if (u[i]) picked.push(u[i]); }
  return picked.map((x) => ({
    id: x.id, source: x.source, kind: x.kind, track: x.kind, title: x.title, artist: x.artist, url: x.url, views: x.views,
    note: [x.version > 1 ? `ver ${x.version}` : '', x.views ? `${x.views.toLocaleString('en-US')} views` : ''].filter(Boolean).join(' · '),
  }));
}

// ---- asking Tavily: one search per site, in parallel; a failure of one site still lets the other's pages through
type FetchLike = (url: string, init: { method: string; headers: Record<string, string>; body: string; signal?: AbortSignal }) => Promise<{ status: number; ok: boolean; json(): Promise<any> }>;
type Lookup = { candidates: Candidate[]; note?: string; detail: string; cacheable: boolean; status: number };
const SITES = [
  { name: 'Songsterr', domains: ['songsterr.com', 'www.songsterr.com'] },
  { name: 'Ultimate Guitar', domains: ['ultimate-guitar.com', 'tabs.ultimate-guitar.com'] },
];
function queryFor(site: string, title: string, artist: string, instrument: string): string {
  const t = stripBrackets(title).replace(/\s+/g, ' ').trim() || title, a = mainArtist(artist);
  if (instrument === 'bass') return `${t} ${a} bass tab`;
  return site === 'Ultimate Guitar' ? `${t} ${a} chords` : `${t} ${a} guitar tab`;
}
async function tavilySearch(doFetch: FetchLike, key: string, query: string, domains: string[], signal?: AbortSignal): Promise<{ status: number; results: any[] }> {
  const r = await doFetch('https://api.tavily.com/search', {
    method: 'POST', signal,
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${key}` },
    // basic depth costs 1 credit whatever the number of results (20 is the most); include_domains is a hard filter on the sites
    body: JSON.stringify({ query, search_depth: 'basic', max_results: 20, include_domains: domains, include_answer: false, include_raw_content: false }),
  });
  let results: any[] = [];
  if (r.ok) { try { const data = await r.json(); results = Array.isArray(data?.results) ? data.results : []; } catch { results = []; } }
  return { status: r.status, results };
}
function failureNote(status: number): string {
  if (!status) return 'The tab search service could not be reached; the search links below still work.';
  if (status === 401 || status === 403) return `The tab search service did not accept the key (${status}). Check the TAVILY_API_KEY secret. The search links below still work.`;
  if (status === 429) return 'The tab search service is busy right now (429). Try again in a minute; the search links below still work.';
  return `The tab search service returned ${status}; use the search links below instead.`;
}
// A plain-words account of what the searches found, for the grey line when nothing matches and for the function logs:
// how many pages came back, how many were tab pages, how many of the right kind, and the closest pages with their scores.
function explain(answers: { site: string; status: number; results: any[] }[], title: string, artist: string, instrument: string): string {
  const bass = instrument === 'bass', close: { text: string; total: number }[] = [];
  const parts = answers.map((a) => {
    if (a.status !== 200) return `${a.site}: search failed (${a.status || 'not reached'})`;
    const pages = a.results.map(parsePage).filter(Boolean) as Page[];
    const right = pages.filter((p) => (bass ? p.kind === 'Bass tab' : p.kind !== 'Bass tab'));
    for (const p of right) {
      const t = scoreTitle(p.title, title).score, ar = scoreArtist(p.artist, artist);
      close.push({ total: t + ar, text: `${p.source} "${p.title}" by "${p.artist}" (title ${t}, artist ${ar})` });
    }
    return `${a.site}: ${a.results.length} pages, ${pages.length} tab pages, ${right.length} of the right kind`;
  });
  const best = close.sort((x, y) => y.total - x.total).slice(0, 2).map((c) => c.text);
  return `${parts.join('; ')}.${best.length ? ' Closest: ' + best.join('; ') + '.' : ''}`;
}
async function lookupTabs(doFetch: FetchLike, key: string, title: string, artist: string, instrument: string, signal?: AbortSignal): Promise<Lookup> {
  const answers = await Promise.all(SITES.map((s) =>
    tavilySearch(doFetch, key, queryFor(s.name, title, artist, instrument), s.domains, signal).catch(() => ({ status: 0, results: [] as any[] }))));
  const failed = answers.filter((a) => a.status !== 200);
  if (failed.length === answers.length) return { candidates: [], cacheable: false, status: failed[0].status, note: failureNote(failed[0].status), detail: '' };
  const candidates = rankPages(answers.flatMap((a) => (a.status === 200 ? a.results : [])), title, artist, instrument);
  const detail = explain(answers.map((a, i) => ({ site: SITES[i].name, status: a.status, results: a.results })), title, artist, instrument);
  return {
    candidates, cacheable: failed.length === 0, status: 200, detail,
    note: candidates.length ? undefined : `No close tab page was found on Songsterr or Ultimate Guitar. (${detail})`,
  };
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

  const apiKey = Deno.env.get('TAVILY_API_KEY');
  if (!apiKey) return json({ candidates: [], source: 'Tavily', note: 'The tab search is not set up yet (the TAVILY_API_KEY secret is missing). The search links below still work.' });

  const key = `${instrument}|${title}|${artist}`.toLowerCase();
  const cached = cache.get(key);
  if (cached && Date.now() - cached.at < cached.ttl) return json({ candidates: cached.candidates, source: 'Tavily' });

  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 15000);
  try {
    const result = await lookupTabs(fetch as FetchLike, apiKey, title, artist, instrument, ctl.signal);
    // visible in the Supabase function logs (Edge Functions, find-progression-link, Logs)
    console.log(`find-progression-link: ${instrument} "${title}" / "${artist}": search service ${result.status}, ${result.candidates.length} result(s). ${result.detail}`);
    if (result.cacheable) {
      if (cache.size > 300) cache.delete(cache.keys().next().value as string);
      cache.set(key, { at: Date.now(), ttl: result.candidates.length ? TTL_FOUND : TTL_EMPTY, candidates: result.candidates });
    }
    return json({ candidates: result.candidates, source: 'Tavily', note: result.note });
  } catch (error) {
    return json({ candidates: [], source: 'Tavily', note: (error as Error).name === 'AbortError' ? 'The tab search took too long to answer.' : 'The tab search is temporarily unavailable.' });
  } finally { clearTimeout(timer); }
});
