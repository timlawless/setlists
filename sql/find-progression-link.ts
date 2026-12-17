// Supabase Edge Function: find-progression-link
// Returns direct Songsterr tab pages (the guitar page, or the bass page which opens on the bass track). It does not fetch or return tab notation.
// Songsterr's keyless JSON search endpoint is unofficial; keep requests small and handle outages gracefully.
// Deploy as find-progression-link with Verify JWT OFF; this function validates the signed-in user itself.
import { createClient } from 'jsr:@supabase/supabase-js@2';

const cors = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, 'Content-Type': 'application/json' } });
// BEGIN ranking (no Deno and no imports: test/progression-ranking.test.mjs loads this exact block and drives it with fake answers)
type Candidate = { id: string; title: string; artist: string; url: string; track: string; trackName: string; views: number };

const base = (v: unknown): string =>
  String(v ?? '').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '');
const norm = (v: unknown): string => base(v).replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim();
const slug = (v: unknown): string => norm(v).replace(/\s+/g, '-').replace(/^-|-$/g, '');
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
const trackViews = (t: any): number => Math.max(0, Number(t?.views) || 0);
const isInstrument = (track: any, instrument: string): boolean => {
  const inst = base(track?.instrument);
  return instrument === 'bass' ? inst.includes('bass') || String(track?.hash ?? '').startsWith('bass_') : inst.includes('guitar') && !inst.includes('bass');
};
// Songsterr says which track is the popular one for each instrument; if that is not a real guitar or bass track, take the most viewed one.
function pickTrack(song: any, instrument: string): any {
  const tracks: any[] = Array.isArray(song?.tracks) ? song.tracks : [];
  const idx = tracks.map((t, i) => (isInstrument(t, instrument) ? i : -1)).filter((i) => i >= 0);
  if (!idx.length) return null;
  const popular = Number(instrument === 'bass' ? song?.popularTrackBass : song?.popularTrackGuitar);
  const pick = idx.includes(popular) ? popular : idx.reduce((best, i) => (trackViews(tracks[i]) > trackViews(tracks[best]) ? i : best), idx[0]);
  return tracks[pick];
}

function rankSongs(rows: any[], title: string, artist: string, instrument: string): Candidate[] {
  const seen = new Set<string>();
  const scored = (Array.isArray(rows) ? rows : []).map((song) => {
    const songTitle = String(song?.title ?? ''), songArtist = String(song?.artist ?? '');
    const id = String(song?.songId ?? song?.id ?? '');
    const track = song?.isJunk === true ? null : pickTrack(song, instrument);
    const t = scoreTitle(songTitle, title), a = scoreArtist(songArtist, artist);
    const score = t.score + a - (t.variant ? 20 : 0);
    const views = trackViews(track);
    return { songTitle, songArtist, id, track, views, titleScore: t.score, artistScore: a, score, rank: score + 3 * Math.log10(views + 1) };
  }).filter((x) => x.id && x.track && x.titleScore >= 20 && x.artistScore >= 30 && x.score >= 60)
    .sort((a, b) => b.rank - a.rank)
    .filter((x) => (seen.has(x.id) ? false : (seen.add(x.id), true)));
  // Songsterr also holds many near-empty uploads of the same song: when a clearly popular tab exists, leave those out.
  const best = scored.reduce((m, x) => Math.max(m, x.views), 0);
  return scored.filter((x) => best < 100 || x.views * 200 >= best).slice(0, 4).map((x) => ({
    id: `songsterr:${x.id}`, title: x.songTitle, artist: x.songArtist,
    track: String(x.track?.instrument ?? (instrument === 'bass' ? 'Bass' : 'Guitar')),
    trackName: String(x.track?.name ?? ''), views: x.views,
    // the bass page has its own address, and it opens on the bass track
    url: `https://www.songsterr.com/a/wsa/${slug(x.songArtist)}-${slug(x.songTitle)}-${instrument === 'bass' ? 'bass-tab' : 'tab'}-s${x.id}`,
  }));
}

