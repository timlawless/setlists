"""Browser check for "Move to another setlist" in Song Details.

Uses the in-memory stand-in for Supabase from test/browser/onboarding-browser-check.py, extended here with a minimal
apply_offline_operation that mirrors what the real function does for the two operations a move uses: slAdd inserts a
setlist_songs row (once per id) and slRemove soft-deletes one (sets deleted_at). So the checks look at the real end state
in the stand-in database after the app has synced, not just at the screen. It runs in headless Chromium only and never
touches a real Supabase project.

One-time setup:   pip install playwright   then   playwright install chromium
Run from the repository root:   python test/browser/move-song-browser-check.py
It exits 0 when every check passes, and 1 otherwise. It is not run by `node --test`.
"""
import copy, importlib.util, json, sys
sys.dont_write_bytecode = True
from pathlib import Path
from playwright.sync_api import sync_playwright

spec = importlib.util.spec_from_file_location('ob', Path(__file__).with_name('onboarding-browser-check.py'))
ob = importlib.util.module_from_spec(spec); spec.loader.exec_module(ob)
check, text = ob.check, ob.text
# The durable queue only accepts a UUID user id, as real Supabase ids are, so give the stand-in's test user one.
UID = '3f2c1d4e-5a6b-4c7d-8e9f-0a1b2c3d4e5f'
ob.SEED = json.loads(json.dumps(ob.SEED).replace('u-jo', UID))
JO = (UID, 'jo@example.com')

marker = "    return Promise.resolve({ data: null, error: { code: 'P0001', message: 'unknown function' } });"
assert ob.FAKE.count(marker) == 1, 'the stand-in changed: update this check'
ob.FAKE = ob.FAKE.replace(marker, r"""    if (fn === 'apply_offline_operation') {
      const o = a.p_operation; (window.__ops = window.__ops || []).push(o.t);
      if (o.t === 'slAdd') { if (!db.setlist_songs.some((r) => r.id === o.row.id)) db.setlist_songs.push({ deleted_at: null, ...o.row }); }
      else if (o.t === 'slRemove') { const r = db.setlist_songs.find((x) => x.id === o.id); if (r) r.deleted_at = o.at; }
      save(); return Promise.resolve({ data: { status: 'applied' }, error: null });
    }
""" + marker)

def start(b, url, db, width, pick=None):
    ctx, pg, errs = ob.open_page(b, url, db, signed_in=JO, width=width)
    pg.wait_for_selector('#sl:not([hidden]), #nosl:not([hidden])', timeout=8000); pg.wait_for_timeout(500)
    if pick:
        pg.select_option('#setlist', pick); pg.wait_for_timeout(600)
    return ctx, pg, errs

def open_details(pg, title, width):
    """Open the Song Details of a song in the current setlist and return the selector of its panel."""
    row = pg.locator('#list article', has_text=title).first
    if width < 900: row.locator('.rowmain').click()
    else: row.locator('.rowmain').click()
    pg.wait_for_timeout(300)
    return '#list article.open' if width < 900 else '#pane article'

def titles(pg): return pg.evaluate("[...document.querySelectorAll('#list article .rt')].map((e) => e.textContent.trim())")
def rows(pg): return [r for r in ob.dbnow(pg)['setlist_songs'] if not r.get('deleted_at')]
def in_set(pg, sl): return sorted(r['song_id'] for r in rows(pg) if r['setlist_id'] == sl)
def toast(pg): return pg.evaluate("document.querySelector('#toast').textContent")

