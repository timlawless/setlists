"""Browser check for the first-time journey: join link, new account, welcome card, empty states and load failures.

Runs the real app/index.html in headless Chromium with the Supabase library replaced by a small in-memory fake
(sign-up, sign-in, join_band, invite_preview and simple table queries), so it needs no account, no network and no
real database. It checks what the page does with that fake. It does not check row-level security, real email
or a real phone: those are manual checks (see docs/go-live-checklist.md).

One-time setup:   pip install playwright   then   playwright install chromium
Run from the repository root:   python test/browser/onboarding-browser-check.py
It exits 0 when every check passes, and 1 otherwise. It is not run by `node --test`.
"""
import copy, functools, http.server, json, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

APP = Path(__file__).resolve().parents[2] / 'app'

SEED = {
    'users': [{'id': 'u-jo', 'email': 'jo@example.com', 'password': 'password1'}],
    'profiles': [{'id': 'u-jo', 'display_name': 'Jo'}],
    'bands': [{'id': 'b1', 'name': 'Harbour Nights', 'theme': {}, 'logo': None, 'slug': None}],
    # Jo (the owner) last looked at the SECOND setlist. A new member must not inherit that.
    'band_members': [{'band_id': 'b1', 'user_id': 'u-jo', 'role': 'owner', 'roles': [], 'last_setlist_id': 'sl2'}],
    'band_invites': [
        {'id': 'i1', 'band_id': 'b1', 'code': 'VIEW1234', 'role': 'viewer', 'expires_at': '2999-01-01T00:00:00Z'},
        {'id': 'i2', 'band_id': 'b1', 'code': 'EDIT5678', 'role': 'editor', 'expires_at': '2999-01-01T00:00:00Z'},
    ],
    'setlists': [
        {'id': 'sl1', 'band_id': 'b1', 'name': 'Saturday Set 1', 'created_at': '2026-01-01', 'deleted_at': None},
        {'id': 'sl2', 'band_id': 'b1', 'name': 'Wedding Acoustic', 'created_at': '2026-02-01', 'deleted_at': None},
    ],
    'songs': [
        {'id': 's1', 'band_id': 'b1', 'title': 'Mustang Sally', 'artist': 'Wilson Pickett', 'bpm': 109, 'musical_key': 'C', 'time_signature': '4/4', 'chords': '', 'root_notes': '', 'notes': '', 'deleted_at': None, 'updated_at': '2026-01-01T00:00:00Z'},
        {'id': 's2', 'band_id': 'b1', 'title': 'Hard to Handle', 'artist': 'The Black Crowes', 'bpm': 104, 'musical_key': 'B', 'time_signature': '4/4', 'chords': '', 'root_notes': '', 'notes': '', 'deleted_at': None, 'updated_at': '2026-01-01T00:00:00Z'},
    ],
    'setlist_songs': [
        {'id': 'x1', 'band_id': 'b1', 'setlist_id': 'sl1', 'song_id': 's1', 'position': 1, 'deleted_at': None},
        {'id': 'x2', 'band_id': 'b1', 'setlist_id': 'sl1', 'song_id': 's2', 'position': 2, 'deleted_at': None},
        {'id': 'x3', 'band_id': 'b1', 'setlist_id': 'sl2', 'song_id': 's2', 'position': 1, 'deleted_at': None},
    ],
}

