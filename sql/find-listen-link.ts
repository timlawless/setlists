// Supabase Edge Function: find-listen-link
// Searches public YouTube and Spotify catalogues and returns specific recording URLs.
// Uses public web catalogue search only; it never accesses a user's account or private library.
import { createClient } from 'jsr:@supabase/supabase-js@2';

const cors = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, 'Content-Type': 'application/json' } });
const UA = 'Mozilla/5.0 (compatible; SetlistApp/1.0; +https://timlawless.github.io/setlists/)';

type Candidate = { title: string; artist: string; detail: string; url: string; score: number };
const cache = new Map<string, { at: number; candidates: Candidate[] }>();
const TTL = 5 * 60 * 1000;
const norm = (v: unknown) => String(v ?? '').toLowerCase().normalize('NFKD')
  .replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim();
const NOISE = /\b(live|cover|karaoke|tribute|remix|reaction|nightcore|slowed|sped up|instrumental|8d audio|lyrics video)\b/i;
function scoreResult(title: string, artist: string, queryTitle: string, queryArtist: string, popularity = 0): number {
  const t = norm(title), q = norm(queryTitle), a = norm(artist), qa = norm(queryArtist);
  let score = 0;
  if (t === q) score += 100;
  else if (t.startsWith(q) || q.startsWith(t)) score += 55;
  else if (t.includes(q)) score += 30;
  if (qa) {
    if (a === qa) score += 65;
    else if (a.includes(qa) || qa.includes(a)) score += 35;
    else score -= 25;
  }
  if (NOISE.test(title)) score -= 90;
  score += Math.min(20, Math.max(0, popularity) / 5);
  return score;
}
function textRuns(v: any): string {
  if (typeof v?.simpleText === 'string') return v.simpleText;
  if (Array.isArray(v?.runs)) return v.runs.map((r: any) => r.text || '').join('');
  return '';
}
function walkVideos(node: any, out: any[] = []): any[] {
  if (!node || typeof node !== 'object') return out;
  if (node.videoRenderer?.videoId) out.push(node.videoRenderer);
  for (const value of Object.values(node)) {
    if (Array.isArray(value)) value.forEach((x) => walkVideos(x, out));
    else if (value && typeof value === 'object') walkVideos(value, out);
  }
  return out;
}
async function youtubeSearch(title: string, artist: string): Promise<Candidate[]> {
  const query = `${artist} ${title} official audio`.trim();
  // Use the current WEB client key/version rather than a hard-coded stale version.
  const home = await fetch('https://www.youtube.com/', {
    headers: { 'User-Agent': UA, 'Accept-Language': 'en-US,en;q=0.9' },
    signal: AbortSignal.timeout(12000),
  });
  if (!home.ok) throw new Error(`YouTube homepage returned ${home.status}`);
  const html = await home.text();
  const apiKey = html.match(/"INNERTUBE_API_KEY":"([^"]+)"/)?.[1];
  const clientVersion = html.match(/"INNERTUBE_CLIENT_VERSION":"([^"]+)"/)?.[1];
  if (!apiKey || !clientVersion) throw new Error('YouTube search configuration was not available');
  const response = await fetch(`https://www.youtube.com/youtubei/v1/search?key=${encodeURIComponent(apiKey)}&prettyPrint=false`, {
    method: 'POST',
    headers: { 'User-Agent': UA, 'Content-Type': 'application/json', 'Origin': 'https://www.youtube.com', 'Referer': 'https://www.youtube.com/' },
    body: JSON.stringify({
      context: { client: { clientName: 'WEB', clientVersion, hl: 'en', gl: 'US' } },
      query,
    }),
    signal: AbortSignal.timeout(15000),
  });
  if (!response.ok) throw new Error(`YouTube search returned ${response.status}`);
  const data = await response.json();
  if (data?.error) throw new Error('YouTube returned a search error');
  const seen = new Set<string>();
  return walkVideos(data).map((v: any) => {
    const name = textRuns(v.title), channel = textRuns(v.ownerText) || textRuns(v.shortBylineText) || textRuns(v.channelText);
    const views = textRuns(v.viewCountText);
    const popularity = Number(views.replace(/[^0-9]/g, '')) || 0;
    return {
      title: name, artist: channel, detail: [textRuns(v.lengthText), views].filter(Boolean).join(' · '),
      url: `https://www.youtube.com/watch?v=${v.videoId}`,
      score: scoreResult(name, channel, title, artist, Math.log10(popularity + 1) * 10),
    };
  }).filter((c: Candidate) => c.title && c.url && !NOISE.test(c.title) && !seen.has(c.url) && Boolean(seen.add(c.url)))
    .sort((a: Candidate, b: Candidate) => b.score - a.score).slice(0, 8);
}
async function spotifyToken(): Promise<string> {
  // Spotify's public web-player token endpoint replaced the old HTML token scrape.
  const response = await fetch('https://open.spotify.com/get_access_token?reason=transport&productType=web_player', {
    headers: { 'User-Agent': UA, Accept: 'application/json' },
    signal: AbortSignal.timeout(12000),
  });
  if (!response.ok) throw new Error(`Spotify token endpoint returned ${response.status}`);
  const data = await response.json();
  if (typeof data?.accessToken !== 'string' || !data.accessToken) {
    throw new Error('Spotify public catalogue token was not available');
  }
  return data.accessToken;
}
async function spotifySearch(title: string, artist: string): Promise<Candidate[]> {
  const token = await spotifyToken();
  const q = `${artist} ${title}`.trim();
  const url = new URL('https://api.spotify.com/v1/search');
  url.searchParams.set('q', q); url.searchParams.set('type', 'track'); url.searchParams.set('limit', '10'); url.searchParams.set('market', 'TC');
  const response = await fetch(url, {
    headers: { Authorization: `Bearer ${token}`, 'User-Agent': UA },
    signal: AbortSignal.timeout(12000),
  });
  if (!response.ok) throw new Error(`Spotify search returned ${response.status}`);
  const data = await response.json();
  const rows = Array.isArray(data?.tracks?.items) ? data.tracks.items : [];
  return rows.map((track: any) => {
    const artists = Array.isArray(track.artists) ? track.artists.map((a: any) => a.name).join(', ') : '';
    const album = track.album?.name || '';
    return {
      title: String(track.name || ''), artist: artists, detail: [album, track.album?.release_date?.slice(0, 4)].filter(Boolean).join(' · '),
      url: track.external_urls?.spotify || '', score: scoreResult(track.name, artists, title, artist, Number(track.popularity) || 0),
    };
  }).filter((c: Candidate) => c.title && c.url && !NOISE.test(c.title))
    .sort((a: Candidate, b: Candidate) => b.score - a.score).slice(0, 8);
}
Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: cors });
  if (req.method !== 'POST') return json({ error: 'Use POST' }, 405);
  const supabase = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_ANON_KEY')!);
  const token = (req.headers.get('Authorization') ?? '').replace(/^Bearer\s+/i, '');
  const { data: auth, error: authErr } = await supabase.auth.getUser(token);
  if (authErr || !auth?.user) return json({ error: 'Please sign in first' }, 401);
  let body: { title?: string; artist?: string; provider?: string };
  try { body = await req.json(); } catch { return json({ error: 'Bad request' }, 400); }
  const title = String(body.title ?? '').trim().slice(0, 120);
  const artist = String(body.artist ?? '').trim().slice(0, 120);
  const provider = String(body.provider ?? '').toLowerCase();
  if (!title) return json({ error: 'A title is needed' }, 400);
  if (!['youtube', 'spotify', 'both'].includes(provider)) return json({ error: 'Choose YouTube, Spotify or both' }, 400);
  const key = `${provider}:${norm(title)}|${norm(artist)}`;
  const hit = cache.get(key);
  if (hit && Date.now() - hit.at < TTL) return json({ candidates: hit.candidates, provider });
  const sources = provider === 'both' ? ['youtube', 'spotify'] : [provider];
  const settled = await Promise.allSettled(sources.map((source) =>
    source === 'youtube' ? youtubeSearch(title, artist) : spotifySearch(title, artist)
  ));
  const candidates: Candidate[] = [];
  const failures: string[] = [];
  settled.forEach((result, i) => {
    const source = sources[i];
    if (result.status === 'fulfilled') {
      candidates.push(...result.value.map((candidate) => ({
        ...candidate,
        detail: [source === 'youtube' ? 'YouTube' : 'Spotify', candidate.detail].filter(Boolean).join(' · '),
      })));
    } else {
      const reason = result.reason instanceof Error ? result.reason.message : String(result.reason);
      console.error(`Listen lookup failed (${source}):`, reason);
      failures.push(source === 'youtube' ? 'YouTube search is temporarily unavailable.' : 'Spotify search is temporarily unavailable.');
    }
  });
  candidates.sort((a, b) => b.score - a.score);
  const result = candidates.slice(0, 12);
  const note = [failures.join(' '), result.length ? '' : 'No recordings matched that title and artist.'].filter(Boolean).join(' ');
  cache.set(key, { at: Date.now(), candidates: result });
  return json({ candidates: result, provider, note });
});
