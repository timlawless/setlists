"""Browser check for member emails on the Band members screen (needs SQL v19 in the real database).

Every member of the band sees every member's email under their name. The emails are never saved on the device,
disappear when offline, are simply absent when SQL v19 has not been run yet, are escaped, and do not push the
screen sideways. Uses the same in-memory stand-in for Supabase as test/browser/onboarding-browser-check.py, so it
needs no account, no network and no real database; the SQL itself is checked by test/sql/member-emails-sql-check.mjs.
Headless Chromium only; nothing here was run on a real phone.

One-time setup:   pip install playwright   then   playwright install chromium
Run from the repository root:   python test/browser/member-emails-browser-check.py
It exits 0 when every check passes, and 1 otherwise. It is not run by `node --test`.
"""
import copy, importlib.util, sys
sys.dont_write_bytecode = True
from pathlib import Path
from playwright.sync_api import sync_playwright

spec = importlib.util.spec_from_file_location('ob', Path(__file__).with_name('onboarding-browser-check.py'))
ob = importlib.util.module_from_spec(spec); spec.loader.exec_module(ob)
check = ob.check
JO, SAM, MAYA = ('u-jo', 'jo@example.com'), ('u-sam', 'sam@example.com'), ('u-maya', 'maya@example.com')

def make_db(maya_email='maya@example.com'):
    db = copy.deepcopy(ob.SEED)
    db['users'] += [{'id': 'u-sam', 'email': 'sam@example.com', 'password': 'password1'}, {'id': 'u-maya', 'email': maya_email, 'password': 'password1'}]
    db['profiles'] += [{'id': 'u-sam', 'display_name': 'Sam'}, {'id': 'u-maya', 'display_name': 'Maya'}]
    db['band_members'] += [{'band_id': 'b1', 'user_id': 'u-sam', 'role': 'editor', 'roles': ['bassist'], 'last_setlist_id': None},
                           {'band_id': 'b1', 'user_id': 'u-maya', 'role': 'viewer', 'roles': ['drummer'], 'last_setlist_id': None}]
    return db

ROWS = "() => [...document.querySelectorAll('#memList li')].map(li => li.innerText.replace(/\\s+/g, ' ').trim())"
# everything the app saved on the device; "__db" is the stand-in's pretend server (it keeps its data in localStorage), so it is left out
LS = "() => JSON.stringify(Object.fromEntries(Object.keys(localStorage).filter(k => k !== '__db').map(k => [k, localStorage.getItem(k)])))"
SIDEWAYS = "() => { const d = document.querySelector('#memDlg'); return { dlg: d.scrollWidth <= d.clientWidth + 1, page: document.documentElement.scrollWidth <= innerWidth }; }"

def open_members(pg):
    pg.click('#menuBtn'); pg.wait_for_timeout(200); pg.click('#memBtn'); pg.wait_for_selector('#memDlg[open]'); pg.wait_for_timeout(700)

def start(b, url, db, who, width):
    ctx, pg, errs = ob.open_page(b, url, db, signed_in=who, width=width)
    pg.wait_for_selector('#sl:not([hidden])', timeout=8000); pg.wait_for_timeout(400)
    return ctx, pg, errs

