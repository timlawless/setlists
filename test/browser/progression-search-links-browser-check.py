"""Browser check for the search links shown under "Find chords link" and "Find bass tab link" in Song Details.

The links are typed the way a person searches ("Runnin' down a dream, Tom Petty bass tab"): no quotation marks, the plain
Google search first, then the site-restricted searches, and the YouTube lesson search that was already there. The
direct Songsterr lookup is not part of this check: here the stand-in database makes it fail, which also proves the search
links still appear when the lookup is unavailable. Uses the in-memory stand-in for Supabase from
test/browser/onboarding-browser-check.py (no account, no network, no real database). Headless Chromium only; the check reads
the links the app builds, it never opens Google, so it cannot say how good Google's results are.

One-time setup:   pip install playwright   then   playwright install chromium
Run from the repository root:   python test/browser/progression-search-links-browser-check.py
It exits 0 when every check passes, and 1 otherwise. It is not run by `node --test`.
"""
import copy, importlib.util, sys
sys.dont_write_bytecode = True
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright

spec = importlib.util.spec_from_file_location('ob', Path(__file__).with_name('onboarding-browser-check.py'))
ob = importlib.util.module_from_spec(spec); spec.loader.exec_module(ob)
check = ob.check
JO = ('u-jo', 'jo@example.com')

def start(b, url, width):
    ctx, pg, errs = ob.open_page(b, url, copy.deepcopy(ob.SEED), signed_in=JO, width=width)
    pg.wait_for_selector('#sl:not([hidden])', timeout=8000); pg.wait_for_timeout(500)
    pg.select_option('#setlist', 'sl1'); pg.wait_for_timeout(600)
    return ctx, pg, errs

def open_song(pg, width, title='Mustang Sally'):
    pg.locator('#list article', has_text=title).first.locator('.rowmain').click(); pg.wait_for_timeout(300)
    art = '#list article.open' if width < 900 else '#pane article'
    pg.evaluate("(a) => { document.querySelector(a + ' details[data-more]').open = true; }", art); pg.wait_for_timeout(100)
    return art

def setf(pg, art, field, value):
    pg.evaluate("([a, f, v]) => { const el = document.querySelector(a + ' [data-f=\"' + f + '\"]'); el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); }", [art, field, value])

def find(pg, art, view):
    pg.click(art + ' [data-a="pv"][data-view="%s"]' % view); pg.wait_for_timeout(200)
    pg.click(art + ' [data-a="progfind"]'); pg.wait_for_timeout(900)
    rows = pg.evaluate("""(a) => [...document.querySelectorAll(a + ' [data-prog-links] li')].map(li => ({ text: li.innerText.replace(/\\s+/g, ' ').trim(), href: (li.querySelector('a') || {}).href || '', target: (li.querySelector('a') || {}).target || '', rel: (li.querySelector('a') || {}).rel || '' })).filter(x => x.href)""", art)
    BEST[:] = [x for x in rows if urlparse(x['href']).netloc == 'duckduckgo.com']
    return [x for x in rows if urlparse(x['href']).netloc != 'duckduckgo.com']

BEST = []   # the "Open best match" links of the last Find (kept apart from the search links)

def q_of(href): return parse_qs(urlparse(href).query).get('q', parse_qs(urlparse(href).query).get('search_query', ['']))[0]