# A stand-in for supabase-js with an in-memory database kept in localStorage so a page reload keeps its data.
FAKE = r"""
const db = window.__db;
const save = () => localStorage.setItem('__db', JSON.stringify(db));
const KEY = 'sb-test-auth-token';
const listeners = [];
const readSession = () => { try { const s = JSON.parse(localStorage.getItem(KEY)); return s && s.user ? s : null; } catch { return null; } };
const setSession = (user) => { const s = user ? { user: { id: user.id, email: user.email } } : null; if (s) localStorage.setItem(KEY, JSON.stringify(s)); else localStorage.removeItem(KEY); return s; };
const emit = (ev, s) => setTimeout(() => listeners.forEach((cb) => cb(ev, s)), 0);
const NET = { data: null, error: { message: 'Failed to fetch' } };
class Q {
  constructor(t) { this.t = t; this.f = []; this.op = 'select'; this.ret = false; this.ord = null; this.one = null; }
  select() { if (this.op !== 'select') this.ret = true; return this; }
  update(v) { this.op = 'update'; this.v = v; return this; }
  insert(v) { this.op = 'insert'; this.v = v; return this; }
  delete() { this.op = 'delete'; return this; }
  eq(c, v) { this.f.push((r) => r[c] === v); return this; }
  is(c, v) { this.f.push((r) => (r[c] ?? null) === v); return this; }
  order(c) { this.ord = c; return this; }
  limit() { return this; }
  maybeSingle() { this.one = 'maybe'; return this; }
  single() { this.one = 'single'; return this; }
  then(res, rej) { return Promise.resolve(this.run()).then(res, rej); }
  expand(r) {
    const o = { ...r };
    if (this.t === 'band_members') { o.bands = db.bands.find((b) => b.id === r.band_id); o.profiles = db.profiles.find((p) => p.id === r.user_id) || null; }
    if (this.t === 'setlist_songs') o.songs = db.songs.find((s) => s.id === r.song_id);
    return o;
  }
  run() {
    if (window.__failNet) return NET;
    const rows = db[this.t] || (db[this.t] = []);
    const hit = rows.filter((r) => this.f.every((f) => f(r)));
    let out;
    if (this.op === 'select') { out = hit.map((r) => this.expand(r)); if (this.ord) out.sort((a, b) => (a[this.ord] > b[this.ord] ? 1 : a[this.ord] < b[this.ord] ? -1 : 0)); }
    else if (this.op === 'update') { hit.forEach((r) => Object.assign(r, this.v)); out = this.ret ? hit.map((r) => ({ id: r.id })) : null; save(); }
    else if (this.op === 'insert') { // like the real database, fill in an id and a creation time when the app sends none
      const a = [].concat(this.v); a.forEach((r, k) => { const row = { deleted_at: null, ...r }; if (!row.id) row.id = 'g' + Date.now() + k; if (!row.created_at) row.created_at = new Date().toISOString(); rows.push(row); a[k] = row; }); out = this.ret ? a : null; save(); }
    else { db[this.t] = rows.filter((r) => !hit.includes(r)); out = this.ret ? hit : null; save(); }
    if (this.one) { if (!out || !out.length) return this.one === 'single' ? { data: null, error: { code: 'PGRST116', message: 'no rows' } } : { data: null, error: null }; out = out[0]; }
    return { data: out, error: null };
  }
}
const me = () => { const s = readSession(); return s ? s.user : null; };
export const createClient = () => ({
  auth: {
    onAuthStateChange: (cb) => { listeners.push(cb); setTimeout(() => cb('INITIAL_SESSION', readSession()), 0); return { data: { subscription: { unsubscribe() {} } } }; },
    getSession: async () => ({ data: { session: readSession() } }),
    getUser: async () => { const u = me(); return u ? { data: { user: u }, error: null } : { data: { user: null }, error: { status: 401, message: 'no session' } }; }, // the app confirms a saved sign-in with this; it is not affected by the lost-connection switch, which only fails data calls
    signUp: async ({ email, password, options }) => {
      if (window.__failNet) return NET;
      if (db.users.some((u) => u.email === email)) return { data: { user: { identities: [] }, session: null }, error: null };
      const u = { id: 'u-' + email.split('@')[0], email, password }; db.users.push(u);
      db.profiles.push({ id: u.id, display_name: (options && options.data && options.data.display_name) || email.split('@')[0] }); save();
      const s = setSession(u); emit('SIGNED_IN', s);
      return { data: { user: { ...s.user, identities: [{}] }, session: s }, error: null };
    },
    signInWithPassword: async ({ email, password }) => {
      const u = db.users.find((x) => x.email === email && x.password === password);
      if (!u) return { data: null, error: { code: 'invalid_credentials', message: 'Invalid login credentials' } };
      const s = setSession(u); emit('SIGNED_IN', s); return { data: { session: s }, error: null };
    },
    signOut: async () => { setSession(null); emit('SIGNED_OUT', null); return {}; },
  },
  from: (t) => new Q(t),
  rpc: (fn, a) => {
    if (window.__failNet) return Promise.resolve(NET);
    if (fn === 'invite_preview') { const i = db.band_invites.find((x) => x.code === a.p_code); const b = i && db.bands.find((x) => x.id === i.band_id); return Promise.resolve({ data: i ? [{ band_name: b.name, role: i.role }] : [], error: null }); }
    if (fn === 'band_member_emails') { // SQL v19: members of the band get every member's email; anyone else gets nothing; db.no_member_emails stands for "v19 not run yet"
      if (db.no_member_emails) return Promise.resolve({ data: null, error: { code: 'PGRST202', message: 'Could not find the function public.band_member_emails' } });
      const u = me(); const inBand = u && db.band_members.some((m) => m.band_id === a.p_band && m.user_id === u.id);
      return Promise.resolve({ data: inBand ? db.band_members.filter((m) => m.band_id === a.p_band).map((m) => ({ user_id: m.user_id, email: (db.users.find((x) => x.id === m.user_id) || {}).email || null })) : [], error: null });
    }
    if (fn === 'join_band') {
      const u = me(); const i = db.band_invites.find((x) => x.code === a.p_code);
      if (!u) return Promise.resolve({ data: null, error: { code: 'P0001', message: 'not authenticated' } });
      if (!i) return Promise.resolve({ data: null, error: { code: 'P0001', message: 'invalid or expired invite code' } });
      if (!db.band_members.some((m) => m.band_id === i.band_id && m.user_id === u.id)) db.band_members.push({ band_id: i.band_id, user_id: u.id, role: i.role, roles: [], last_setlist_id: null });
      save(); return Promise.resolve({ data: i.band_id, error: null });
    }
    return Promise.resolve({ data: null, error: { code: 'P0001', message: 'unknown function' } });
  },
  functions: { invoke: async () => ({ data: null, error: { message: 'x' } }) },
});
"""