def main():
    server, url = ob.serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width in (390, 1100):
            tag = '%dpx ' % width
            # 1. the owner
            ctx, pg, errs = start(b, url, make_db(), JO, width); open_members(pg); rows = pg.evaluate(ROWS)
            check(tag + '1a the owner sees all three emails', len(rows) == 3 and all(any(e in r for r in rows) for e in ('jo@example.com', 'sam@example.com', 'maya@example.com')), rows)
            sam = [r for r in rows if r.startswith('Sam')]
            check(tag + '1b each email sits with its own member, before the instrument line', sam and 'sam@example.com' in sam[0] and sam[0].index('sam@example.com') < sam[0].index('Bassist') and 'maya@' not in sam[0], rows)
            check(tag + '1c the email line is plain text, not a link or button', pg.evaluate("() => document.querySelectorAll('#memList a[href^=\"mailto\"]').length") == 0)
            blob = pg.evaluate(LS)
            check(tag + '2a nobody else\'s email is saved on the device (and the saved member list is there to prove the check looks)', 'members:b1' in blob and 'sam@example.com' not in blob and 'maya@example.com' not in blob, [k for k in ('sam@example.com', 'maya@example.com') if k in blob])
            r = pg.evaluate(SIDEWAYS); check(tag + '2b no sideways scrolling', r['dlg'] and r['page'], r)
            # 3. offline: the saved list shows, the emails do not
            pg.click('#memClose'); pg.evaluate('window.__failNet = true'); open_members(pg); rows = pg.evaluate(ROWS)
            check(tag + '3a offline: the saved member list still shows', len(rows) == 3 and any(r.startswith('Sam') for r in rows), rows)
            check(tag + '3b offline: no emails, and no error', not any('@' in r for r in rows) and not errs, [rows, errs])
            pg.evaluate('window.__failNet = false'); pg.click('#memClose'); open_members(pg)
            check(tag + '3c back online: the emails return', any('sam@example.com' in r for r in pg.evaluate(ROWS)), pg.evaluate(ROWS))
            check(tag + '3d no JavaScript errors', not errs, errs); ctx.close()

            # 4. an editor and a viewer see them too (the band chose: every member)
            for who, nm in ((SAM, 'an editor'), (MAYA, 'a viewer')):
                ctx, pg, errs = start(b, url, make_db(), who, width); open_members(pg); rows = pg.evaluate(ROWS)
                check(tag + '4 %s sees all three emails' % nm, len(rows) == 3 and all(any(e in r for r in rows) for e in ('jo@example.com', 'sam@example.com', 'maya@example.com')), rows)
                check(tag + '4 %s: no JavaScript errors' % nm, not errs, errs); ctx.close()

            # 5. SQL v19 not run yet: the screen works, with no emails
            db = make_db(); db['no_member_emails'] = True
            ctx, pg, errs = start(b, url, db, JO, width); open_members(pg); rows = pg.evaluate(ROWS)
            check(tag + '5a before v19 the member list still shows names and instruments', len(rows) == 3 and any('Sam' in r and 'Bassist' in r for r in rows), rows)
            check(tag + '5b before v19 there are no emails, no error message and no JavaScript errors', not any('@' in r for r in rows) and not errs and pg.evaluate("document.querySelector('#toast').classList.contains('on')") is False, [rows, errs])
            ctx.close()

            # 6. an odd or very long email is escaped and does not break the layout
            evil = 'x<img src=x onerror=window.__pwn=1>@example.com'
            ctx, pg, errs = start(b, url, make_db(evil), JO, width); open_members(pg); rows = pg.evaluate(ROWS)
            check(tag + '6a markup in an email is shown as text and never runs', pg.evaluate('window.__pwn') is None and any('<img src=x' in r for r in rows) and pg.evaluate("document.querySelectorAll('#memList img').length") == 0, rows)
            ctx.close()
            longe = 'a-very-long-email-address-that-keeps-going-on-and-on@a-long-subdomain.example-organisation.co.uk'
            ctx, pg, errs = start(b, url, make_db(longe), JO, width); open_members(pg)
            r = pg.evaluate(SIDEWAYS)
            check(tag + '6b a very long email wraps and does not push the screen sideways', r['dlg'] and r['page'] and any(longe in x for x in pg.evaluate(ROWS)), r)
            check(tag + '6c no JavaScript errors', not errs, errs); ctx.close()
        b.close()
    server.shutdown()
    print('%d of %d checks passed' % (sum(ob.results), len(ob.results)))
    return 0 if all(ob.results) else 1

if __name__ == '__main__':
    sys.exit(main())
