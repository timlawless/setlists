"""Browser check for links added under Sheet music, tabs and other links.

Runs the real app/index.html in headless Chromium with the Supabase library replaced by a stub and one seeded song,
so it needs no account, no network and no database. It checks what the page does, which the Node tests cannot:
some browsers accept text such as "not a link at all" as an address, and Node does not.

One-time setup:   pip install playwright   then   playwright install chromium
Run from the repository root:   python test/browser/links-browser-check.py
It exits 0 when every check passes, and 1 otherwise. It is not run by `node --test`.
"""
import functools, http.server, json, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

APP = Path(__file__).resolve().parents[2] / 'app'
DIRTY = 'https://www.google.com/url?sa=t&rct=j&q=&esrc=s&ved=2ahUKEwjC&url=https%3A%2F%2Fwww.ultimate-guitar.com%2Fsong&usg=AOvVaw0m'
CLEAN = 'https://www.ultimate-guitar.com/song'
# A stand-in for supabase-js. Every database call fails like a lost connection, so queued changes stay queued and can be read.
STUB = """
const chain = () => new Proxy(function(){}, { get: (t,k) => k==='then' ? (res) => res({ data: null, error: { message: 'Failed to fetch' } }) : chain(), apply: () => chain() });
export const createClient = () => ({ auth: { onAuthStateChange: () => ({ data: { subscription: { unsubscribe(){} } } }), signOut: async () => ({}), signInWithPassword: async () => ({}), getSession: async () => ({ data: { session: null } }) }, from: () => chain(), rpc: () => chain(), functions: { invoke: async () => ({ data: null, error: { message: 'x' } }) } });
"""
song = {'id': 's1', 'band_id': 'b1', 'title': 'Song A', 'artist': 'X', 'version_label': '', 'bpm': 100, 'musical_key': 'C', 'time_signature': '4/4',
        'chords': '', 'root_notes': '', 'chords_url': None, 'bassline_url': None, 'notes': '', 'song_structure': '', 'lyrics_url': None,
        'youtube_url': None, 'spotify_url': None, 'moises_url': None, 'deleted_at': None, 'updated_at': '2026-01-01T00:00:00Z'}
seed = {
    'sb-test-auth-token': json.dumps({'user': {'id': 'u1', 'email': 't@x.com'}}),
    'c:u1:bands': json.dumps([{'role': 'owner', 'roles': [], 'last_setlist_id': 'sl1', 'bands': {'id': 'b1', 'name': 'Band', 'theme': {}, 'logo': None, 'slug': None}}]),
    'c:u1:sl:b1': json.dumps([{'id': 'sl1', 'name': 'Set 1'}]),
    'c:u1:items:sl1': json.dumps([{'id': 'it1', 'position': 1, 'songs': song}]),
    'band': 'b1', 'slb1': 'sl1', 'installHidden': '1', 'flashOk': '1',
}
results = []
def check(name, ok, detail=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + ('' if ok or not detail else '  [' + detail + ']'))

handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(APP))
handler.log_message = lambda *a, **k: None
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/index.html' % server.server_address[1]

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    ctx.route('**/cdn.jsdelivr.net/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body=STUB))
    ctx.add_init_script("(function(seed){ if(!sessionStorage.getItem('seeded')){ for (const k in seed) localStorage.setItem(k, seed[k]); sessionStorage.setItem('seeded','1'); } })(" + json.dumps(seed) + ")")
    pg = ctx.new_page(); errors = []; pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(url); pg.wait_for_selector('#list article', timeout=8000)
    pg.evaluate("window.__t=[]; new MutationObserver(()=>window.__t.push(document.getElementById('toast').textContent)).observe(document.getElementById('toast'),{childList:true,characterData:true,subtree:true})")
    toasts = lambda: pg.evaluate('window.__t')
    queue = lambda: json.loads(pg.evaluate("localStorage.getItem('q:u1')") or '[]')
    pg.click('#list article .rowmain')
    # Newer versions of the page keep the Sheet music, tabs and other links form inside a collapsed "More fields" section; older ones show it directly.
    reveal = lambda: pg.evaluate("document.querySelectorAll('details[data-more]').forEach((d) => { d.open = true; })")
    reveal(); pg.wait_for_selector('[data-l="url"]', state='visible')

    reveal(); pg.fill('[data-l="url"]', DIRTY); pg.fill('[data-l="label"]', 'Tab'); pg.click('[data-a="addlink"]'); pg.wait_for_timeout(300)
    adds = [o for o in queue() if o['t'] == 'linkAdd']
    check('a Google-wrapped link is queued as the clean address', adds and adds[-1]['row']['url'] == CLEAN, json.dumps(adds[-1:]))

    for junk in ('not a link at all', 'hello'):
        pg.wait_for_timeout(500); before = queue(); t0 = len(toasts())
        reveal(); pg.fill('[data-l="url"]', junk); pg.click('[data-a="addlink"]'); pg.wait_for_timeout(300)
        check('"%s" is refused with a message' % junk, any('valid web link' in x for x in toasts()[t0:]), str(toasts()[t0:]))
        check('"%s" queues nothing' % junk, queue() == before)

    t0 = len(toasts()); reveal(); pg.fill('[data-l="url"]', ''); pg.click('[data-a="addlink"]'); pg.wait_for_timeout(300)
    check('an empty box still says Add a link first', any('Add a link first' in x for x in toasts()[t0:]), str(toasts()[t0:]))
    check('no page errors', not errors, '; '.join(errors))
    browser.close()
server.shutdown()
print('RESULT: %d/%d passed' % (sum(results), len(results)))
sys.exit(0 if all(results) else 1)
