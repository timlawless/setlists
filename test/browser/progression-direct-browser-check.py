"""Browser check for the direct tab results under "Find chords link" / "Find bass tab link" (Songsterr and Ultimate Guitar pages).

Which kind of tab is looked for is decided by the Guitar chords / Bass line toggle that is selected when Find is tapped.
Each direct result says which site it is from and what it is (for example "Ultimate Guitar · Bass tab · 32,395 views"), opens the
page (Open) and can be saved at once (Use), like the lyrics finder; viewers get Open only; a result from any other site is never
shown. The search links from chunk 5e sit underneath. The function itself is replaced here by a stand-in that answers like the
real one; the matching is tested in test/progression-ranking.test.mjs. Uses the same in-memory stand-in for Supabase as
test/browser/link-feedback-browser-check.py. Headless Chromium only; nothing here was run on a real phone, and nothing here
calls Tavily, Songsterr or Ultimate Guitar.

One-time setup:   pip install playwright   then   playwright install chromium
Run from the repository root:   python test/browser/progression-direct-browser-check.py
It exits 0 when every check passes, and 1 otherwise. It is not run by `node --test`.
"""
import importlib.util, sys
sys.dont_write_bytecode = True
from pathlib import Path
from playwright.sync_api import sync_playwright

spec = importlib.util.spec_from_file_location('lf', Path(__file__).with_name('link-feedback-browser-check.py'))
lf = importlib.util.module_from_spec(spec); spec.loader.exec_module(lf)   # patches the shared stand-in (lf.ob.FAKE) on import
ob, check = lf.ob, lf.check

old = "    if (name === 'find-progression-link') return { data: { candidates: [{ title: b.title, artist: b.artist, track: 'Guitar', url: 'https://www.songsterr.com/a/wsa/test-tab-s1' }], note: '' }, error: null };"
assert ob.FAKE.count(old) == 1, 'the stand-in changed: update this check'
SS_GUITAR = "https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-tab-s81318"
SS_BASS = "https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-bass-tab-s81318"
UG_CHORDS = "https://tabs.ultimate-guitar.com/tab/tom-petty/runnin-down-a-dream-chords-1051760"
UG_BASS = "https://tabs.ultimate-guitar.com/tab/tom-petty/runnin-down-a-dream-bass-94700"
GUITAR = ("[{ id: 'songsterr:81318', title: \"Runnin' Down a Dream\", artist: 'Tom Petty', track: 'Distortion Guitar', trackName: 'Mike Campbell | Lead Guitar', url: '%s' },"   # the older answer shape still works
          " { id: 'ug:1051760', source: 'Ultimate Guitar', kind: 'Chords', track: 'Chords', title: 'Runnin Down A Dream', artist: 'Tom Petty', note: '', url: '%s' },"
          " { id: 'x:1', source: 'Elsewhere', kind: 'Chords', title: 'Nope', artist: 'Nobody', url: 'https://evil.example/tab/1' }]") % (SS_GUITAR, UG_CHORDS)
BASS = ("[{ id: 'songsterr:81318', source: 'Songsterr', kind: 'Bass tab', track: 'Bass tab', title: \"Runnin' Down a Dream\", artist: 'Tom Petty', note: '', url: '%s' },"
        " { id: 'ug:94700', source: 'Ultimate Guitar', kind: 'Bass tab', track: 'Bass tab', title: 'Runnin Down A Dream', artist: 'Tom Petty', note: '32,395 views', url: '%s' },"
        " { id: 'x:2', source: 'Elsewhere', kind: 'Bass tab', title: 'Nope', artist: 'Nobody', url: 'https://www.musicnotes.com/x' }]") % (SS_BASS, UG_BASS)
ob.FAKE = ob.FAKE.replace(old, "    if (name === 'find-progression-link') { (window.__prog = window.__prog || []).push(b.instrument); return { data: { candidates: b.instrument === 'bass' ? %s : %s, note: '' }, error: null }; }" % (BASS, GUITAR))

ROWS = "(a) => [...document.querySelectorAll(a + ' [data-prog-links] li')].map(li => ({ text: li.innerText.replace(/\\s+/g, ' ').trim(), href: (li.querySelector('a') || {}).href || '', target: (li.querySelector('a') || {}).target || '', rel: (li.querySelector('a') || {}).rel || '', use: !!li.querySelector('[data-a=\"proguse\"]') })).filter(x => x.href)"

def find(pg, art, view):
    pg.click(art + ' [data-a="pv"][data-view="%s"]' % view); pg.wait_for_timeout(200)
    pg.click(art + ' [data-a="progfind"]'); pg.wait_for_selector(art + ' [data-prog-links] a.openbtn', timeout=4000); pg.wait_for_timeout(200)
    return pg.evaluate(ROWS, art)

def use(pg, art, n):   # the n-th Use button (0 = first result)
    pg.locator(art + ' [data-a="proguse"]').nth(n).click(); pg.wait_for_timeout(1000)