def main():
    server, url = ob.serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width in (360, 820, 1100):
            tag = '%dpx ' % width

            # 1. a normal move: Saturday Set 1 (Mustang Sally, Hard to Handle) -> Wedding Acoustic (Hard to Handle)
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width, pick='sl1')
            check(tag + '1a Saturday Set 1 shows Mustang Sally and Hard to Handle', titles(pg) == ['Mustang Sally', 'Hard to Handle'], titles(pg))
            art = open_details(pg, 'Mustang Sally', width)
            names = pg.evaluate("(a) => [...document.querySelectorAll(a + ' .songtools button')].map((e) => e.textContent.trim())", art)
            check(tag + '1b Song Details has a Move to another setlist button beside History, Remove and Delete', names == ['History', 'Move to another setlist', 'Remove from setlist', 'Delete song'], names)
            pg.click(art + ' [data-a="move"]'); pg.wait_for_selector('#moveDlg[open]')
            opts = pg.evaluate("[...document.querySelectorAll('#moveTo option')].map((o) => o.textContent.trim())")
            check(tag + '1c the dialog lists only the other setlists, after a prompt to choose', opts == ['Choose a setlist…', 'Wedding Acoustic'], opts)
            check(tag + '1d Move song is disabled until a setlist is chosen', pg.evaluate("document.querySelector('#moveGo').disabled"))
            check(tag + '1e the dialog names the song and where it comes from', 'Mustang Sally' in text(pg, '#moveText') and 'Saturday Set 1' in text(pg, '#moveText'), text(pg, '#moveText'))
            pg.select_option('#moveTo', 'sl2'); pg.wait_for_timeout(100)
            check(tag + '1f choosing a setlist enables Move song', not pg.evaluate("document.querySelector('#moveGo').disabled"))
            pg.click('#moveGo'); pg.wait_for_timeout(1500)
            check(tag + '1g the dialog closes and the toast says where the song went', not pg.evaluate("document.querySelector('#moveDlg').open") and toast(pg) == 'Moved “Mustang Sally” to “Wedding Acoustic”', toast(pg))
            check(tag + '1h the song is gone from this setlist and Hard to Handle is still there', titles(pg) == ['Hard to Handle'], titles(pg))
            check(tag + '1i after syncing: removed here, added to the destination, and nothing else touched', in_set(pg, 'sl1') == ['s2'] and in_set(pg, 'sl2') == ['s1', 's2'] and sorted((r['position'], r['song_id']) for r in rows(pg) if r['setlist_id'] == 'sl2') == [(1, 's2'), (2, 's1')], (in_set(pg, 'sl1'), in_set(pg, 'sl2')))
            check(tag + '1j the operations sent were an add followed by a remove', pg.evaluate("window.__ops") == ['slAdd', 'slRemove'], pg.evaluate("window.__ops"))
            pg.select_option('#setlist', 'sl2'); pg.wait_for_timeout(700)
            check(tag + '1k the destination shows the moved song at the end, with Hard to Handle still in it', titles(pg) == ['Hard to Handle', 'Mustang Sally'], titles(pg))
            pg.reload(); pg.wait_for_selector('#sl:not([hidden])', timeout=8000); pg.wait_for_timeout(800)
            check(tag + '1l after a reload the move is still there (setlist: %s)' % pg.evaluate("document.querySelector('#setlist').value"), titles(pg) == ['Hard to Handle', 'Mustang Sally'], titles(pg))
            check(tag + '1m no JavaScript errors', not errs, errs); ctx.close()

            # 2. Cancel, and Close, change nothing
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width, pick='sl1')
            art = open_details(pg, 'Mustang Sally', width)
            pg.click(art + ' [data-a="move"]'); pg.select_option('#moveTo', 'sl2'); pg.click('#moveCancel'); pg.wait_for_timeout(300)
            check(tag + '2a Cancel closes the dialog and moves nothing', not pg.evaluate("document.querySelector('#moveDlg').open") and titles(pg) == ['Mustang Sally', 'Hard to Handle'] and in_set(pg, 'sl2') == ['s2'], (titles(pg), in_set(pg, 'sl2')))
            check(tag + '2b no JavaScript errors', not errs, errs); ctx.close()

            # 3. a song already in the destination is not duplicated
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width, pick='sl1')
            art = open_details(pg, 'Hard to Handle', width)
            pg.click(art + ' [data-a="move"]'); pg.select_option('#moveTo', 'sl2'); pg.click('#moveGo'); pg.wait_for_timeout(800)
            check(tag + '3a a song already in the destination says so and moves nothing', 'already in' in toast(pg) and titles(pg) == ['Mustang Sally', 'Hard to Handle'] and in_set(pg, 'sl2') == ['s2'] and not pg.evaluate("window.__ops"), (toast(pg), titles(pg), in_set(pg, 'sl2')))
            check(tag + '3b the dialog stays open so another setlist can be chosen', pg.evaluate("document.querySelector('#moveDlg').open"))
            check(tag + '3c no JavaScript errors', not errs, errs); ctx.close()

            # 4. a Viewer has no Move button
            db = copy.deepcopy(ob.SEED); db['band_members'][0]['role'] = 'viewer'
            ctx, pg, errs = start(b, url, db, width, pick='sl1')
            art = open_details(pg, 'Mustang Sally', width)
            check(tag + '4a a Viewer sees no Move button', pg.locator(art + ' [data-a="move"]').count() == 0)
            check(tag + '4b no JavaScript errors', not errs, errs); ctx.close()

            # 5. a band with one setlist
            db = copy.deepcopy(ob.SEED); db['setlists'] = [s for s in db['setlists'] if s['id'] == 'sl1']; db['band_members'][0]['last_setlist_id'] = 'sl1'
            ctx, pg, errs = start(b, url, db, width)
            art = open_details(pg, 'Mustang Sally', width)
            pg.click(art + ' [data-a="move"]'); pg.wait_for_timeout(300)
            check(tag + '5a with no other setlist it explains instead of opening an empty dialog', 'no other setlist' in toast(pg) and not pg.evaluate("document.querySelector('#moveDlg').open"), toast(pg))
            check(tag + '5b no JavaScript errors', not errs, errs); ctx.close()

            # 6. offline: the destination was opened earlier (so it is saved on the device), the move is queued and sent on reconnecting
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width)           # opens on Wedding Acoustic, which saves its copy
            pg.select_option('#setlist', 'sl1'); pg.wait_for_timeout(700)
            art = open_details(pg, 'Mustang Sally', width)
            ctx.set_offline(True); pg.wait_for_timeout(500)
            pg.click(art + ' [data-a="move"]'); pg.select_option('#moveTo', 'sl2'); pg.click('#moveGo'); pg.wait_for_timeout(1500)
            check(tag + '6a offline: the toast says it is saved on this device and will sync', 'on this device' in toast(pg) and 'Moved' in toast(pg), toast(pg))
            check(tag + '6b offline: the song has left this list, nothing reached the server yet', titles(pg) == ['Hard to Handle'] and in_set(pg, 'sl1') == ['s1', 's2'], (titles(pg), in_set(pg, 'sl1')))
            pg.select_option('#setlist', 'sl2'); pg.wait_for_timeout(700)
            check(tag + '6c offline: the destination already shows the moved song', titles(pg) == ['Hard to Handle', 'Mustang Sally'], titles(pg))
            ctx.set_offline(False); pg.wait_for_timeout(4000)
            check(tag + '6d back online: the move is sent, add before remove, once each', pg.evaluate("window.__ops") == ['slAdd', 'slRemove'] and in_set(pg, 'sl1') == ['s2'] and in_set(pg, 'sl2') == ['s1', 's2'], (pg.evaluate("window.__ops"), in_set(pg, 'sl1'), in_set(pg, 'sl2')))
            check(tag + '6e no JavaScript errors', not errs, errs); ctx.close()

            # 7. offline with a destination that was never opened: it says so and changes nothing
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width)           # Wedding Acoustic only; Saturday Set 1 has no saved copy
            art = open_details(pg, 'Hard to Handle', width)
            ctx.set_offline(True); pg.wait_for_timeout(500)
            pg.click(art + ' [data-a="move"]'); pg.select_option('#moveTo', 'sl1'); pg.click('#moveGo'); pg.wait_for_timeout(1200)
            check(tag + '7a no saved copy of the destination: a clear failure message, not a success one', 'Could not move' in toast(pg) and 'Nothing was changed' in toast(pg), toast(pg))
            check(tag + '7b and the song is still where it was, with nothing queued', titles(pg) == ['Hard to Handle'] and not pg.evaluate("window.__ops"), titles(pg))
            ctx.set_offline(False)
            check(tag + '7c no JavaScript errors', not errs, errs); ctx.close()
        b.close()
    n = len(ob.results); passed = sum(ob.results)
    print('\n%d of %d checks passed' % (passed, n)); sys.exit(0 if passed == n else 1)

if __name__ == '__main__':
    main()
