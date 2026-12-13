"""Browser check for the confirmation messages shown when links are saved in Song Details.

Uses the in-memory stand-in for Supabase from test/browser/onboarding-browser-check.py, extended here with a minimal
apply_offline_operation for the operations this check uses (song edits, linkAdd, linkDel), so each save really goes through
the app's durable queue and is applied to the stand-in database. It runs in headless Chromium only; it never touches a real
Supabase project, and it cannot show how a real phone draws the toast (see docs/go-live-checklist.md, section B20).

One-time setup:   pip install playwright   then   playwright install chromium
Run from the repository root:   python test/browser/link-feedback-browser-check.py
It exits 0 when every check passes, and 1 otherwise. It is not run by `node --test`.
"""
import copy, importlib.util, json, sys
sys.dont_write_bytecode = True
from pathlib import Path
from playwright.sync_api import sync_playwright

spec = importlib.util.spec_from_file_location('ob', Path(__file__).with_name('onboarding-browser-check.py'))
ob = importlib.util.module_from_spec(spec); spec.loader.exec_module(ob)
check, text = ob.check, ob.text

UID = '3f2c1d4e-5a6b-4c7d-8e9f-0a1b2c3d4e5f'   # the durable queue only accepts a UUID user id, as real Supabase ids are
ob.SEED = json.loads(json.dumps(ob.SEED).replace('u-jo', UID))
ob.SEED['song_links'] = []
JO = (UID, 'jo@example.com')

# The three link lookups (Listen, lyrics, chords and bass) get canned replies; each new Listen lookup returns a different link.
inv = "functions: { invoke: async () => ({ data: null, error: { message: 'x' } }) },"
assert ob.FAKE.count(inv) == 1, 'the stand-in changed: update this check'
ob.FAKE = ob.FAKE.replace(inv, r"""functions: { invoke: async (name, o) => { const b = o.body;
    if (name === 'find-listen-link') { window.__n = (window.__n || 0) + 1; return { data: { candidates: [{ title: b.title, artist: b.artist, detail: 'YouTube', url: 'https://www.youtube.com/watch?v=listen' + window.__n }], note: '' }, error: null }; }
    if (name === 'find-lyrics-link') return { data: { candidates: [{ title: b.title, artist: b.artist, source: 'Test site', match: 'exact', url: 'https://lyrics.example.com/song' }], note: '' }, error: null };
    if (name === 'find-progression-link') return { data: { candidates: [{ title: b.title, artist: b.artist, track: 'Guitar', url: 'https://www.songsterr.com/a/wsa/test-tab-s1' }], note: '' }, error: null };
    return { data: null, error: { message: 'x' } }; } },""")

marker = "    return Promise.resolve({ data: null, error: { code: 'P0001', message: 'unknown function' } });"
assert ob.FAKE.count(marker) == 1, 'the stand-in changed: update this check'
ob.FAKE = ob.FAKE.replace(marker, r"""    if (fn === 'apply_offline_operation') {
      const o = a.p_operation; (window.__ops = window.__ops || []).push(o.t);
      if (o.t === 'song') { const r = db.songs.find((x) => x.id === o.sid); if (r) Object.assign(r, o.set); }
      else if (o.t === 'linkAdd') { db.song_links = db.song_links || []; if (!db.song_links.some((r) => r.id === o.row.id)) db.song_links.push({ deleted_at: null, created_at: new Date().toISOString(), ...o.row }); }
      else if (o.t === 'linkDel') { const r = (db.song_links || []).find((x) => x.id === o.id); if (r) r.deleted_at = o.at; }
      save(); return Promise.resolve({ data: { status: 'applied' }, error: null });
    }
""" + marker)

def start(b, url, width, role=None):
    db = copy.deepcopy(ob.SEED)
    if role: db['band_members'][0]['role'] = role
    ctx, pg, errs = ob.open_page(b, url, db, signed_in=JO, width=width)
    pg.wait_for_selector('#sl:not([hidden]), #nosl:not([hidden])', timeout=8000); pg.wait_for_timeout(500)
    pg.select_option('#setlist', 'sl1'); pg.wait_for_timeout(600)
    return ctx, pg, errs

def open_song(pg, width, title='Mustang Sally'):
    row = pg.locator('#list article', has_text=title).first
    row.locator('.rowmain').click(); pg.wait_for_timeout(300)
    art = '#list article.open' if width < 900 else '#pane article'
    pg.evaluate("(a) => { document.querySelector(a + ' details[data-more]').open = true; }", art); pg.wait_for_timeout(100)
    return art

