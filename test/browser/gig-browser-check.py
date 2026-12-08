"""Browser check for Gig Mode: the pinned Previous / Click / Next strip, its compact version on short screens,
and the next-song cue (tempo, key and time-signature changes).

Uses the same in-memory stand-in for Supabase as test/browser/onboarding-browser-check.py (imported from it), so it
needs no account, no network and no real database. It runs in headless Chromium only: it cannot show how iOS
Safari draws a pinned strip, how the phone's own toolbars change the visible height, or what it feels like in the
hand. Those are manual checks (docs/go-live-checklist.md, section B17).

One-time setup:   pip install playwright   then   playwright install chromium
Run from the repository root:   python test/browser/gig-browser-check.py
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

LONG = '\n'.join(['Intro: Am  C  D  Am', 'Verse: Am  C  D  Am  Am  C  D  Am', 'Chorus: F  G  Am  Am  F  G  Am  Am',
                  'Bridge: C  G  Am  F  C  G  Am  F', 'Solo: Am  G  F  E', 'Outro: Am  C  D  Am'] * 3)

def song(i, title, bpm, key, time, chords):
    return {'id': 's%d' % i, 'band_id': 'b1', 'title': title, 'artist': 'Test Band', 'bpm': bpm, 'musical_key': key,
            'time_signature': time, 'chords': chords, 'root_notes': '', 'notes': '', 'deleted_at': None, 'updated_at': '2026-01-01T00:00:00Z'}

def gig_db():
    db = copy.deepcopy(ob.SEED)
    db['songs'] = [song(1, 'Short Chart', 100, 'Am', '4/4', 'Am  C  D  Am'),
                   song(2, 'Long Chart', 105, 'C', '4/4', LONG),
                   song(3, 'Waltz Time', 105, 'C', '6/8', LONG),
                   song(4, 'Bare Song', None, None, '6/8', '')]
    db['setlist_songs'] = [{'id': 'x%d' % i, 'band_id': 'b1', 'setlist_id': 'sl1', 'song_id': 's%d' % i, 'position': i, 'deleted_at': None} for i in (1, 2, 3, 4)]
    db['band_members'][0]['roles'] = ['guitarist']; db['band_members'][0]['last_setlist_id'] = 'sl1'
    return db

MEASURE = """() => {
  const q = (s) => document.querySelector(s), rect = (e) => e.getBoundingClientRect();
  const nav = rect(q('.gnav')), bar = rect(q('#bar')), strip = q('.gstrip'), stripR = rect(strip), g = q('#gig');
  const prev = strip.previousElementSibling, prevR = prev ? rect(prev) : null, cueR = rect(q('.next'));
  return { vh: innerHeight, vw: innerWidth, navTop: Math.round(nav.top), navBottom: Math.round(nav.bottom), navLeft: Math.round(nav.left), navRight: Math.round(nav.right),
    barTop: Math.round(bar.top), stripTop: Math.round(stripR.top), stripPos: getComputedStyle(strip).position, stripDisplay: getComputedStyle(strip).display, nextTop: Math.round(cueR.top), nextBottom: Math.round(cueR.bottom), navPos: getComputedStyle(q('.gnav')).position,
    prevBottom: prevR ? Math.round(prevR.bottom) : 0, scrollable: g.scrollHeight > g.clientHeight + 1, hOverflow: document.documentElement.scrollWidth > innerWidth || g.scrollWidth > g.clientWidth + 1,
    barH: Math.round(bar.height), count: q('.gtop small') ? q('.gtop small').textContent : '' };
}"""

def open_gig(b, url, w, h, start_at=None):
    ctx, pg, errs = ob.open_page(b, url, gig_db(), signed_in=JO, width=w)
    pg.set_viewport_size({'width': w, 'height': h})
    pg.wait_for_selector('#list article', timeout=8000); pg.wait_for_timeout(400)
    pg.click('#gigBtn'); pg.wait_for_selector('#gig:not([hidden])'); pg.wait_for_timeout(300)
    for _ in range(start_at or 0): pg.click('#gNext'); pg.wait_for_timeout(120)
    return ctx, pg, errs

VIEWPORTS = [('phone portrait 390x844', 390, 844), ('phone portrait 375x667', 375, 667), ('small phone 360x640', 360, 640),
             ('small phone with browser bars 360x560', 360, 560), ('phone landscape 844x390', 844, 390), ('phone landscape 667x375', 667, 375),
             ('tablet portrait 820x1180', 820, 1180), ('tablet landscape 1180x820', 1180, 820), ('laptop 1366x768', 1366, 768)]

def main():
    server, url = ob.serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, w, h in VIEWPORTS:
            for song_name, idx in (('short chart', 0), ('long chart', 1)):
                for running in (False, True):
                    tag = '%s, %s%s: ' % (name, song_name, ', click running' if running else '')
                    ctx, pg, errs = open_gig(b, url, w, h, idx)
                    if running: pg.click('#gPlay'); pg.wait_for_timeout(700)
                    m = pg.evaluate(MEASURE)
                    inside = 0 <= m['navTop'] and m['navBottom'] <= m['barTop'] + 1 and m['navLeft'] >= 0 and m['navRight'] <= m['vw']
                    check(tag + 'Previous, Click and Next are on screen, above the metronome bar, without scrolling', inside, m)
                    check(tag + 'no sideways scrolling', not m['hOverflow'], m)
                    check(tag + 'the buttons sit at the bottom edge, just above the bar, so they are in the same place for every song', m['barTop'] - m['navBottom'] <= 10, m)
                    if m['scrollable']:
                        pg.evaluate("document.querySelector('#gig').scrollTop = 99999"); pg.wait_for_timeout(150)
                        e = pg.evaluate(MEASURE)
                        # the cue sits between the last panel and the buttons in both versions, so nothing may overlap it
                        check(tag + 'scrolled to the end, the last panel and the cue are not hidden behind the pinned part', e['prevBottom'] <= e['nextTop'] + 1 and e['nextBottom'] <= e['navTop'] + 1 and e['navBottom'] <= e['barTop'] + 1, e)
                    if running:
                        check(tag + 'room left for the song above the pinned part', (m['navTop'] if m['stripDisplay'] == 'contents' else m['stripTop']) >= 120, m)
                        print('   info %s: room above the pinned part %dpx of %dpx (bar %dpx)' % (tag.strip(': '), m['navTop'] if m['stripDisplay'] == 'contents' else m['stripTop'], m['vh'], m['barH']))
                    check(tag + 'no JavaScript errors', not errs, errs); ctx.close()

        # the switch between the full strip and the compact one is at 600px tall
        for h, full in ((601, True), (600, False)):
            ctx, pg, errs = open_gig(b, url, 700, h, 1)
            m = pg.evaluate(MEASURE)
            ok = (m['stripPos'] == 'sticky' and m['stripDisplay'] != 'contents' and m['navPos'] != 'sticky') if full else (m['stripDisplay'] == 'contents' and m['navPos'] == 'sticky')
            check('700x%d: %s' % (h, 'the whole strip (cue and buttons) is pinned' if full else 'only the buttons are pinned, the cue scrolls with the page'), ok, m)
            ctx.close()

        # every height around the switch, in landscape and portrait: the buttons stay on screen, the song keeps room, and the compact buttons are never bigger than 64px
        for w, heights in ((844, (280, 320, 390, 500, 501, 560, 599, 600, 601, 640, 700)), (390, (480, 520, 560, 599, 600, 601, 667, 844)), (320, (480, 568, 600, 601))):
            for h in heights:
                ctx, pg, errs = open_gig(b, url, w, h, 1); pg.click('#gPlay'); pg.wait_for_timeout(500); m = pg.evaluate(MEASURE)
                compact = m['stripDisplay'] == 'contents'; room = m['navTop'] if compact else m['stripTop']; height = m['navBottom'] - m['navTop']
                check('%dx%d, click running: buttons on screen above the bar, %dpx of room for the song, %s' % (w, h, room, 'compact buttons %dpx tall' % height if compact else 'whole strip pinned'),
                      0 <= m['navTop'] and m['navBottom'] <= m['barTop'] + 1 and room >= 120 and (height <= 64 if compact else True) and compact == (h <= 600), m)
                ctx.close()

        # a song that changes tempo, key and time signature at once: the whole cue stays readable on the narrowest phones, pinned or not
        three = gig_db(); three['songs'] = [song(1, 'Opening Number', 100, 'Am', '4/4', 'Am'), song(2, 'Totally Different Waltz', 80, 'E', '6/8', 'E')]
        three['setlist_songs'] = [{'id': 'x%d' % i, 'band_id': 'b1', 'setlist_id': 'sl1', 'song_id': 's%d' % i, 'position': i, 'deleted_at': None} for i in (1, 2)]
        for w, h in ((320, 700), (360, 740), (390, 844), (320, 560), (844, 390)):
            ctx, pg, errs = ob.open_page(b, url, three, signed_in=JO, width=w); pg.set_viewport_size({'width': w, 'height': h})
            pg.wait_for_selector('#list article', timeout=8000); pg.wait_for_timeout(300); pg.click('#gigBtn'); pg.wait_for_timeout(400)
            c = text(pg, '.next'); clipped = pg.evaluate("(()=>{const n=document.querySelector('.next');return n.scrollHeight>n.clientHeight+1})()")
            check('%dx%d: a cue with tempo, key and time changes is shown in full' % (w, h), all(x in c for x in ('slower', 'key change', 'time change')) and not clipped, (c, clipped))
            ctx.close()

        # the cue
        ctx, pg, errs = open_gig(b, url, 390, 844, 0)
        cue = lambda: text(pg, '.next')
        c = cue()
        check('cue 1: a faster, different-key next song says so', 'Next: Long Chart · 105 bpm (5 faster) · C (key change)' in c, c)
        check('cue 1b: the changes are highlighted', pg.evaluate("document.querySelectorAll('.next .chg').length") == 2)
        pg.click('#gNext'); pg.wait_for_timeout(200); c = cue()
        check('cue 2: only a time-signature change is named when tempo and key match', 'Next: Waltz Time · 105 bpm · C · 6/8 (time change)' in c and 'faster' not in c and 'key change' not in c, c)
        pg.click('#gNext'); pg.wait_for_timeout(200); c = cue()
        check('cue 3: a next song with no tempo or key names no change', c.strip().replace('\n', ' ') == 'Next: Bare Song · – bpm · –', c)
        pg.click('#gNext'); pg.wait_for_timeout(200)
        check('cue 4: on the last song it says so and the buttons are still pinned', 'Last song in the setlist' in cue() and pg.is_disabled('#gNext') and not pg.is_disabled('#gPrev'))
        for _ in range(3): pg.click('#gPrev'); pg.wait_for_timeout(120)
        c = cue()
        check('cue 5: going back to the start shows the first cue again, and Previous is off', 'Long Chart · 105 bpm (5 faster)' in c and pg.is_disabled('#gPrev'))
        pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(150)
        check('the arrow keys and the counter still work', '2 of 4' in text(pg, '.gtop'))
        pg.click('#gPlay'); pg.wait_for_timeout(300)
        check('Click starts and stops the metronome and its label follows', 'Stop' in text(pg, '#gPlay') and pg.evaluate("document.querySelector('#bar').classList.contains('on')"))
        pg.click('#gPlay'); pg.wait_for_timeout(300)
        check('Click stops again', 'Click' in text(pg, '#gPlay'))
        check('role ordering is unchanged: a guitarist still sees the chords first', pg.evaluate("document.querySelector('#gig .panel h3').textContent") == 'Chords')
        check('no JavaScript errors', not errs, errs); ctx.close()
        # the page behind Gig Mode does not scroll: no second scroll bar beside the chart's own (needs real scroll bars, which headless Chromium hides by default)
        b2 = p.chromium.launch(ignore_default_args=['--hide-scrollbars'])
        for w, h in ((1100, 700), (1366, 768)):
            ctx, pg, errs = open_gig(b2, url, w, h, 1)
            r = pg.evaluate("({bar: innerWidth - document.documentElement.clientWidth, over: getComputedStyle(document.documentElement).overflowY, gigBar: document.querySelector('#gig').scrollHeight > document.querySelector('#gig').clientHeight})")
            check('%dx%d, scroll bars shown: only the chart scrolls while Gig Mode is open (page scroll bar width %dpx)' % (w, h, r['bar']), r['bar'] == 0 and r['over'] == 'hidden' and r['gigBar'], r)
            pg.click('#gigClose'); pg.wait_for_timeout(300)
            r = pg.evaluate("({over: getComputedStyle(document.documentElement).overflowY, scrolls: document.documentElement.scrollHeight > innerHeight})")
            check('%dx%d: after closing Gig Mode the page scrolls normally again' % (w, h), r['over'] != 'hidden' and r['scrolls'], r)
            ctx.close()
        b2.close()
        b.close()
    server.shutdown()
    print('%d of %d checks passed' % (sum(ob.results), len(ob.results)))
    return 0 if all(ob.results) else 1

if __name__ == '__main__':
    sys.exit(main())