results = []
def check(name, ok, extra=''):
    results.append(bool(ok)); print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(extra)) if (extra and not ok) else ''))

def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(APP)); handler.log_message = lambda *a, **k: None
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler); threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, 'http://127.0.0.1:%d/index.html' % server.server_address[1]

def open_page(browser, url, db, signed_in=None, net_down=False, width=390, hash_=''):
    ctx = browser.new_context(viewport={'width': width, 'height': 800}, service_workers='block', has_touch=width < 900, is_mobile=width < 900)
    ctx.route('**/cdn.jsdelivr.net/**', lambda r: r.fulfill(status=200, content_type='application/javascript', body=FAKE))
    init = "if(!localStorage.getItem('__db')){localStorage.setItem('__db',%s);%s}window.__db=JSON.parse(localStorage.getItem('__db'));window.__failNet=%s;" % (
        json.dumps(json.dumps(db)),
        ("localStorage.setItem('sb-test-auth-token',%s);" % json.dumps(json.dumps({'user': {'id': signed_in[0], 'email': signed_in[1]}}))) if signed_in else '',
        'true' if net_down else 'false')
    ctx.add_init_script(init)
    pg = ctx.new_page(); errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(url + hash_)
    return ctx, pg, errors

def shown(pg, sel):
    return pg.evaluate("(s)=>{const e=document.querySelector(s);return !!e&&!e.hidden&&e.offsetParent!==null}", sel)

def text(pg, sel):
    return pg.evaluate("(s)=>{const e=document.querySelector(s);return e?e.innerText:''}", sel)

def dbnow(pg):
    return pg.evaluate("JSON.parse(localStorage.getItem('__db'))")