def setf(pg, art, field, value):
    pg.evaluate("([a, f, v]) => { const el = document.querySelector(a + ' [data-f=\"' + f + '\"]'); el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); }", [art, field, value])

def save(pg, art):
    pg.evaluate("document.querySelector('#toast').textContent = ''"); pg.evaluate("document.querySelector('#toast').classList.remove('on')")
    pg.click(art + ' [data-a="save"]'); pg.wait_for_timeout(900)

def toast(pg): return pg.evaluate("document.querySelector('#toast').textContent")
def bad(pg): return pg.evaluate("document.querySelector('#toast').classList.contains('bad')")
def shown(pg): return pg.evaluate("document.querySelector('#toast').classList.contains('on')")
def ops(pg): return pg.evaluate("window.__ops") or []
def song(pg, sid='s1'): return [s for s in ob.dbnow(pg)['songs'] if s['id'] == sid][0]

def main():
    server, url = ob.serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width in (360, 1100):
            tag = '%dpx ' % width

            # 1. saving, updating and removing links
            ctx, pg, errs = start(b, url, width); art = open_song(pg, width)
            setf(pg, art, 'lyrics_url', 'https://example.com/lyrics/mustang-sally'); save(pg, art)
            check(tag + '1a a typed lyrics link says "Lyrics link saved." and is not shown as a problem', toast(pg) == 'Lyrics link saved.' and shown(pg) and not bad(pg), toast(pg))
            check(tag + '1b it really was saved (stand-in database)', song(pg).get('lyrics_url') == 'https://example.com/lyrics/mustang-sally', song(pg).get('lyrics_url'))
            art = open_song(pg, width) if not pg.locator('#list article.open, #pane article').count() else art
            setf(pg, art, 'youtube_url', 'https://www.youtube.com/watch?v=abc123'); save(pg, art)
            check(tag + '1c updating a different link names that one: "Listen link saved."', toast(pg) == 'Listen link saved.', toast(pg))
            setf(pg, art, 'lyrics_url', 'https://example.com/lyrics/new'); setf(pg, art, 'youtube_url', 'https://www.youtube.com/watch?v=zzz'); save(pg, art)
            check(tag + '1d changing two links at once names both', toast(pg) == 'Lyrics link and Listen link saved.', toast(pg))
            setf(pg, art, 'chords', 'https://tabs.example.com/mustang-sally-chords'); save(pg, art)
            check(tag + '1e a link pasted into the chords box says "Guitar chords link saved."', toast(pg) == 'Guitar chords link saved.', toast(pg))
            pg.click(art + ' [data-a="bass"], ' + art + ' button:has-text("Bass line")'); pg.wait_for_timeout(200)
            setf(pg, art, 'root_notes', 'https://tabs.example.com/mustang-sally-bass'); save(pg, art)
            check(tag + '1f a link pasted into the bass line box says "Bass line link saved."', toast(pg) == 'Bass line link saved.', toast(pg))
            setf(pg, art, 'lyrics_url', ''); save(pg, art)
            check(tag + '1g clearing a link says it was removed, not saved', toast(pg) == 'Lyrics link removed.', toast(pg))
            check(tag + '1h and the link is gone from the stand-in database', not song(pg).get('lyrics_url') and song(pg).get('youtube_url') == 'https://www.youtube.com/watch?v=zzz', (song(pg).get('lyrics_url'), song(pg).get('youtube_url')))
            setf(pg, art, 'title', 'Mustang Sally (live)'); save(pg, art)
            check(tag + '1i a change with no link in it gets no link message (behaviour unchanged)', 'link' not in toast(pg).lower(), toast(pg))
            check(tag + '1j no JavaScript errors', not errs, errs); ctx.close()

            # 2. problems are not shown as successes
            ctx, pg, errs = start(b, url, width); art = open_song(pg, width); n0 = len(ops(pg))
            setf(pg, art, 'youtube_url', 'javascript:alert(1)'); save(pg, art)
            check(tag + '2a an unusable Listen link says "Not saved:", names the link, and is shown as a problem', toast(pg).startswith('Not saved:') and 'Listen link' in toast(pg) and bad(pg), (toast(pg), bad(pg)))
            check(tag + '2b nothing was saved and no success message was shown', len(ops(pg)) == n0 and not song(pg).get('youtube_url') and 'saved.' not in toast(pg), (ops(pg), toast(pg)))
            setf(pg, art, 'youtube_url', ''); setf(pg, art, 'chords', 'http://[bad'); save(pg, art)
            check(tag + '2c an unusable chords link is refused and names the chords link', toast(pg).startswith('Not saved:') and 'chords' in toast(pg) and bad(pg), toast(pg))
            check(tag + '2d no JavaScript errors', not errs, errs); ctx.close()

            # 3. offline: saved on the device, said plainly
            ctx, pg, errs = start(b, url, width); art = open_song(pg, width)
            ctx.set_offline(True); pg.wait_for_timeout(500)
            setf(pg, art, 'lyrics_url', 'https://example.com/offline'); save(pg, art)
            check(tag + '3a offline, the message says it is saved on this device and will sync', toast(pg).startswith('Lyrics link saved.') and 'on this device' in toast(pg) and 'sync' in toast(pg) and not bad(pg), toast(pg))
            ctx.set_offline(False); pg.wait_for_timeout(4000)
            check(tag + '3b back online it syncs', song(pg).get('lyrics_url') == 'https://example.com/offline', song(pg).get('lyrics_url'))
            check(tag + '3c no JavaScript errors', not errs, errs); ctx.close()

            # 4. the device cannot save: no success message, and a clear problem message
            ctx, pg, errs = start(b, url, width); art = open_song(pg, width); n0 = len(ops(pg))
            pg.evaluate("(() => { window.__tx = IDBDatabase.prototype.transaction; IDBDatabase.prototype.transaction = function () { throw new Error('storage is full'); }; })()")
            setf(pg, art, 'lyrics_url', 'https://example.com/full'); save(pg, art)
            check(tag + '4a when the device cannot save, the message says Not saved and is shown as a problem', toast(pg).startswith('Not saved:') and 'lyrics link' in toast(pg) and bad(pg), (toast(pg), bad(pg)))
            check(tag + '4b and no success message appeared', 'Lyrics link saved' not in toast(pg) and len(ops(pg)) == n0, (toast(pg), ops(pg)))
            pg.evaluate("(() => { IDBDatabase.prototype.transaction = window.__tx; })()")
            check(tag + '4c no JavaScript errors', not errs, errs); ctx.close()

            # 5. the extra links list (sheet music, tabs and other links)
            ctx, pg, errs = start(b, url, width); art = open_song(pg, width)
            pg.fill(art + ' [data-l="label"]', 'Guitar tab'); pg.fill(art + ' [data-l="url"]', 'https://tabs.example.com/a'); pg.click(art + ' [data-a="addlink"]'); pg.wait_for_timeout(900)
            check(tag + '5a adding a labelled link says "Link added: Guitar tab."', toast(pg) == 'Link added: Guitar tab.' and not bad(pg), toast(pg))
            pg.fill(art + ' [data-l="url"]', 'not a link at all'); pg.click(art + ' [data-a="addlink"]'); pg.wait_for_timeout(500)
            check(tag + '5b an unusable link says Not saved and is shown as a problem', toast(pg).startswith('Not saved:') and bad(pg), toast(pg))
            pg.fill(art + ' [data-l="url"]', ''); pg.click(art + ' [data-a="addlink"]'); pg.wait_for_timeout(500)
            check(tag + '5c an empty box still says Add a link first, as a problem', 'Add a link first' in toast(pg) and bad(pg), toast(pg))
            pg.wait_for_selector(art + ' [data-links] [data-a="dellink"]', timeout=4000)
            pg.click(art + ' [data-links] [data-a="dellink"]'); pg.wait_for_timeout(900)
            check(tag + '5d removing a link says "Link removed."', toast(pg) == 'Link removed.' and not bad(pg), toast(pg))
            check(tag + '5e no JavaScript errors', not errs, errs); ctx.close()

            # 6. the message is on screen and not hidden behind the metronome bar, even while the click runs
            ctx, pg, errs = start(b, url, width); art = open_song(pg, width)
            pg.click('#go'); pg.wait_for_timeout(600)
            setf(pg, art, 'lyrics_url', 'https://example.com/bar'); pg.click(art + ' [data-a="save"]'); pg.wait_for_timeout(500)
            r = pg.evaluate("""() => { const t = document.querySelector('#toast').getBoundingClientRect(), bar = document.querySelector('#bar').getBoundingClientRect(), on = document.querySelector('#toast').classList.contains('on');
              return { on, inView: t.top >= 0 && t.bottom <= innerHeight && t.left >= 0 && t.right <= innerWidth, clearOfBar: t.bottom <= bar.top + 1 || bar.height === 0, text: document.querySelector('#toast').textContent }; }""")
            check(tag + '6a while the click runs, the message is visible, on screen and clear of the metronome bar', r['on'] and r['inView'] and r['clearOfBar'], r)
            pg.click('#go')
            check(tag + '6b no JavaScript errors', not errs, errs); ctx.close()

            # 8. every lookup's Use button saves at once, the same way (Listen used to wait for Save changes)
            ctx, pg, errs = start(b, url, width); art = open_song(pg, width); n0 = len(ops(pg))
            asked = []; pg.on('dialog', lambda d: (asked.append(d.message), d.dismiss() if len(asked) == 2 else d.accept()))
            pg.click(art + ' [data-a="listenfind"][data-provider="youtube"]'); pg.wait_for_selector(art + ' [data-a="listenuse"]', timeout=4000)
            pg.click(art + ' [data-a="listenuse"]'); pg.wait_for_timeout(1200)
            check(tag + '8a Listen: Use saves at once and says "Listen link saved."', toast(pg) == 'Listen link saved.' and song(pg).get('youtube_url') == 'https://www.youtube.com/watch?v=listen1' and len(ops(pg)) == n0 + 1, (toast(pg), song(pg).get('youtube_url'), ops(pg)))
            check(tag + '8b the old "tap Save changes to keep it" wording is gone from the results and the toast', 'Tap Save' not in toast(pg) and 'not saved until' not in text(pg, art), toast(pg))
            pg.click(art + ' [data-a="listenfind"][data-provider="youtube"]'); pg.wait_for_selector(art + ' [data-a="listenuse"]', timeout=4000)
            pg.click(art + ' [data-a="listenuse"]'); pg.wait_for_timeout(900)
            check(tag + '8c replacing a saved Listen link asks first, with real line breaks and both links', len(asked) == 1 and '\n' in asked[0] and '\\n' not in asked[0] and 'Current: https://www.youtube.com/watch?v=listen1' in asked[0] and 'New: https://www.youtube.com/watch?v=listen2' in asked[0], asked[:1])
            check(tag + '8d agreeing replaces and saves it', song(pg).get('youtube_url') == 'https://www.youtube.com/watch?v=listen2' and toast(pg) == 'Listen link saved.', (song(pg).get('youtube_url'), toast(pg)))
            n1 = len(ops(pg))
            pg.click(art + ' [data-a="listenfind"][data-provider="youtube"]'); pg.wait_for_selector(art + ' [data-a="listenuse"]', timeout=4000)
            pg.click(art + ' [data-a="listenuse"]'); pg.wait_for_timeout(900)
            check(tag + '8e declining the replace changes and saves nothing', len(asked) == 2 and song(pg).get('youtube_url') == 'https://www.youtube.com/watch?v=listen2' and len(ops(pg)) == n1, (song(pg).get('youtube_url'), ops(pg)))
            n2 = len(ops(pg))
            pg.click(art + ' [data-a="lyrfind"]'); pg.wait_for_selector(art + ' [data-a="lyruse"][data-k]', timeout=4000)
            pg.click(art + ' [data-a="lyruse"][data-k]'); pg.wait_for_timeout(1000)
            check(tag + '8f Lyrics: Use saves at once and says "Lyrics link saved."', toast(pg) == 'Lyrics link saved.' and song(pg).get('lyrics_url') == 'https://lyrics.example.com/song' and len(ops(pg)) == n2 + 1, (toast(pg), song(pg).get('lyrics_url')))
            n3 = len(ops(pg))
            pg.click(art + ' [data-a="progfind"]'); pg.wait_for_selector(art + ' [data-a="proguse"]', timeout=4000)
            pg.click(art + ' [data-a="proguse"]'); pg.wait_for_timeout(1000)
            check(tag + '8g Chords: Use saves at once and says "Guitar chords link saved."', toast(pg) == 'Guitar chords link saved.' and song(pg).get('chords_url') == 'https://www.songsterr.com/a/wsa/test-tab-s1' and len(ops(pg)) == n3 + 1, (toast(pg), song(pg).get('chords_url')))
            check(tag + '8h no JavaScript errors', not errs, errs); ctx.close()

            # 7. a Viewer cannot save links, so sees no confirmations
            ctx, pg, errs = start(b, url, width, role='viewer'); art = open_song(pg, width)
            check(tag + '7a a Viewer has no Save button and gets no link messages', pg.locator(art + ' [data-a="save"]').count() == 0 and not toast(pg))
            check(tag + '7b no JavaScript errors', not errs, errs); ctx.close()
        b.close()
    n = len(ob.results); passed = sum(ob.results)
    print('\n%d of %d checks passed' % (passed, n)); sys.exit(0 if passed == n else 1)

if __name__ == '__main__':
    main()