def main():
    server, url = ob.serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width in (360, 1100):
            tag = '%dpx ' % width
            ctx, pg, errs = lf.start(b, url, width); art = lf.open_song(pg, width)
            asked = []; pg.on('dialog', lambda d: (asked.append(d.message), d.accept()))
            lf.setf(pg, art, 'title', "Runnin' Down a Dream"); lf.setf(pg, art, 'artist', 'Tom Petty')

            r = find(pg, art, 'guitar')
            check(tag + '1a guitar selected: the function is asked for guitar', pg.evaluate('window.__prog') == ['guitar'], pg.evaluate('window.__prog'))
            check(tag + '1b two direct results, from the two sites; the unknown site is never shown', len(r) == 6 and 'evil.example' not in ' '.join(x['href'] for x in r), [x['text'][:40] for x in r])
            check(tag + '1c the Songsterr result (older answer shape) still reads sensibly', "Tom Petty – Runnin' Down a Dream" in r[0]['text'] and 'Songsterr · Mike Campbell | Lead Guitar tab' in r[0]['text'], r[0]['text'])
            check(tag + '1d the Ultimate Guitar result says site and kind', 'Runnin Down A Dream' in r[1]['text'] and 'Ultimate Guitar · Chords' in r[1]['text'], r[1]['text'])
            check(tag + '1e Open goes to each page, in a new tab', r[0]['href'] == SS_GUITAR and r[1]['href'] == UG_CHORDS and all(x['target'] == '_blank' and 'noopener' in x['rel'] for x in r[:2]), [x['href'] for x in r[:2]])
            check(tag + '1f both have a Use button and the search links are underneath, plain Google first', r[0]['use'] and r[1]['use'] and r[2]['text'].startswith('Search Google: chords') and not any(x['use'] for x in r[2:]), [x['text'][:28] for x in r])

            r = find(pg, art, 'bass')
            check(tag + '2a bass selected: the function is asked for bass', pg.evaluate('window.__prog') == ['guitar', 'bass'], pg.evaluate('window.__prog'))
            check(tag + '2b Songsterr bass page, then Ultimate Guitar with its view count', 'Songsterr · Bass tab' in r[0]['text'] and 'Ultimate Guitar · Bass tab · 32,395 views' in r[1]['text'], [r[0]['text'], r[1]['text']])
            check(tag + '2c Open goes to the bass pages (the address Tim linked, and the Ultimate Guitar bass tab)', r[0]['href'] == SS_BASS and r[1]['href'] == UG_BASS and len(r) == 6, [x['href'] for x in r[:2]])
            check(tag + '2d the bass search links are underneath', r[2]['text'].startswith('Search Google: bass tab'), r[2]['text'][:30])

            n0 = len(lf.ops(pg)); use(pg, art, 0)
            check(tag + '3a Use on the Songsterr bass result saves it at once, like lyrics', lf.song(pg).get('bassline_url') == SS_BASS and not lf.song(pg).get('chords_url') and len(lf.ops(pg)) == n0 + 1, (lf.song(pg).get('bassline_url'), lf.song(pg).get('chords_url')))
            check(tag + '3b and says so', lf.toast(pg) == 'Bass line link saved.', lf.toast(pg))
            find(pg, art, 'bass'); use(pg, art, 1)
            check(tag + '3c Use on the Ultimate Guitar result asks before replacing, then saves it', any('Replace the saved bass line link' in m and UG_BASS in m for m in asked) and lf.song(pg).get('bassline_url') == UG_BASS, (asked[-1:], lf.song(pg).get('bassline_url')))
            find(pg, art, 'guitar'); use(pg, art, 1)
            check(tag + '3d Use on the Ultimate Guitar chords result saves the chords box and leaves the bass link alone', lf.song(pg).get('chords_url') == UG_CHORDS and lf.song(pg).get('bassline_url') == UG_BASS and lf.toast(pg) == 'Guitar chords link saved.', (lf.song(pg).get('chords_url'), lf.song(pg).get('bassline_url'), lf.toast(pg)))
            check(tag + '4a no JavaScript errors', not errs, errs); ctx.close()

            ctx, pg, errs = lf.start(b, url, width, role='viewer'); art = lf.open_song(pg, width)
            r = find(pg, art, 'bass')
            check(tag + '5a a viewer can Open both direct results but has no Use button', r[0]['href'] == SS_BASS and r[1]['href'] == UG_BASS and not any(x['use'] for x in r), [(x['text'][:30], x['use']) for x in r])
            check(tag + '5b no JavaScript errors', not errs, errs); ctx.close()
        b.close()
    server.shutdown()
    print('%d of %d checks passed' % (sum(ob.results), len(ob.results)))
    return 0 if all(ob.results) else 1

if __name__ == '__main__':
    sys.exit(main())