def main():
    server, url = ob.serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width in (360, 1100):
            tag = '%dpx ' % width
            ctx, pg, errs = start(b, url, width); art = open_song(pg, width)
            setf(pg, art, 'title', "Runnin' Down a Dream"); setf(pg, art, 'artist', 'Tom Petty')

            r = find(pg, art, 'guitar')
            check(tag + '1a guitar view: four search links, in this order', [x['text'].split(' Search results')[0] for x in r] == ['Search Google: chords', 'Search Ultimate Guitar: chords', 'Search Songsterr', 'Search Chordify'], [x['text'] for x in r])
            check(tag + '1b the first is the plain search a person would type', q_of(r[0]['href']) == "Runnin' Down a Dream, Tom Petty chords" and urlparse(r[0]['href']).netloc == 'www.google.com', r[0]['href'])
            check(tag + '1c the site searches keep their site and the same words', q_of(r[1]['href']) == "Runnin' Down a Dream, Tom Petty chords site:tabs.ultimate-guitar.com" and q_of(r[2]['href']) == "Runnin' Down a Dream, Tom Petty site:songsterr.com" and q_of(r[3]['href']) == "Runnin' Down a Dream, Tom Petty site:chordify.net", [q_of(x['href']) for x in r])
            check(tag + '1d no search has quotation marks in it', not any('"' in q_of(x['href']) for x in r), [q_of(x['href']) for x in r])
            check(tag + '1e the lookup being unavailable is said, and the links are still there', 'unavailable' in pg.evaluate("document.querySelector('%s [data-prog-links]').innerText" % art) and len(r) == 4)

            check(tag + '1g guitar: two "Open best match" links come first, worded for Songsterr and Ultimate Guitar', [x['text'].split(' The top')[0] for x in BEST] == ['Open best Songsterr match: guitar tab', 'Open best Ultimate Guitar match: chords'], [x['text'] for x in BEST])
            check(tag + '1h they are DuckDuckGo "ducky" addresses for the song on each site', [q_of(x['href']) for x in BEST] == ["!ducky Runnin' Down a Dream Tom Petty guitar tab site:songsterr.com", "!ducky Runnin' Down a Dream Tom Petty chords site:tabs.ultimate-guitar.com"], [q_of(x['href']) for x in BEST])
            check(tag + '1i they warn that the result is not checked, and open safely in a new tab', all('not checked' in x['text'] and x['target'] == '_blank' and 'noopener' in x['rel'] and 'Open best match' in x['text'] for x in BEST), [x['text'] for x in BEST])

            r = find(pg, art, 'bass')
            check(tag + '2a bass view: four search links, in this order (the YouTube lesson search is kept)', [x['text'].split(' Search results')[0].split(' Video search')[0] for x in r] == ['Search Google: bass tab', 'Search Ultimate Guitar: bass tabs', 'Search Songsterr: bass tabs', 'Search YouTube: bass lesson'], [x['text'] for x in r])
            check(tag + '2b the first is the plain search a person would type', q_of(r[0]['href']) == "Runnin' Down a Dream, Tom Petty bass tab", r[0]['href'])
            check(tag + '2c Ultimate Guitar and Songsterr keep their site and bass words', q_of(r[1]['href']) == "Runnin' Down a Dream, Tom Petty bass tab site:tabs.ultimate-guitar.com" and q_of(r[2]['href']) == "Runnin' Down a Dream, Tom Petty bass site:songsterr.com", [q_of(x['href']) for x in r])
            check(tag + '2d the YouTube search is the one that was already there', urlparse(r[3]['href']).netloc == 'www.youtube.com' and q_of(r[3]['href']) == "Runnin' Down a Dream Tom Petty bass line lesson", r[3]['href'])
            check(tag + '2e every link opens in a new tab safely', pg.evaluate("(a) => [...document.querySelectorAll(a + ' [data-prog-links] a')].every(x => x.target === '_blank' && /noopener/.test(x.rel))", art))

            check(tag + '2g bass: the best-match links ask for bass tabs on each site', [q_of(x['href']) for x in BEST] == ["!ducky Runnin' Down a Dream Tom Petty bass tab site:songsterr.com", "!ducky Runnin' Down a Dream Tom Petty bass tab site:tabs.ultimate-guitar.com"], [q_of(x['href']) for x in BEST])

            setf(pg, art, 'title', 'Mustang Sally (Live) feat. Someone'); setf(pg, art, 'artist', 'Wilson Pickett (with the Band)')
            r = find(pg, art, 'bass')
            check(tag + '3 extras like (Live), feat. and with are tidied out of the search and the best-match links', q_of(r[0]['href']) == 'Mustang Sally, Wilson Pickett bass tab' and q_of(BEST[0]['href']) == '!ducky Mustang Sally Wilson Pickett bass tab site:songsterr.com', (q_of(r[0]['href']), q_of(BEST[0]['href'])))

            setf(pg, art, 'artist', ''); r = find(pg, art, 'bass')
            check(tag + '4 with no artist it asks for one and shows no links', len(r) == 0 and len(BEST) == 0 and 'artist' in pg.evaluate("document.querySelector('#toast').textContent").lower(), pg.evaluate("document.querySelector('#toast').textContent"))
            check(tag + '5 no JavaScript errors', not errs, errs); ctx.close()
        b.close()
    server.shutdown()
    print('%d of %d checks passed' % (sum(ob.results), len(ob.results)))
    return 0 if all(ob.results) else 1

if __name__ == '__main__':
    sys.exit(main())
