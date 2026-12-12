"""Browser check for Stage 3 chunk 4: dialog Close buttons that stay visible while a dialog scrolls, Find key and BPM
beside the Key field in Song Details and in Add Song, and the metronome button reading Click and Stop.

Uses the same in-memory stand-in for Supabase as test/browser/onboarding-browser-check.py (imported from it), with the
song lookup answered by a canned reply, so it needs no account, no network and no real database. It runs in headless
Chromium only: it cannot show how iOS Safari draws a sticky title row or how a phone's toolbars change the visible
height. Those are manual checks (docs/go-live-checklist.md, section B18).

One-time setup:   pip install playwright   then   playwright install chromium
Run from the repository root:   python test/browser/chunk4-browser-check.py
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

# The stand-in answers lookup-song with one match and one recording to pick, and remembers what it was asked.
ob.FAKE = ob.FAKE.replace("functions: { invoke: async () => ({ data: null, error: { message: 'x' } }) },", r"""functions: { invoke: async (name, o) => {
    (window.__calls = window.__calls || []).push(o.body);
    if (o.body.isrc) return { data: { results: [{ id: 'isrc1', title: 'Picked Recording', artist: 'Pick Artist', tempo: 98, key_of: 'D', time_sig: '4/4', source: 'Song Finder', confidence: 'high' }] }, error: null };
    return { data: { results: [{ id: 'm1', title: o.body.title, artist: 'Match Artist', tempo: 120, key_of: 'G', time_sig: '3/4', source: 'Song Finder', confidence: 'medium' }],
      candidates: [{ id: 'isrc1', title: 'Picked Recording', artist: 'Pick Artist', album: 'Album', year: 1999 }] }, error: null };
  } },""")
assert 'window.__calls' in ob.FAKE, 'the stand-in was not patched'

def start(b, url, db, width):
    ctx, pg, errs = ob.open_page(b, url, db, signed_in=JO, width=width)
    pg.wait_for_selector('#sl:not([hidden]), #nosl:not([hidden])', timeout=8000); pg.wait_for_timeout(500)
    return ctx, pg, errs

CLOSE_VISIBLE = """(id) => { // the dialog's own Close button is drawn, inside the dialog's visible area, and is the element that gets the tap
  const d = document.querySelector(id), b = d.querySelector(':scope > .row:first-child button:last-child'), r = b.getBoundingClientRect(), dr = d.getBoundingClientRect();
  const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { inside: r.top >= dr.top - 1 && r.bottom <= dr.bottom + 1, hit: e === b || b.contains(e), scrolled: d.scrollTop, scrollable: d.scrollHeight > d.clientHeight + 4 }; }"""

ROW = """() => { const g = (s) => document.querySelector(s), r = (e) => e.getBoundingClientRect();
  const k = g('%(art)s [data-f="musical_key"]'), bt = g('%(art)s [data-a="lookup"]'), bp = g('%(art)s [data-f="bpm"]'), ts = g('%(art)s [data-f="time_signature"]');
  if (!k || !bt) return null; const a = r(k), c = r(bt), body = document.documentElement;
  return { sameRow: Math.abs(a.bottom - c.bottom) < 6 || (c.top < a.bottom && c.bottom > a.top), right: c.left >= a.right - 1, ordered: r(ts).right <= r(bp).left + 1 && r(bp).right <= a.left + 1,
           inView: c.right <= innerWidth + 1 && a.left >= -1, noSideScroll: body.scrollWidth <= innerWidth + 1, tall: Math.round(c.height), label: bt.textContent.trim() }; }"""

def main():
    server, url = ob.serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width in (360, 390, 820, 1100):
            tag = '%dpx ' % width
            phone = width < 900

            # 1. dialog Close buttons stay in view while the dialog scrolls
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width)
            pg.set_viewport_size({'width': width, 'height': 420}); pg.wait_for_timeout(200) # a short window (a phone on its side), so every dialog has to scroll
            for name, opener, dlg in (('Menu', '#menuBtn', '#menu'), ('Band members', '#menuBtn|#memBtn', '#memDlg'), ('Band settings', '#menuBtn|#bandSetBtn', '#bandDlg'), ('Add song', '#addBtn', '#addDlg')):
                for sel in opener.split('|'): pg.click(sel); pg.wait_for_timeout(250)
                pg.wait_for_selector(dlg + '[open]')
                pg.evaluate("(id) => { const d = document.querySelector(id); d.scrollTop = d.scrollHeight; }", dlg); pg.wait_for_timeout(150)
                m = pg.evaluate(CLOSE_VISIBLE, dlg)
                # a dialog that is too short to scroll at this size cannot prove the point, so it is only required to show Close
                check(tag + '1 %s: Close visible and tappable%s' % (name, ' after scrolling to the bottom' if m['scrollable'] else ' (dialog does not scroll at this size)'), m['inside'] and m['hit'], m)
                pg.evaluate("(id) => document.querySelector(id).close()", dlg); pg.wait_for_timeout(150)
            pg.click('#menuBtn'); pg.wait_for_timeout(200)
            sc = pg.evaluate("(() => { const d = document.querySelector('#menu'); d.scrollTop = d.scrollHeight; return d.scrollHeight > d.clientHeight + 4; })()")
            check(tag + '1e the Menu really scrolls at this size, so the sticky check above was a real test' if sc else tag + '1e (the Menu is short enough not to scroll at this size)', True)
            pg.click('#menuClose'); pg.wait_for_timeout(200)
            check(tag + '1f Close still closes the Menu', not pg.evaluate("document.querySelector('#menu').open"))
            check(tag + '1g no JavaScript errors', not errs, errs); ctx.close()

            # 2. Song Details: Find key and BPM beside Key
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width)
            if phone: pg.click('#list article .rowmain')
            art = '#list article.open' if phone else '#pane article'
            pg.wait_for_selector(art + ' [data-f="musical_key"]'); pg.wait_for_timeout(300)
            m = pg.evaluate(ROW % {'art': art})
            check(tag + '2a Find key and BPM sits on the Key field\'s row, to its right', m and m['sameRow'] and m['right'], m)
            check(tag + '2b Time signature, BPM and Key are in order on that row, and nothing overflows sideways', m and m['ordered'] and m['inView'] and m['noSideScroll'], m)
            check(tag + '2c the button still reads Find key and BPM, and the old Look up button is gone', m and m['label'] == 'Find key and BPM' and 'Look up key and BPM' not in text(pg, art))
            pg.click(art + ' [data-a="lookup"]'); pg.wait_for_selector(art + ' [data-lookup] [data-a="usematch"]', timeout=4000)
            calls = pg.evaluate("window.__calls"); want = pg.evaluate("(a) => ({ title: document.querySelector(a + ' [data-f=\"title\"]').value, artist: document.querySelector(a + ' [data-f=\"artist\"]').value })", art)
            check(tag + '2d the lookup asks for the open song\'s own title and artist', calls == [want] and want['title'], (calls, want))
            pg.click(art + ' [data-a="sfget"]'); pg.wait_for_function("document.querySelectorAll('%s [data-lookup] [data-a=\"usematch\"]').length === 2" % art, timeout=4000)
            check(tag + '2e Get tempo and key adds the picked recording to the list', pg.evaluate("window.__calls.length") == 2)
            pg.click(art + ' [data-lookup] [data-a="usematch"] >> nth=0'); pg.wait_for_timeout(300)
            fill = pg.evaluate("(a) => ({ bpm: document.querySelector(a + ' [data-f=\"bpm\"]').value, key: document.querySelector(a + ' [data-f=\"musical_key\"]').value })", art)
            check(tag + '2f Use fills BPM and Key in the same panel', fill == {'bpm': '120', 'key': 'G'} or fill == {'bpm': '98', 'key': 'D'}, fill)
            check(tag + '2g no JavaScript errors', not errs, errs); ctx.close()

            # 3. a Viewer gets the same row without the button
            db = copy.deepcopy(ob.SEED); db['band_members'][0]['role'] = 'viewer'
            ctx, pg, errs = start(b, url, db, width)
            if phone: pg.click('#list article .rowmain')
            pg.wait_for_selector(art + ' [data-f="musical_key"]'); pg.wait_for_timeout(200)
            check(tag + '3a a Viewer sees Time signature, BPM and Key but no Find key and BPM button', pg.evaluate("(a) => !document.querySelector(a + ' [data-a=\"lookup\"]') && !!document.querySelector(a + ' [data-f=\"bpm\"]')", art))
            check(tag + '3b no JavaScript errors', not errs, errs); ctx.close()

            # 4. Add Song: Find key and BPM beside Key
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width)
            pg.click('#addBtn'); pg.wait_for_selector('#addDlg[open]'); pg.wait_for_timeout(200)
            r = pg.evaluate("""() => { const q = (s) => document.querySelector(s).getBoundingClientRect(), k = q('#nKey'), f = q('#nFind'), bp = q('#nBpm'); return { same: f.top < k.bottom && f.bottom > k.top, right: f.left >= k.right - 1, order: bp.right <= k.left + 1, inView: f.right <= innerWidth + 1 }; }""")
            check(tag + '4a Add Song: BPM, Key and Find key and BPM share a row, in that order', r['same'] and r['right'] and r['order'] and r['inView'], r)
            # measured inside the dialog: a wide screen centres the dialog, so it grows upward when results appear, but the button must not move within it
            btn_y = lambda: pg.evaluate("Math.round(document.querySelector('#addNew').getBoundingClientRect().top - document.querySelector('#addDlg').getBoundingClientRect().top)")
            y0 = btn_y()
            pg.click('#nFind'); pg.wait_for_timeout(300)
            check(tag + '4b Find with no title says so and asks nothing', 'Type a title first' in pg.evaluate("document.querySelector('#toast').textContent") and not pg.evaluate("window.__calls"))
            pg.fill('#nTitle', 'Brown Eyed Girl'); pg.fill('#nArtist', 'Van Morrison'); pg.click('#nFind')
            pg.wait_for_selector('#nLookup [data-a="usematch"]', timeout=4000)
            check(tag + '4c the lookup is asked for the typed title and artist', pg.evaluate("window.__calls") == [{'title': 'Brown Eyed Girl', 'artist': 'Van Morrison'}], pg.evaluate("window.__calls"))
            below = pg.evaluate("document.querySelector('#nLookup').getBoundingClientRect().top >= document.querySelector('#addNew').getBoundingClientRect().bottom - 1")
            check(tag + '4c2 the results sit below Create and add, and the button has not moved within the dialog and is still on screen (%s to %s)' % (y0, btn_y()), below and btn_y() == y0 and pg.evaluate("(() => { const r = document.querySelector('#addNew').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; })()"), (y0, btn_y(), below))
            pg.click('#nLookup [data-a="sfget"]'); pg.wait_for_function("document.querySelectorAll('#nLookup [data-a=\"usematch\"]').length === 2", timeout=4000)
            check(tag + '4d a recording can be picked in Add Song too', True)
            pg.click('#nLookup [data-a="usematch"] >> nth=0'); pg.wait_for_timeout(200)
            check(tag + '4e Use fills BPM and Key, and leaves a typed Artist alone', (pg.input_value('#nBpm'), pg.input_value('#nKey'), pg.input_value('#nArtist')) == ('120', 'G', 'Van Morrison'), (pg.input_value('#nBpm'), pg.input_value('#nKey'), pg.input_value('#nArtist')))
            q = lambda: pg.evaluate("JSON.parse(localStorage.getItem('q:u-jo') || '[]')")
            check(tag + '4f nothing is queued for saving until Create and add', not [o for o in q() if o['t'] == 'songNew'])
            pg.click('#addNew'); pg.wait_for_timeout(700)
            row = [o['row'] for o in q() if o['t'] == 'songNew' and o['row']['title'] == 'Brown Eyed Girl']
            check(tag + '4g Create and add queues the song with the filled-in tempo and key', len(row) == 1 and row[0]['bpm'] == 120 and row[0]['musical_key'] == 'G' and row[0]['artist'] == 'Van Morrison', row)
            check(tag + '4g2 the new song shows on screen in the setlist', 'Brown Eyed Girl' in text(pg, '#list'))
            pg.click('#addBtn'); pg.wait_for_selector('#addDlg[open]')
            check(tag + '4h the next time Add Song opens, the old lookup list and boxes are clear', pg.evaluate("document.querySelector('#nLookup').children.length") == 0 and pg.input_value('#nKey') == '')
            check(tag + '4i no JavaScript errors', not errs, errs); ctx.close()

            # 5. the metronome button reads Click and Stop
            ctx, pg, errs = start(b, url, copy.deepcopy(ob.SEED), width)
            check(tag + '5a the bar button reads ▶ Click when idle', text(pg, '#go').strip() == '▶ Click', text(pg, '#go'))
            pg.click('#go'); pg.wait_for_timeout(500)
            check(tag + '5b it reads ■ Stop while the click runs', text(pg, '#go').strip() == '■ Stop', text(pg, '#go'))
            pg.click('#go'); pg.wait_for_timeout(300)
            check(tag + '5c and returns to ▶ Click when stopped', text(pg, '#go').strip() == '▶ Click', text(pg, '#go'))
            if phone: pg.click('#list article .rowmain')
            pg.click('#list article [data-a="play"] >> nth=0'); pg.wait_for_timeout(500)
            check(tag + '5d the song\'s own button and the bar button agree while running', text(pg, '#go').strip() == '■ Stop' and text(pg, '#list article [data-a="play"]').strip() == '■ Stop', (text(pg, '#go'), text(pg, '#list article [data-a="play"]')))
            pg.click('#list article [data-a="play"] >> nth=0'); pg.wait_for_timeout(300)
            check(tag + '5e stopping from the song button resets the bar button', text(pg, '#go').strip() == '▶ Click', text(pg, '#go'))
            pg.click('#gigBtn'); pg.wait_for_timeout(300)
            check(tag + '5f Gig Mode says ▶ Click as well', text(pg, '#gPlay').strip() == '▶ Click', text(pg, '#gPlay'))
            check(tag + '5g no JavaScript errors', not errs, errs); ctx.close()
        b.close()
    n = len(ob.results); passed = sum(ob.results)
    print('\n%d of %d checks passed' % (passed, n)); sys.exit(0 if passed == n else 1)

if __name__ == '__main__':
    main()
