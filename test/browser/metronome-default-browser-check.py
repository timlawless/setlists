"""Browser check for the metronome's default tempo: a song with no saved BPM is still clicked at 120, but the
metronome bar says "No BPM saved · using 120" (and a message appears when the click starts), and the note follows
the BPM box and goes away for a song that has a BPM.

Uses the same in-memory stand-in for Supabase as test/browser/onboarding-browser-check.py (imported from it), so it
needs no account, no network and no real database. Headless Chromium only; nothing here was run on a real phone.

One-time setup:   pip install playwright   then   playwright install chromium
Run from the repository root:   python test/browser/metronome-default-browser-check.py
It exits 0 when every check passes, and 1 otherwise. It is not run by `node --test`.
"""
import copy, importlib.util, sys
sys.dont_write_bytecode = True
from pathlib import Path
from playwright.sync_api import sync_playwright

spec = importlib.util.spec_from_file_location('ob', Path(__file__).with_name('onboarding-browser-check.py'))
ob = importlib.util.module_from_spec(spec); spec.loader.exec_module(ob)
check, text = ob.check, ob.text
JO = ('u-jo', 'jo@example.com')

def song(i, title, bpm):
    return {'id': 's%d' % i, 'band_id': 'b1', 'title': title, 'artist': 'Test Band', 'bpm': bpm, 'musical_key': 'C',
            'time_signature': '4/4', 'chords': '', 'root_notes': '', 'notes': '', 'deleted_at': None, 'updated_at': '2026-01-01T00:00:00Z'}

def make_db():
    db = copy.deepcopy(ob.SEED)
    db['songs'] = [song(1, 'Has Tempo', 109), song(2, 'No Tempo', None), song(3, 'Zero Tempo', 0)]
    db['setlist_songs'] = [{'id': 'x%d' % i, 'band_id': 'b1', 'setlist_id': 'sl1', 'song_id': 's%d' % i, 'position': i, 'deleted_at': None} for i in (1, 2, 3)]
    db['band_members'][0]['roles'] = ['guitarist']; db['band_members'][0]['last_setlist_id'] = 'sl1'
    return db

NOTE = "() => { const n = document.querySelector('#nowNote'); return { hidden: n.hidden, shown: n.offsetWidth > 0, text: n.textContent, bpm: document.querySelector('#bpm').value, title: document.querySelector('#now').textContent }; }"
TOAST = "() => { const t = document.querySelector('#toast'); return t.classList.contains('on') ? t.textContent : ''; }"

def play(pg, title):
    pg.click('#list article:has-text("%s") [data-a="play"]' % title); pg.wait_for_timeout(500)

def main():
    server, url = ob.serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width in (390, 1100):
            tag = '%dpx ' % width
            ctx, pg, errs = ob.open_page(b, url, make_db(), signed_in=JO, width=width)
            pg.wait_for_selector('#sl:not([hidden])', timeout=8000); pg.wait_for_timeout(500)
            r = pg.evaluate(NOTE)
            check(tag + '1a before any click the note is hidden', r['hidden'], r)
            play(pg, 'Has Tempo'); r = pg.evaluate(NOTE)
            check(tag + '1b a song with a BPM uses it and shows no note', r['bpm'] == '109' and r['hidden'] and r['title'] == 'Has Tempo', r)
            check(tag + '1c no "no BPM" message for a song with a BPM', pg.evaluate(TOAST) == '', pg.evaluate(TOAST))
            play(pg, 'Has Tempo')  # stop
            play(pg, 'No Tempo'); r = pg.evaluate(NOTE)
            check(tag + '2a a song with no BPM still clicks at 120 and the bar says so', r['bpm'] == '120' and r['shown'] and r['text'] == 'No BPM saved · using 120' and r['title'] == 'No Tempo', r)
            check(tag + '2b a message says why and where to fix it', 'No BPM saved' in pg.evaluate(TOAST) and 'Song Details' in pg.evaluate(TOAST), pg.evaluate(TOAST))
            check(tag + '2c the click is running', pg.evaluate("document.querySelector('#bar').classList.contains('on')"))
            pg.click('#bpmUp'); pg.click('#bpmUp'); r = pg.evaluate(NOTE)
            check(tag + '3a the note follows the + button', r['text'] == 'No BPM saved · using 122', r)
            pg.fill('#bpm', '90'); r = pg.evaluate(NOTE)
            check(tag + '3b the note follows typing in the BPM box', r['text'] == 'No BPM saved · using 90', r)
            pg.click('#bpmDn'); r = pg.evaluate(NOTE)
            check(tag + '3c the note follows the - button', r['text'] == 'No BPM saved · using 89', r)
            play(pg, 'No Tempo')  # stop
            play(pg, 'Zero Tempo'); r = pg.evaluate(NOTE)
            check(tag + '4a a BPM of 0 is treated as no BPM', r['bpm'] == '120' and r['shown'] and r['text'] == 'No BPM saved · using 120', r)
            play(pg, 'Zero Tempo')  # stop
            play(pg, 'Has Tempo'); r = pg.evaluate(NOTE)
            check(tag + '4b moving on to a song with a BPM clears the note and the tempo', r['hidden'] and r['bpm'] == '109', r)
            play(pg, 'Has Tempo')
            # the note stays inside the bar and does not push the controls off screen
            play(pg, 'No Tempo')
            r = pg.evaluate("() => { const bar = document.querySelector('#bar').getBoundingClientRect(), n = document.querySelector('#nowNote').getBoundingClientRect(); return { inside: n.left >= 0 && n.right <= innerWidth && n.right <= bar.right + 1, wide: document.documentElement.scrollWidth <= innerWidth }; }")
            check(tag + '5a the note fits inside the metronome bar with no sideways scrolling', r['inside'] and r['wide'], r)
            play(pg, 'No Tempo')
            check(tag + '5b no JavaScript errors', not errs, errs); ctx.close()

            # gig mode: moving through the songs with the click running keeps the note in step
            ctx, pg, errs = ob.open_page(b, url, make_db(), signed_in=JO, width=width)
            pg.wait_for_selector('#sl:not([hidden])', timeout=8000); pg.wait_for_timeout(500)
            pg.click('#gigBtn'); pg.wait_for_selector('#gig:not([hidden])'); pg.wait_for_timeout(300)
            pg.click('#gPlay'); pg.wait_for_timeout(400); r = pg.evaluate(NOTE)
            check(tag + '6a Gig Mode, song with a BPM: no note', r['hidden'] and r['bpm'] == '109', r)
            pg.click('#gNext'); pg.wait_for_timeout(300); r = pg.evaluate(NOTE)
            check(tag + '6b Next to a song with no BPM while the click runs: the note appears and the tempo is 120', r['shown'] and r['bpm'] == '120' and r['title'] == 'No Tempo', r)
            pg.click('#gPrev'); pg.wait_for_timeout(300); r = pg.evaluate(NOTE)
            check(tag + '6c Previous again: the note goes and the tempo is back to 109', r['hidden'] and r['bpm'] == '109', r)
            check(tag + '6d no JavaScript errors', not errs, errs); ctx.close()
        b.close()
    server.shutdown()
    print('%d of %d checks passed' % (sum(ob.results), len(ob.results)))
    return 0 if all(ob.results) else 1

if __name__ == '__main__':
    sys.exit(main())
