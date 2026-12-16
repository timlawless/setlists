"""Browser check for the direct tab results under "Find chords link" / "Find bass tab link" (the Songsterr end pages).

Which kind of tab is looked for is decided by the Guitar chords / Bass line toggle that is selected when Find is tapped.
Each direct result opens the tab page (Open) and can be saved at once (Use), like the lyrics finder; viewers get Open only. The
search links from chunk 5e still sit underneath. The function itself is replaced here by a stand-in that answers like the real
one (the guitar page, or the bass page with its own address); the ranking is tested in test/progression-ranking.test.mjs.
Uses the same in-memory stand-in for Supabase as test/browser/link-feedback-browser-check.py. Headless Chromium only; nothing
here was run on a real phone, and nothing here calls Songsterr.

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
GUITAR = "{ id: 'songsterr:81318', title: \"Runnin' Down a Dream\", artist: 'Tom Petty', track: 'Distortion Guitar', trackName: 'Mike Campbell | Lead Guitar', views: 56063, url: 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-tab-s81318' }"
BASS = "{ id: 'songsterr:81318', title: \"Runnin' Down a Dream\", artist: 'Tom Petty', track: 'Electric Bass (finger)', trackName: 'Jeff Lynne | Synth Bass', views: 31939, url: 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-bass-tab-s81318' }"
ob.FAKE = ob.FAKE.replace(old, "    if (name === 'find-progression-link') { (window.__prog = window.__prog || []).push(b.instrument); return { data: { candidates: [b.instrument === 'bass' ? %s : %s], note: '' }, error: null }; }" % (BASS, GUITAR))

ROWS = "(a) => [...document.querySelectorAll(a + ' [data-prog-links] li')].map(li => ({ text: li.innerText.replace(/\\s+/g, ' ').trim(), href: (li.querySelector('a') || {}).href || '', target: (li.querySelector('a') || {}).target || '', rel: (li.querySelector('a') || {}).rel || '', use: !!li.querySelector('[data-a=\"proguse\"]') })).filter(x => x.href)"

def find(pg, art, view):
    pg.click(art + ' [data-a="pv"][data-view="%s"]' % view); pg.wait_for_timeout(200)
    pg.click(art + ' [data-a="progfind"]'); pg.wait_for_selector(art + ' [data-prog-links] a.openbtn', timeout=4000); pg.wait_for_timeout(200)
    return pg.evaluate(ROWS, art)

def main():
    server, url = ob.serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width in (360, 1100):
            tag = '%dpx ' % width
            ctx, pg, errs = lf.start(b, url, width); art = lf.open_song(pg, width)
            lf.setf(pg, art, 'title', "Runnin' Down a Dream"); lf.setf(pg, art, 'artist', 'Tom Petty')

            r = find(pg, art, 'guitar')
            check(tag + '1a guitar selected: the function is asked for guitar', pg.evaluate('window.__prog') == ['guitar'], pg.evaluate('window.__prog'))
            check(tag + '1b the direct result names the artist, the song and the track', "Tom Petty – Runnin' Down a Dream" in r[0]['text'] and 'Songsterr · Mike Campbell | Lead Guitar tab' in r[0]['text'], r[0]['text'])
            check(tag + '1c Open goes to the guitar tab page, in a new tab', r[0]['href'] == 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-tab-s81318' and r[0]['target'] == '_blank' and 'noopener' in r[0]['rel'], r[0])
            check(tag + '1d the four search links from chunk 5e are still underneath, plain Google first', [x['text'][:24] for x in r[1:]] == ['Search Google: chords Se', 'Search Ultimate Guitar: ', 'Search Songsterr Search ', 'Search Chordify Search r'] and r[1]['href'].startswith('https://www.google.com/search'), [x['text'][:30] for x in r])

            r = find(pg, art, 'bass')
            check(tag + '2a bass selected: the function is asked for bass', pg.evaluate('window.__prog') == ['guitar', 'bass'], pg.evaluate('window.__prog'))
            check(tag + '2b the direct result names the bass track', 'Songsterr · Jeff Lynne | Synth Bass tab' in r[0]['text'], r[0]['text'])
            check(tag + '2c Open goes to the bass tab page (the address Tim linked)', r[0]['href'] == 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-bass-tab-s81318', r[0]['href'])
            check(tag + '2d the bass search links are underneath', r[1]['text'].startswith('Search Google: bass tab') and len(r) == 5, [x['text'][:30] for x in r])

            n0 = len(lf.ops(pg)); pg.click(art + ' [data-a="proguse"]'); pg.wait_for_timeout(1000)
            check(tag + '3a Use on the bass result saves the bass page at once, like lyrics', lf.song(pg).get('bassline_url') == 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-bass-tab-s81318' and not lf.song(pg).get('chords_url') and len(lf.ops(pg)) == n0 + 1, (lf.song(pg).get('bassline_url'), lf.song(pg).get('chords_url')))
            check(tag + '3b and says so', lf.toast(pg) == 'Bass line link saved.', lf.toast(pg))

            find(pg, art, 'guitar'); n1 = len(lf.ops(pg)); pg.click(art + ' [data-a="proguse"]'); pg.wait_for_timeout(1000)
            check(tag + '3c Use on the guitar result saves the guitar page in the chords box, and leaves the bass link alone', lf.song(pg).get('chords_url') == 'https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-tab-s81318' and lf.song(pg).get('bassline_url', '').endswith('bass-tab-s81318') and len(lf.ops(pg)) == n1 + 1, (lf.song(pg).get('chords_url'), lf.song(pg).get('bassline_url')))
            check(tag + '3d and says so', lf.toast(pg) == 'Guitar chords link saved.', lf.toast(pg))
            check(tag + '4a no JavaScript errors', not errs, errs); ctx.close()

            ctx, pg, errs = lf.start(b, url, width, role='viewer'); art = lf.open_song(pg, width)
            r = find(pg, art, 'bass')
            check(tag + '5 a viewer can Open a direct result but has no Use button', len(r) >= 1 and r[0]['href'].startswith('https://www.songsterr.com/') and not any(x['use'] for x in r), [(x['text'][:30], x['use']) for x in r])
            check(tag + '5b no JavaScript errors', not errs, errs); ctx.close()
        b.close()
    server.shutdown()
    print('%d of %d checks passed' % (sum(ob.results), len(ob.results)))
    return 0 if all(ob.results) else 1

if __name__ == '__main__':
    sys.exit(main())