def main():
    server, url = serve()
    with sync_playwright() as p:
        b = p.chromium.launch()

        # 1. A new person follows an invitation link (Viewer) and creates an account
        db = copy.deepcopy(SEED)
        ctx, pg, errs = open_page(b, url, db, hash_='#join-VIEW1234')
        pg.wait_for_selector('#authForm:not([hidden])')
        pg.wait_for_function("document.querySelector('#authTitle').textContent.includes('Join Harbour Nights')", timeout=5000)
        check('1a invitation page names the band', 'Join Harbour Nights' in text(pg, '#authTitle'))
        pg.fill('#email', 'sam@example.com'); pg.fill('#pw', 'password1'); pg.fill('#pw2', 'password1'); pg.click('#authGo')
        pg.wait_for_selector('#welcome:not([hidden])', timeout=8000)
        w = text(pg, '#welcome')
        check('1b welcome card names the band and the access level', 'Welcome to Harbour Nights!' in w and 'Viewer' in w, w[:120])
        check('1c the setlist list is already open (not an empty page)', shown(pg, '#sl') and len(pg.query_selector_all('#list article')) == 2)
        check('1d first-created setlist is chosen, not the owner\'s last-used one', pg.input_value('#setlist') == 'sl1', pg.input_value('#setlist'))
        check('1e the card lists both setlists and marks the one showing', pg.query_selector_all('#welcome [data-wsl]').__len__() == 2 and 'Saturday Set 1 (showing now)' in w)
        pg.check('#wRoles input[value="guitarist"]'); pg.wait_for_timeout(500)
        row = [m for m in dbnow(pg)['band_members'] if m['user_id'] == 'u-sam'][0]
        check('1f ticking an instrument saves it on the member\'s own row', row['roles'] == ['guitarist'], row)
        check('1g the card stays and keeps the tick', shown(pg, '#welcome') and pg.is_checked('#wRoles input[value="guitarist"]'))
        pg.click('#welcome [data-wsl="sl2"]'); pg.wait_for_timeout(600)
        check('1h choosing another setlist opens it and hides the card', pg.input_value('#setlist') == 'sl2' and not shown(pg, '#welcome') and len(pg.query_selector_all('#list article')) == 1)
        pg.reload(); pg.wait_for_selector('#list article', timeout=8000); pg.wait_for_timeout(500)
        check('1i after a reload the card is gone and the chosen setlist is remembered', not shown(pg, '#welcome') and pg.input_value('#setlist') == 'sl2')
        check('1j the owner\'s own last-used setlist was not changed by the new member', [m for m in dbnow(pg)['band_members'] if m['user_id'] == 'u-jo'][0]['last_setlist_id'] == 'sl2')
        check('1k no JavaScript errors', not errs, errs); ctx.close()

        # 2. An existing member signs in again: no welcome card
        ctx, pg, errs = open_page(b, url, copy.deepcopy(SEED), signed_in=('u-jo', 'jo@example.com'))
        pg.wait_for_selector('#list article', timeout=8000)
        check('2a an existing member sees no welcome card and her own last setlist', not shown(pg, '#welcome') and pg.input_value('#setlist') == 'sl2')
        check('2b no JavaScript errors', not errs, errs); ctx.close()

        # 3. New account without a code, then the code typed in (Editor), in a band with no setlists
        db = copy.deepcopy(SEED); db['setlists'] = []; db['setlist_songs'] = []
        ctx, pg, errs = open_page(b, url, db)
        pg.wait_for_selector('#chooseNew'); pg.click('#chooseNew')
        pg.fill('#name', 'Kai'); pg.fill('#email', 'kai@example.com'); pg.fill('#pw', 'password1'); pg.fill('#pw2', 'password1'); pg.click('#authGo')
        pg.wait_for_selector('#nobands:not([hidden])', timeout=8000)
        check('3a without a code the person is told how to join', 'invite code' in text(pg, '#nobands'))
        pg.fill('#joinCode2', 'edit5678'); pg.click('#joinBand2')
        pg.wait_for_selector('#welcome:not([hidden])', timeout=8000)
        check('3b a typed code also shows the welcome card', 'Editor' in text(pg, '#welcome'))
        check('3c an editor with no setlists is told to create one and has the box', 'Create the first one' in text(pg, '#welcome') and shown(pg, '#slNew2') and 'Create the first setlist' in text(pg, '#noslMsg'))
        pg.click('#wDone'); check('3d Got it hides the card', not shown(pg, '#welcome'))
        check('3e no JavaScript errors', not errs, errs); ctx.close()

        # 4. A viewer in a band with no setlists
        db = copy.deepcopy(SEED); db['setlists'] = []; db['setlist_songs'] = []
        ctx, pg, errs = open_page(b, url, db, hash_='#join-VIEW1234')
        pg.wait_for_selector('#authForm:not([hidden])'); pg.wait_for_timeout(300)
        pg.fill('#email', 'viv@example.com'); pg.fill('#pw', 'password1'); pg.fill('#pw2', 'password1'); pg.click('#authGo')
        pg.wait_for_selector('#welcome:not([hidden])', timeout=8000)
        check('4a the card says the band has no setlist yet and who can make one', 'Ask an Owner, Admin or Editor' in text(pg, '#welcome'))
        check('4b the page below explains it too and offers no create box', 'Ask an Owner, Admin or Editor' in text(pg, '#noslMsg') and not shown(pg, '#slNew2'))
        check('4c no JavaScript errors', not errs, errs); ctx.close()

        # 5. The first setlist has no songs
        db = copy.deepcopy(SEED); db['setlist_songs'] = [r for r in db['setlist_songs'] if r['setlist_id'] != 'sl1']
        ctx, pg, errs = open_page(b, url, db, hash_='#join-VIEW1234')
        pg.wait_for_selector('#authForm:not([hidden])'); pg.wait_for_timeout(300)
        pg.fill('#email', 'eli@example.com'); pg.fill('#pw', 'password1'); pg.fill('#pw2', 'password1'); pg.click('#authGo')
        pg.wait_for_selector('#welcome:not([hidden])', timeout=8000)
        e = text(pg, '#emptySl')
        check('5a an empty setlist says so in plain words and points to the other setlists', shown(pg, '#emptySl') and 'no songs yet' in e and 'different setlist' in e, e)
        check('5b the card offers the other setlist', shown(pg, '#welcome [data-wsl="sl2"]'))
        check('5c no JavaScript errors', not errs, errs); ctx.close()

        # 6. The band cannot be loaded (no connection, nothing saved yet), then it can
        ctx, pg, errs = open_page(b, url, copy.deepcopy(SEED), signed_in=('u-jo', 'jo@example.com'), net_down=True)
        pg.wait_for_selector('#loadFail:not([hidden])', timeout=8000)
        check('6a a load failure is not reported as "not in a band"', shown(pg, '#loadFail') and not shown(pg, '#nobands') and not shown(pg, '#nosl'))
        pg.evaluate('window.__failNet=false'); pg.click('#loadRetry'); pg.wait_for_selector('#list article', timeout=8000)
        check('6b Try again loads the band', not shown(pg, '#loadFail') and len(pg.query_selector_all('#list article')) >= 1)
        check('6c no JavaScript errors', not errs, errs); ctx.close()

        # 7. Wide screen: the welcome card sits above the two panes without breaking them
        ctx, pg, errs = open_page(b, url, copy.deepcopy(SEED), width=1100, hash_='#join-EDIT5678')
        pg.wait_for_selector('#authForm:not([hidden])'); pg.wait_for_timeout(300)
        pg.fill('#email', 'wes@example.com'); pg.fill('#pw', 'password1'); pg.fill('#pw2', 'password1'); pg.click('#authGo')
        pg.wait_for_selector('#welcome:not([hidden])', timeout=8000); pg.wait_for_timeout(500)
        check('7a on a wide screen the card, the list and the song panel all show', shown(pg, '#welcome') and shown(pg, '#list') and shown(pg, '#pane .detail-ui'))
        check('7b no horizontal overflow', not pg.evaluate("document.documentElement.scrollWidth>innerWidth"))
        check('7c no JavaScript errors', not errs, errs); ctx.close()
        b.close()
    server.shutdown()
    print('%d of %d checks passed' % (sum(results), len(results)))
    return 0 if all(results) else 1

if __name__ == '__main__':
    sys.exit(main())