// One or two Songsterr searches: the artist as typed, and the main artist alone when a backing band is named ("Tom Petty and the Heartbreakers").
function searchPatterns(title: string, artist: string): string[] {
  const t = stripBrackets(title).replace(/\s+/g, ' ').trim() || title;
  const main = artist.split(/\s+(?:and the|& the|feat\.?|ft\.?|featuring|with)\s+/i)[0].trim();
  const out = [`${artist} ${t}`.trim()];
  if (main && main.toLowerCase() !== artist.toLowerCase()) out.push(`${main} ${t}`.trim());
  return out;
}
// ---- asking Songsterr: one search, a single retry when it says "too many requests", the second search only when needed
const UA = 'Mozilla/5.0 (compatible; SetlistApp/1.0; +https://timlawless.github.io/setlists/)';
type FetchLike = (url: string, init: { headers: Record<string, string>; signal?: AbortSignal }) => Promise<{ status: number; ok: boolean; headers: { get(name: string): string | null }; json(): Promise<any> }>;
type Lookup = { candidates: Candidate[]; note?: string; cacheable: boolean; status: number };

async function songsterrSearch(doFetch: FetchLike, sleep: (ms: number) => Promise<void>, pattern: string, signal?: AbortSignal): Promise<{ status: number; rows: any[] }> {
  const url = `https://www.songsterr.com/api/songs?pattern=${encodeURIComponent(pattern)}&size=20`;
  for (let attempt = 0; ; attempt++) {
    const r = await doFetch(url, { headers: { 'User-Agent': UA, Accept: 'application/json' }, signal });
    if (r.status === 429 && attempt === 0) { // wait as long as Songsterr asks, but never more than 3 seconds, then try once more
      const asked = Number(r.headers.get('retry-after'));
      await sleep(Math.min(3000, Number.isFinite(asked) && asked > 0 ? asked * 1000 : 1500));
      continue;
    }
    let rows: any[] = [];
    if (r.ok) { try { const data = await r.json(); rows = Array.isArray(data) ? data : []; } catch { rows = []; } }
    return { status: r.status, rows };
  }
}

async function lookupSongsterr(doFetch: FetchLike, sleep: (ms: number) => Promise<void>, title: string, artist: string, instrument: string, signal?: AbortSignal): Promise<Lookup> {
  const patterns = searchPatterns(title, artist);
  const first = await songsterrSearch(doFetch, sleep, patterns[0], signal);
  if (first.status !== 200) { // a failed answer is never kept, and the second search is not sent on top of it
    return {
      candidates: [], cacheable: false, status: first.status,
      note: first.status === 429 ? 'Songsterr is limiting requests right now (429). Try again in a minute; the search links below still work.' : `Songsterr search returned ${first.status}; use the search links below instead.`,
    };
  }
  let rows = first.rows;
  let candidates = rankSongs(rows, title, artist, instrument);
  // the second search (main artist alone) is only worth asking for when the first found no clearly popular tab
  if (patterns[1] && !candidates.some((c) => c.views >= 1000)) {
    const second = await songsterrSearch(doFetch, sleep, patterns[1], signal);
    if (second.status === 200) { rows = rows.concat(second.rows); candidates = rankSongs(rows, title, artist, instrument); }
  }
  return { candidates, cacheable: true, status: 200, note: candidates.length ? undefined : 'No close Songsterr tab match with the requested instrument was found.' };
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
  if (cached && Date.now() - cached.at < cached.ttl) return json({ candidates: cached.candidates, source: 'Songsterr' });

  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 20000);
  try {
    const result = await lookupSongsterr(fetch as FetchLike, (ms) => new Promise((resolve) => setTimeout(resolve, ms)), title, artist, instrument, ctl.signal);
    // visible in the Supabase function logs (Edge Functions, find-progression-link, Logs)
    console.log(`find-progression-link: ${instrument} "${title}" / "${artist}": Songsterr ${result.status}, ${result.candidates.length} result(s)`);
    if (result.cacheable) {
      if (cache.size > 300) cache.delete(cache.keys().next().value as string);
      cache.set(key, { at: Date.now(), ttl: result.candidates.length ? TTL_FOUND : TTL_EMPTY, candidates: result.candidates });
    }
    return json({ candidates: result.candidates, source: 'Songsterr', note: result.note });
  } catch (error) {
    return json({ candidates: [], source: 'Songsterr', note: (error as Error).name === 'AbortError' ? 'Songsterr took too long to answer.' : 'Songsterr is temporarily unavailable.' });
  } finally { clearTimeout(timer); }
});
