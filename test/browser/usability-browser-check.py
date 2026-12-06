"""Browser check for the small usability changes: messages visible above dialogs, feedback after actions,
the new song opening after Create and add, empty-library wording and the version line in the Menu.

Uses the same in-memory stand-in for Supabase as test/browser/onboarding-browser-check.py (imported from it), so it
needs no account, no network and no real database. It does not check real phones or the real database.

One-time setup:   pip install playwright   then   playwright install chromium
Run from the repository root:   python test/browser/usability-browser-check.py
It exits 0 when every check passes, and 1 otherwise. It is not run by `node --test`.
"""
import copy, importlib.util, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

spec = importlib.util.spec_from_file_location('ob', Path(__file__).with_name('onboarding-browser-check.py'))
ob = importlib.util.module_from_spec(spec); spec.loader.exec_module(ob)
check, shown, text = ob.check, ob.shown, ob.text
JO = ('u-jo', 'jo@example.com')

def toast_visible(pg, expect):
    """True when the toast says `expect` and is the element drawn at its own position (not hidden behind a dialog)."""
    return pg.evaluate("""(x) => { const t = document.querySelector('#toast'); if (!t.classList.contains('on') || !t.textContent.includes(x)) return false;
      t.style.pointerEvents = 'auto'; // the message ignores taps, which also hides it from elementFromPoint
      const r = t.getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); t.style.pointerEvents = ''; return e === t || t.contains(e); }""", expect)

def start(b, url, db, width=390):
    ctx, pg, errs = ob.open_page(b, url, db, signed_in=JO, width=width)
    pg.wait_for_selector('#sl:not([hidden]), #nosl:not([hidden])', timeout=8000); pg.wait_for_timeout(500)
    return ctx, pg, errs

def main():
    server, url = ob.serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width in (390, 1100):
            tag = '%dpx ' % width
            # 1. messages above dialogs
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width)
            pg.click('#menuBtn'); pg.wait_for_timeout(300)
            check(tag + '1a the Menu shows the app version', 'Setlist app version: Stage 3' in text(pg, '#appVer'), text(pg, '#appVer'))
            pg.click('#tone'); pg.wait_for_timeout(700)
            check(tag + '1b a message raised while the Menu is open is visible above it', toast_visible(pg, 'ound') or toast_visible(pg, 'tone'), pg.evaluate("document.querySelector('#toast').textContent"))
            pg.click('#menuClose'); pg.wait_for_timeout(500)
            check(tag + '1c the message is not lost when the dialog closes', pg.evaluate("document.querySelector('#toast').parentNode===document.body"))
            pg.click('#menuBtn'); pg.fill('#slRename', 'Saturday Set One'); pg.click('#slRenameBtn'); pg.wait_for_timeout(900)
            check(tag + '1d "Setlist renamed" is visible after the Menu closes itself', toast_visible(pg, 'Setlist renamed'))
            pg.click('#menuBtn'); pg.fill('#slNew', 'Rehearsal'); pg.click('#slMake'); pg.wait_for_timeout(900)
            check(tag + '1e creating a setlist says so and opens it', toast_visible(pg, 'Setlist “Rehearsal” created') and pg.evaluate("document.querySelector('#setlist').selectedOptions[0].text") == 'Rehearsal')
            check(tag + '1f no JavaScript errors', not errs, errs); ctx.close()

            # 2. remove from setlist
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width)
            pg.once('dialog', lambda d: d.accept())
            if width < 900: pg.click('#list article .rowmain')
            n = len(pg.query_selector_all('#list article'))
            pg.wait_for_selector('[data-a="remove"]'); pg.click('[data-a="remove"]'); pg.wait_for_timeout(600)
            check(tag + '2a removing a song from a setlist says so', toast_visible(pg, 'from this setlist') and len(pg.query_selector_all('#list article')) == n - 1)
            ctx.close()

            # 3. Create and add opens the new song
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width)
            n = len(pg.query_selector_all('#list article'))
            pg.click('#addBtn'); pg.wait_for_selector('#addDlg[open]')
            pg.fill('#nTitle', 'Brown Eyed Girl'); pg.fill('#nArtist', 'Van Morrison'); pg.fill('#nBpm', '150'); pg.click('#addNew'); pg.wait_for_timeout(900)
            check(tag + '3a the dialog closes and the new song is at the end of the setlist', not shown(pg, '#addDlg') and len(pg.query_selector_all('#list article')) == n + 1)
            opened = pg.evaluate("(()=>{const a=document.querySelector('#list article.open');return a?a.querySelector('.rt').textContent:''})()")
            check(tag + '3b the new song is the open one', opened == 'Brown Eyed Girl', opened)
            check(tag + '3c its details can be filled in straight away', pg.evaluate("!!document.querySelector('.detail-ui [data-f=\"chords\"]')") and pg.input_value('.detail-ui [data-f="title"]') == 'Brown Eyed Girl')
            check(tag + '3d a message says what happened', toast_visible(pg, 'added to this setlist'))
            check(tag + '3e no JavaScript errors', not errs, errs); ctx.close()

            # 4. library wording
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width)
            pg.click('#addBtn'); pg.wait_for_selector('#addDlg[open]'); pg.fill('#songSearch', 'zzz'); pg.wait_for_timeout(300)
            check(tag + '4a a search with no match names what was typed and points to the create form', 'No song matching “zzz”' in text(pg, '#libList') and 'create it above' in text(pg, '#libList'), text(pg, '#libList'))
            ctx.close()
            empty = copy.deepcopy(ob.SEED); empty['songs'] = []; empty['setlist_songs'] = []
            ctx, pg, errs = start(b, url, empty, width)
            pg.click('#addBtn'); pg.wait_for_selector('#addDlg[open]'); pg.wait_for_timeout(300)
            check(tag + '4b a band with no songs says so and points to the create form', 'no songs yet' in text(pg, '#libList'), text(pg, '#libList'))
            check(tag + '4c no JavaScript errors', not errs, errs); ctx.close()
        b.close()
    server.shutdown()
    print('%d of %d checks passed' % (sum(ob.results), len(ob.results)))
    return 0 if all(ob.results) else 1

if __name__ == '__main__':
    sys.exit(main())
