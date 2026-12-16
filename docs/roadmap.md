# Roadmap

Tick items off as they are done. Read `architecture.md` first: it records the decisions and the reasons.

Last updated: November 2026. This version replaces the earlier plan, which was written before the web app was built.
The earlier plan is kept below (steps 1 to 7) with the outcome of each step, so nothing from it is lost.

## Where things stand
- Free, never commercial. Devices: iPhone, Android, tablets. Backend: Supabase.
- **PWA first is decided and built.** The app is an installable web app served from `app/` on GitHub Pages.
  The Expo (native) option is parked and can be revisited if a native feature is ever needed.
- Sharing is built and can be tested with bandmates: sign-in, invite codes, shared songs and setlists, shared history.
- The app has four access levels (owner, admin, editor, viewer) and instrument roles (singer, guitarist, bassist,
  drummer, keyboards, backing singer) that change what gig mode puts first.
- The installed iPhone test was reported good. The main items in flight are the email setup for password reset and
  sign-in codes, and the live test of offline editing, the flash limit and the backup lookup (all built, not yet on the site).

## Mobile layout refinement (ChatGPT branch)
- First pass reviewed on a Flip 7. The initial typography-only changes were too subtle to notice.
- The latest CSS-only pass lets full artist names wrap in setlist cards and tightens the expanded editor's field, progression-bar and button-group spacing. Shared editor spacing applies to desktop single-pane and the left list in dual-pane; narrow-screen overrides tighten it further. Gig Mode spacing and metronome scroll clearance remain scoped to mobile.
- The first textarea-height adjustment was too subtle to notice and is not being treated as a confirmed improvement.
- The song-editor Open links use compact, consistent padding. A follow-up CSS-only adjustment gives Open and Remove link controls the same 26px height and vertical alignment, including in the progression fields; awaiting preview review. The Details `More` section is now consistent in single-pane and split-pane layouts; role-prioritised fields remain in the main view and secondary fields, listening, other links and the change reason are grouped under `More`. The direct Songsterr tab lookup, autosave confirmation and manual-entry/paste-link guidance are implemented on `chatgpt-dev`. The `find-progression-link` Edge Function has been deployed and tested: it returns direct Songsterr pages for some songs, while less well-known or alternate versions may fall back to search links. Those fallbacks are not direct tab links.
- **Awaiting review:** compare normal setlist on mobile and desktop single-pane, the dual-pane left list and right editor, and Gig Mode on the Flip 7 and S24. Also check the progression fields, Find/Use/Open flow and manual link paste on phone and desktop. No browser/device automation was run for these CSS-only changes.

## Done
- [x] Interactive prototype (`prototype/`): bands, several setlists per band, song editing and reordering, original
      key/tempo with a version picker, YouTube link, lyrics link and lyrics text, sheet music and tab links, change
      history with restore, offline demo, light and dark themes, metronome with sound and flash.
- [x] `core/`: change history, offline queue, metronome scheduler and flash rule, link cleaner, sheet music link list. 23 tests. The offline modules in `app/` have their own 54 Node tests in `test/` (`node --test test/*.test.mjs`).
- [x] Architecture notes and decisions.
- [x] Repo on GitHub.
- [x] PWA test page and device tests (Android phone and tablet; iPhone browser and home-screen app).
- [x] Web app, built in these releases (each SQL file is run once, in order, in the Supabase SQL Editor):

| Release | What it added | SQL | Status |
| --- | --- | --- | --- |
| Test build v2 | Email and password sign-in, bands, invite codes, songs, setlists, change history, iOS audio fix | v1 | Done |
| Setlist screen | Song cards with title, artist, artist version, time signature, BPM, key, chords, notes, lyrics link, YouTube link, sheet music and tab links; reordering; metronome bar with flash; light and dark; offline reading | v1 | Done |
| Key and BPM lookup | Look up button, picker of matches, Edge Function `lookup-song` calling GetSongBPM | none | Built, waiting for the API key |
| Backup lookup source | The function falls back to Song Finder (no key needed) when there is no GetSongBPM key or it has no match; every match shows its source and a confidence level, with a warning when two readings disagree | none (redeploy the function) | Built, not yet on the site |
| Change history with reasons | History per song: who, when, what changed, optional reason | v2 | Done |
| Roles and gig mode | Instrument roles per band, full-screen gig mode with role-specific panels, root notes for bass | v3 | Done |
| Access levels | Owner, admin, editor, viewer; band members screen; invite codes with a level; remove, leave, transfer ownership | v4 | Done |
| Quality of life | Click button also stops the metronome; app reopens on the last-used setlist; no reload when returning to the tab | v5 | Done |
| Manage songs, setlists, bands | Song library with search and delete; delete song from its details; setlist rename, duplicate, delete; owner-only band delete | v6 | Done |
| Sign-in codes, reset, logo | Forgot password by emailed code, sign-in code, sign-up confirmation, change password, band logo | v7 | Built, waiting on email setup |
| Offline editing | Edits are saved on the device and sync when there is a connection; conflicts are shown for you to resolve; sync status in the header | none | Done (checklist passed) |
| Flash safety | The full-screen flash never exceeds three flashes a second, and asks for confirmation the first time it is switched on | none | Done (checklist passed) |
| Better song lookup | Song Finder results are a ranked list of recordings (exact title and your artist first, karaoke and tribute last) and you pick one to get its tempo and key | none (redeploy the function) | Built, not yet on the site |
| Band link | The owner or an admin chooses a link ending, for example `/#wc`, that opens the band | v8 | Built, not yet on the site |
| Metronome beat dots and sound rescue | Big beat dots (one per beat in the time signature, beat 1 green) in the metronome bar: in the empty middle on tablets and laptops, a row above the controls on phones while running; a safer sound start for iPhones (starts inside the tap, never waits forever, retries once, shows a warning if sound is blocked); the dots keep time from the phone's own timer when sound is blocked; the full-screen flash stays as an optional tick box | none | Built, not yet on the site; tested in headless Chromium with a real and a fake audio engine, not on a real iPhone |
| One pane or two, standing invite code, email choices | On a wide screen the setlist and song details are split 50/50, the details panel fills the window down to the metronome bar, and a button in the top bar switches to one pane (remembered on that device); Add song and Gig mode stay within the setlist's width; the invite code for each level stays the same until someone makes a new one, Share invite and Email invite show without making a code, and Email invite on a computer offers your email app, Gmail, Outlook or a copy of the message | none (codes are stored with an expiry 100 years away) | Built, not yet on the site; tested in headless Chromium and a simulated browser, not on a real email account |
| Accept-invitation page (phase 2) | An invitation link opens "Join [band]" with the access level, email, password, confirm password and an optional name, and one Accept invitation and join button; no code to type; an email that already has an account is moved to Sign in and joins after signing in; a wrong or expired link says so; the share message now leads with the link and keeps the code as a backup | v9 | Built, not yet on the site; tested in headless Chromium and on a real in-memory Postgres, not on a real phone or the real database |
| Faster launch on slow connections (step 2) | The offline helper (`sw.js`) still asks the network first so uploads show up, but if the network has not answered within one second it opens the saved copy at once and refreshes it in the background; a server error in the middle of an upload no longer overwrites the saved copy | none; `sw.js` changes | Built, not yet on the site; tested in headless Chromium against a server made slow, broken or offline, not on a real phone |
| Faster login and clearer sign-up (phase 1) | The sign-in and create boxes are a real form with one submit button, so the phone keyboard's Go key submits on every device (and password managers can offer to save); the create view has a coloured top band, its own welcome line, a Confirm password box and a Create my account button, clearly different from the plain sign-in view; at launch a saved sign-in shows a loading screen instead of the sign-in card, and the saved setlist is drawn at once from the copy kept on the device while the server is checked in the background | none | Built, not yet on the site; tested in headless Chromium with a real Enter key and a slow fake server, not on a real phone |
| UI cleanup 2: tablets and laptops | On screens 900 px wide or more the setlist sits on the left and the open song's details (with Save, Move up and Move down) on the right, which stays in view while the list scrolls; the first song is selected for you; text is a little larger; narrower screens keep the inline details and resizing across 900 px switches layouts by itself | none | Built, not yet on the site; tested in headless Chromium at 1366, 1280 and 1024 px wide plus 820 and 390 px, not on a real tablet |
| UI cleanup 1: small phones | One compact row per song (about 4 fit where 1.5 did), tap the title to open details, Move up and Move down inside the details; BPM and key shown first; 44 px buttons and boxes on touch screens; metronome bar slim when idle; band name replaces the band picker when there is one band; menu, members and add-song screens fill a phone and keep Close pinned at the top | none | Built, not yet on the site; tested in headless Chromium at four screen sizes, not on a real phone |
| Simpler welcome screen (build A) | First screen is two big choices (I am new / I already have an account); each shows only its own short form with plain help text; the invite code is a box on the create form so one tap makes the account and joins the band; forgot-password buttons sit behind Trouble signing in; returning people go straight to Sign in; numbered install steps fixed | none | Built, not yet on the site; tested in a simulated browser and in headless Chromium at four screen sizes, not on a real phone |
| Easier sign-up and invites | Join box on the "No bands yet" card; invite links ending `#join-CODE` that add the person after sign-up or sign-in; Copy invite link and Copy code only buttons; email typo check; show password; name required; clearer sign-in message; Enter key signs in and an unknown email is asked for a name; Share invite and Email invite buttons (they open your share sheet or mail app, the app sends no email itself) | none | Built, not yet on the site; tested only with a stand-in database |
| iPhone install help | An Install card on the first screen (iPhone: Share, Add to Home Screen, with a Copy link button for people stuck in WhatsApp's browser; Android: Install app button); Not now, and a menu button to bring it back; the invite code is shown for retyping in the installed app | none | Built, not yet on the site; tested only in a simulated browser |
| App at the site root | The app is served from `app/`, so https://timlawless.github.io/setlists/ opens it; the old `/setlist-pwa-v2/` address redirects | none | Built, not yet on the site |
| Song structure | An optional free-text Song structure box (for example `V C V C M8 V C Outro`) in the song details editor; no list of sections and no checking; viewers see it only when it has text; saved, synced offline and recorded in the history like any other song field; not in the song list, the Create a new song box or gig mode | v10 | Prepared, awaiting review; not yet built into the site; nothing tested |
| Lyrics link suggestions | A Find lyrics link button under the Lyrics link box (and an offer after a key and BPM match is used when the box is empty): a ranked Genius song page when one is found, plus search links for Genius, Ultimate Guitar and Google; Open to check, Use fills the box and saves it at once (after a prompt before replacing an existing link), Remove to clear it (then Save changes), a larger Open button beside a stored link; links only, never lyrics text | none (new Edge Function `find-lyrics-link`, secret `GENIUS_ACCESS_TOKEN`) | Prepared, awaiting review; tested in headless Chromium against stand-ins, not against live Genius or on a real phone |
| Compact details panel (desktop) | On a wide screen the right-hand song details panel is shorter so a lightly filled song fits without scrolling: Song structure on one line, Chords and Notes side by side and one line high until they hold text, smaller buttons on mouse-and-keyboard screens, and the reason for change, lyrics and YouTube links and sheet music and tab links under a closed More section. Phones and one-pane view are unchanged | none | Prepared, awaiting review; measured in headless Chromium at three desktop sizes, not on a real desktop |
| Simplify: no GetSongBPM link, no Root notes | The GetSongBPM link is removed from the page footer (Song Finder stays); the Root notes box is removed from the song details, the "Root:" line on song rows and the bass panel in gig mode; the database column and old values are kept | none | Prepared, awaiting review; nothing tested |
| Guitar or bass view, progression link finder | The chord/progression box has a Guitar chords / Bass line switch (guitar edits Chords; bass edits the Bass line, the old Root notes column brought back). The view is remembered per person and song. Find chords link / Find bass tab link offers targeted searches; Use stores the chosen URL separately from the text notes and adds an Open button, with a subtle Remove link control. Pasting a URL into the text box is also recognised and moved to the link field on save. Editing or replacing notes never removes the saved link. Gig mode keeps an Open button for the selected progression. SQL v17 adds chords_url and bassline_url, migrates legacy URLs out of the text fields, and updates the offline RPC to accept the new fields | v11 + v17 | Built and deployed; Tim confirmed v17 ran successfully on the live database on 27 November 2026. App changes still need device checks |
| Listen link consolidation and lookup | One provider-neutral Listen field reuses `youtube_url`, accepts YouTube, Spotify or Moises links, and offers Lookup choices for YouTube and Spotify. Specific results can be opened and selected to fill the field; Save changes remains explicit. Moises is manual paste only. Gig Mode is intentionally unchanged. SQL v18 removes the empty provider-specific columns and updates the offline RPC, including compatibility for older queued links | v18 | Implemented on `chatgpt-dev`; needs branch-preview testing, Edge Function deployment and live SQL migration before release. Live data check: 52 songs, six YouTube URLs, zero Spotify URLs and zero Moises URLs |
| Role-based gig mode, Backing singer role | In gig mode each instrument role puts its own fields first, in order: Singer: Lyrics, Key, Structure. Guitarist and Keyboards: Chords, Key, Structure, BPM. Bassist: Chords/bass line, Key, BPM. Drummer: BPM, Time, Structure, Notes. Backing singer (a new role, used with another role): adds the lyrics after the other fields. Several roles are merged (each field once, in the order of the roles list). Every other field that has something in it waits under a collapsed "More fields" bar; empty fields are not listed. The Guitar/Bass switch still works. Song rows give a backing singer the lyrics link | v13 | Tried by Tim and reported working (the views are busy and will be tidied later); the SQL was tested on in-memory Postgres in five situations and the page in a simulated browser, my own tests did not use real devices or the real database |
| Role-based Details view | In the song Details view the first rows are the same for everyone (Title, Artist, Artist version, Time signature, BPM, Key). After Key the fields follow the person's role, in the gig mode order, without Key, BPM and Time (they are in the grid already): Singer: Lyrics link, Structure. Guitarist and Keyboards: Chords, Structure. Bassist: Chords/bass line, Structure. Drummer: Structure, Notes. Backing singer: adds Lyrics after the other fields. Several roles are merged as in gig mode. Everything else follows in the usual order. On the wide right-hand panel, a lyrics link that comes first is shown in the order instead of under More, and Chords sit beside Notes only when they are next to each other | none | Built, not yet on the site; tested in a simulated browser (wide and narrow), not on real devices |
| Settings: Band settings one level up, editable own name | Band settings (band name, link ending, colour, logo, delete band) now has its own screen, opened from the menu (owners and admins only), instead of sitting inside Band members and access. Band members and access keeps the member list, invites, the band link copy and Leave. Everyone can change their own name, which bandmates see in the members list and in History: Edit name on your own row in Band members, or Your name in the Account section of the menu. You cannot edit anyone else's name | none | Built, not yet on the site; tested in a simulated browser, not on real devices or the real database |
| Settings: roles under Band members, Back buttons | "My roles in this band" moved out of the main menu into Band members and access (the member-management level). Band members and access and Band settings each have a Back button ("← Settings") next to Close, which returns to the general settings menu | none | Built, not yet on the site; tested in a simulated browser, not on real devices |
| Reason-only notes in History | A reason typed with no other change used to be dropped ("Nothing has changed"). It is now added to History as its own entry ("Note added", with the reason and who wrote it), so the reason can be recorded at any time. History is only added to, never rewritten. Owners, admins and editors can do it; it works offline and syncs later | v15 | Built, not yet on the site; the SQL was tested on in-memory Postgres (text and enum role columns) and the page in a simulated browser, not on real devices or the real database |
| Pinned Close and Save bar | In the song Details view, Close and Save changes are in a bar pinned to the top of the details, so they never need scrolling to. On a phone or in one pane the bar sticks just under the top bar while you scroll the details; in the two-pane layout it sticks to the top of the right-hand panel. Save moved out of the row of buttons below the fields (there is still only one Save). Close folds the row up and brings it back into view; in two panes it empties the right-hand panel ("Select a song to see its details") until you pick a song. A viewer gets Close only | none | Built, not yet on the site; tested in a simulated browser, not on real devices (how it sticks and looks while scrolling is unchecked) |

## The earlier plan: what happened to each step
| Earlier step | Outcome |
| --- | --- |
| 1. PWA test page | Done. Android passed. The iPhone browser click was silent with the ring/silent switch on, fixed by switching the audio to the playback channel with a looping silent element. iPhone home-screen test reported good. |
| 2. Decide PWA first or Expo first | Done: PWA first. |
| 3. Supabase schema and members-only rules | Done (SQL v1 to v7). Row-level security enforces membership and access level. Permission tests (97 checks for access levels, plus others) were run on a local copy of the database; they are not in the repository yet. |
| 4. Milestone 1: solo app on the device | Replaced. The app went straight to a Supabase-backed version with a saved local copy for offline reading; editing offline is now built on top. The `core/` library is not used by the web app yet. |
| 5. Sharing for testing | Done: sign-in, invite codes (typed, or by invite link), shared history. Sync is done by a queue in the app (see `architecture.md`), not by `core/`. |
| 6. Catalog lookup | Partly done: GetSongBPM through an Edge Function with a link back on the site (waiting for the API key), plus Song Finder as a backup that needs no key. Each match shows its source and a confidence level. MusicBrainz versions, merging two sources into one result and the cache table are not built. |
| 7. Polish | Partly done: wake lock on stage, "Auto" theme following the phone, stage view (gig mode). Flash safety rule and first-time warning built. iPhone install help built, not yet on the site. Not done: high-contrast mode. |

## In progress and waiting
1. **GetSongBPM API key.** The documentation confirms a key is required, and a visible link back (the footer link was removed while no key is in use; put it back before using a key). The lookup no
   longer depends on it: without a key, the function uses Song Finder. Song Finder is new, rate-limited per address and
   covers less-known songs unevenly, so test it from your side and keep the GetSongBPM application going.
2. **Email sending.** Password reset, sign-in codes and sign-up confirmation need a custom email service in Supabase
   (the built-in sender only reaches team members and allows about 2 emails an hour). Then paste in the three email
   templates and, last, switch Confirm email on.
3. **Install the v7 update** (SQL v7 and the new page) and test reset, sign-in codes and the logo.
4. **Install the offline editing and flash safety update** (one `index.html`, no SQL) and test it with the connection switched off.
5. **Install the sign-up, invite and install-help update** (one `index.html`, no SQL) and run checklist sections B5 and B6 before the first band starts.
6. **Song structure (awaiting review).** SQL v10 and the new `index.html` are prepared but not yet approved or installed.
   When approved: run SQL v10 in the Supabase SQL Editor first, then upload `app/index.html`, leave `config.js` alone, and
   test: edit a song's Song structure and save it, reload, see it come back, check the History line, check a viewer sees it
   only when filled in, and make one offline edit of it and watch it sync.
7. **Compact right-hand panel (awaiting review).** In `app/index.html` only, no SQL. Test on a real desktop and a laptop: a lightly filled song fits without scrolling, Chords and Notes grow as you type, More opens and stays open after Save, the reason for change still saves from inside More, and phones and one-pane view look as before.
8. **Lyrics link suggestions (awaiting review).** The secret `GENIUS_ACCESS_TOKEN` is already saved in Supabase. When approved: deploy the new Edge Function `find-lyrics-link` from `sql/find-lyrics-link.ts` (Verify JWT off, like `lookup-song`), then upload `app/index.html`. Test on real devices: Find lyrics link for a song you know, check the Genius page is the right song, Use then Save, try it on a song that already has a link (it must ask before replacing), Remove then Save, and try the search links. The Genius API terms have been read: no link back or credit is needed, so the footer stays as it is.
9. **Another lookup source (waiting).** Song Finder is the only source in use. A second source for songs Song Finder cannot find
   needs the current `lookup-song` code from `sql/` in the repository, which has not been reviewed yet.
10a. **Separate progression links (SQL v17 applied; page merged into `main`; real-device checks still to do).** `sql/schema_v17_progression_links.sql` was run successfully on the live Supabase database on 27 November 2026 and does not need running again. It adds `chords_url` and `bassline_url`, moves existing HTTP(S) URLs out of `chords` and `root_notes` without discarding typed notes, and updates the offline RPC's allowed fields. Then test: an old link still opens, Use adds/replaces the separate link without touching notes, Remove link clears only the link, manually pasting a URL into the text box moves it to the link field on Save, Gig Mode shows Open, and an offline edit to notes syncs without losing either field.
10b. **Guitar or bass view and progression links (reported working by Tim; real-device checks still to do).** SQL v11 (`sql/schema_v11_song_views.sql`) and the new `app/index.html`
    are built. When approved: run SQL v11 in the Supabase SQL Editor first, then upload `app/index.html`, leave `config.js`
    alone. Test on real devices: the switch in the right-hand panel and in the phone layout; a bassist defaults to Bass line and
    everyone else to Guitar chords; switch a song on one device and see it on another after reopening the band; Find link opens a
    right page for the song (try several real songs, including titles with brackets or "feat." in them); Use saves at once, and over written notes it asks first (Cancel keeps them and saves nothing); Save changes keeps both boxes;
    gig mode switch and panel; a stored link shows Open in gig mode. Until v11 is run the choice stays on the device.
11. **Spotify and Moises links (reported working by Tim; real-device checks still to do).** SQL v12 (`sql/schema_v12_listen_links.sql`) and the new `app/index.html` are built.
    When approved: run SQL v12 in the Supabase SQL Editor first, then upload `app/index.html`, leave `config.js` alone. Test on real
    devices: the two new boxes under the YouTube link; a pasted Spotify share link loses its tracking; a junk or javascript: entry is
    refused; a stored link of each kind shows a large Open button that opens in a new page; the Listen panel in gig mode shows the
    Moises version first, then YouTube, then Spotify, and only the links that exist; History shows the changes; a viewer sees the
    Open buttons but cannot edit.
12. **Role-based gig mode and Backing singer (reported working by Tim; real-device checks still to do).** SQL v13 (`sql/schema_v13_backing_singer_role.sql`) and the new `app/index.html`
    are built. When approved: run SQL v13 in the Supabase SQL Editor first (it only widens a role rule if one exists; the Notice
    lines in the result say which case applied), then upload `app/index.html`, leave `config.js` alone. Test on real devices, for each
    role and for two roles: the order of the fields in gig mode matches the table in this document; the Guitar/Bass switch works
    there; the More fields bar is closed at first, stays open once you open it, and lists only fields that have something in them;
    choosing Backing singer under Band members and access saves; a backing singer gets the lyrics after their other fields. Try it sideways on a music stand.
13. **Role-ordered Details view (awaiting review).** One new `app/index.html`, no SQL. Upload it and leave `config.js` alone. Test on real
    devices, wide panel and phone, for each role and for two roles: the first rows (Title to Key) are unchanged; after Key the fields
    follow the role order in this document; nothing is missing; Find chords link, the Guitar/Bass switch and Find lyrics link still
    work wherever they now sit; saving still saves every box. Tell me which fields should move next.
14. **Settings changes (awaiting review).** One new `app/index.html`, no SQL. Upload it and leave `config.js` alone. Test on real devices: the menu
    shows Band settings for an owner and an admin, not for an editor or a viewer; it opens its own screen with the band name, link
    ending, colour, logo and (owner only) Delete this band, and each still works; Band members and access no longer has them but
    still has the list, invites and Leave; Edit name appears only on your own row, saves a tidied name, refuses an empty or over-long
    one, and bandmates see the new name; the Account box in the menu does the same; a viewer can change their own name. If saving
    a name shows a permissions error, tell me: it would mean the profiles rule in SQL v1 has been changed.
15. **Roles under Band members, Back buttons and reason-only notes (awaiting review).** SQL v15 (`sql/schema_v15_song_note.sql`; v14 is the Codex branch's schema change) and the new
    `app/index.html`. When approved: run SQL v15 in the Supabase SQL Editor first, then upload `app/index.html`, leave `config.js` alone.
    Test on real devices: "My roles in this band" is gone from the menu and is in Band members and access, and choosing a role there
    saves; Band members and Band settings each have ← Settings, which returns to the menu, and Close still closes; change nothing in a
    song, type a reason, tap Save changes, then tap History: a "Note added" entry shows the reason and your name; a change plus a reason
    still shows the reason on the change; a viewer has no reason box. If a reason typed WITH a change still does not appear in History,
    run the three read-only queries I gave (the History trigger's code, songs.change_note and change_log.reason) and paste the results.
    Note: the Codex offline work (SQL v14 and the offline modules in `app/`) is now merged into `main`. The merge exposed that the queue module rejected the `note` item used for reason-only notes; this is fixed in commit `7e90b7d` (see backlog 38). Still to confirm: a reason-only note syncing from a real device against the live database.
16. **Pinned Close and Save bar (awaiting review).** One new `app/index.html`, no SQL. Upload it and leave `config.js` alone. Test on real devices:
    the bar with Close and Save changes sits at the top of the song details and stays in view while you scroll a long song, on a phone,
    on a tablet or laptop in two panes, and in one pane; it is not hidden behind the top bar; Save in the bar saves; Close folds the row
    up (phone, one pane) or empties the right-hand panel (two panes) and picking another song brings it back; a viewer sees Close only.

## Next up, in order
1. [x] **Flash safety.** Built: the full-screen flash is limited to three a second (every beat up to 180 BPM, beat 1
       only above that, and not at all if even that would be too fast), with a warning the first time Flash is switched
       on. Tested for every tempo and time signature. Still to do: upload it and try it on a device.
2. [ ] **Finish the sign-in setup** (item 2 above) and test it in the installed iPhone app.
3. [ ] **Test offline editing on real devices.** Airplane mode: edit a song, reorder, add and delete; reconnect; check
       the history, and create a deliberate conflict from a second account.
4. [x] **iPhone install guide in the app (built, not yet on the site).** There is no install button on iPhone; people must use Share, then Add to
       Home Screen, and it was hard to find during testing. Show a short guide with a picture.
5. [ ] **Tablet two-pane layout.** Setlist on the left, selected song on the right, from about 768 px wide.
       The earlier design asks for it; the web app is still one column.
6. [ ] **Google sign-in.** Needs a Google Cloud setup and a test in the installed iPhone app first.
7. [ ] **Catalog improvements.** MusicBrainz to list well-known versions, merging two sources into one confidence level,
       a cache table, and "Original" versus "Changed for your band" shown on each song.
8. [ ] **History restore.** A Restore button on a history entry, recorded as a new change.
9. [ ] **Housekeeping.** Keep the SQL files and the tests in the repository (`sql/` already exists), reuse `core/`
       where it fits (link cleaner, offline tests), and show an app version number in the menu.
       Also: apply `cleanLink` to every stored link, as `AGENTS.md` requires (first part done on 29 November 2026; see
       backlog 41 and 43).

## Phase 1 offline reliability
- [x] **Stage 1 – separate connectivity and access state.** Frontend state model tracks browser connectivity,
      Supabase reachability, cached-data availability and server-confirmed authentication independently. A restored
      session is checked with Supabase while online; cached access is retained during offline initialization and never
      treated as authorization. Queued edits and view preferences wait for confirmed authentication before sync.
      The 10-case reducer suite passed in the embedded Node test runner, and the app module passed a syntax parse. Real
      browsers/devices were unavailable in this environment.
- [ ] **Stage 2 – offline and sync experience.** Show clear offline and pending-sync status with local-data context;
      explain or disable actions that require Supabase while unavailable. Preserve offline-capable viewing and local
      metronome, flash and search-link generation. **Frontend; medium.**
- [ ] **Stage 3 – reconnection and recovery.** Report sync progress and refresh stale data safely when no edit is in
      progress. Retain the existing queue design; do not discard pending work on refresh or auth failure. **Frontend;
      medium.**
- [ ] **Device validation.** Test offline startup, loss/restoration, cached/uncached records, expired session and
      service-worker behavior on desktop browsers and real iOS/Android devices before marking the phase done.
      **Testing; medium.**

## Phase 2 offline data reliability
- [x] **Phase 2A.1 – IndexedDB queue foundation.** New offline operations are validated and written as individual records
  in IndexedDB before the app reports them saved locally. The app keeps the existing localStorage queue intact for
  compatibility; no legacy queue or cached-data migration is included. Tests use Node's built-in runner and an
  in-memory IndexedDB test double. Browser and real-device testing remains outstanding.
- [x] **Phase 2A.2 – Legacy queue migration and local recovery.** Import and verify legacy `q:<user>` operations and
  `qi:<user>` issues into IndexedDB, retain originals, quarantine malformed/divergent records, make migration repeatable,
  and pause sync with clear feedback when IndexedDB cannot be read. Automated coverage uses an in-memory IndexedDB test
  double; browser and device behavior remains unverified.
- [x] **Phase 2A.2 follow-up – order and ownership recovery.** Interleave legacy and durable operations using timestamps
      while preserving each source's order and known create dependencies; apply a deterministic legacy-first fallback for
      equal/missing timestamps and report it in Sync. Quarantine divergent duplicate payloads while verifying the chosen
      operation and retained copy. Validate IndexedDB ownership metadata before user filtering. Browser-native IndexedDB
      and device behavior remain unverified.
- [ ] **Phase 2A.3 – Reliable synchronization.** Implementation is merged into `main` (from `codex-dev`): FIFO durable queue,
      per-user cross-tab coordination, interrupted-operation recovery, capped retry backoff and the SQL v14
      idempotency RPC. Run `sql/schema_v14_offline_operation_idempotency.sql` after v12/v13 and before uploading the app, then run
      `test/offline-idempotency.sql` on a non-production Supabase project and test multi-tab/restart behavior in real
      browsers. The SQL integration test and live Supabase behavior have not yet been validated, so lost-acknowledgement
      protection is not yet accepted as complete.
- [ ] **Phase 2C – Cached application data.** Assess and implement a separate migration for cached bands, setlists,
  songs and links. This is not part of Phase 2A.1.

The earlier “Done (checklist passed)” entry describes the original offline-editing checklist, not complete verification
of offline reliability. Cached band data may remain visible on an unlocked device after server-side revocation until the
device reconnects; local cache is not an authorization signal.

## Later and ideas
Not committed. Move any of these up by saying so.
- Band logo on the app icon (the home-screen icon is fixed when the app is installed, so a per-band icon needs extra handling).
- Band links such as `#band-name`, once the web address is settled. Domain and hosting are undecided.
- High-contrast mode.
- Full lyrics text stored in the app, members only (the earlier prototype had a lyrics text box; the web app has a lyrics link only).
- Remember the last-used band across devices, as is done for setlists.
- Gig date and venue on setlists (the columns exist; nothing shows them yet).
- A printable or PDF setlist, and drag-and-drop reordering.
- Link cleaning on paste (unwrap Google redirect links, strip tracking), using the `cleanLink` rule from `core/`.
- Default label for a link (the site name) and adding a typed link on save.
- A setlist note shown large in gig mode.
- Song structure in the Create a new song box (gig mode now shows it, by role; it was left out of the first version on purpose).
- What a bass player sees in gig mode (chords, or root notes brought back). Resolved by the guitar or bass view: bassists see the Bass line (the root notes box, brought back) by default.
- Done: Save is now pinned in a bar at the top of the Details (with Close) instead of the bottom of the right-hand panel; see Pinned Close and Save bar.
- A separate progression link field beside the manual chords and bass line, so a link and written notes can both be kept (today a link goes into the same box and replaces notes only after you agree).
- Layout tweaks to the song details after the recent additions (Open button, progression switch, Use). Paused by Tim until all functionality is in place.
- Membership changes (promotions, removals) in the history.
- Single-use invite codes and cancelling an unused code.
- Pruning of removed songs and old history (open question).

## Backlog: changes you want to make
Add a row for each change. Source says who suggested it. Priority is Now, Next or Later. Status is Idea, Planned, Built or Done.

| # | Change | Source | Notes | Priority | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Flash limit and first-time warning | Earlier design | Found when comparing the old notes with the app. | Now | Built |
| 2 | Band logo on the app icon | You | Optional, can wait. | Later | Planned |
| 3 | Google sign-in | You | Test in the installed iPhone app. | Next | Planned |
| 4 | Backup source for key and BPM lookup | Claude | Song Finder, used when there is no GetSongBPM key or no match. | Now | Built |
| 5 | Full lyrics text instead of a link | You | Said it may be added later. | Later | Idea |
| 6 | iPhone install guide | Earlier design | You could not find the install option. Built as an Install card; needs a test on real phones. | Now | Built |
| 7 | Tablet two-pane layout | Earlier design | Setlist left, song right. | Next | Planned |
| 8 | History restore | Earlier design | Recorded as a new change. | Later | Planned |
| 9 | App version number in the menu | Claude | Helps spot stale copies. Built in Stage 3 chunk 2: change `APP_VERSION` in `app/index.html` with every upload. | Next | Built |
| 10 | Easier sign-up and invite for the first testers | You | Join box on the card, invite links, email typo check, Enter key, Share invite and Email invite buttons. Email stays off for the alpha. | Now | Built |
| 11 | App sends invite emails itself | You | Needs an email sending service, a verified sender address and an Edge Function. After the alpha. | Later | Planned |
| 12 | Simpler welcome screen for new testers (build A) | You | From watching testers: confused by which button, the boxes, the code step and installing. Build A covers the first three. | Now | Built |
| 13 | Install-first page on iPhone (build B) | You | A big step-by-step install screen before sign-up, with the Share icon drawn in and Continue in browser. Do after seeing build A with real people. | Next | Planned |
| 14 | UI cleanup 1: small phones | You | Compact song rows so more songs fit, 44 px tap targets, slimmer metronome bar, tidier top bar, full-screen dialogs. Needs a look on real phones. | Now | Built |
| 15 | UI cleanup 2: tablets and laptops | You | Use the width: setlist beside song details, larger text. The metronome stays in the full-width bar. Needs a look on a real tablet. | Now | Built |
| 16 | UI cleanup 3: gig mode and polish | You | Check gig mode at every size and sideways on a music stand. Tim finds the views busier after the recent additions (details panel and gig mode): tidy once all functionality is in place. Sideways (landscape) phones and short screens, and the Song Details tool button sizes, were done on 3 December 2026 (backlog 48); real-device testing and the wider tidy-up are still open. | Later | Partly built |
| 17 | Metronome beat dots and sound rescue | Tester feedback | Drummer asked for big Soundbrenner-style dots; one iPhone tester heard and saw nothing. Needs a test on real iPhones. | Now | Built |
| 18 | Login and sign-up, phase 1 | You | From testers: Enter did not sign in on phones, launch looked like a new login, sign-up looked too like sign-in. Built; needs a test on real phones. | Now | Built |
| 19 | Accept-invitation page (phase 2) | You | A link opens "Join the band" with email and new password and one Accept button. Needs SQL v9 (invite_preview) so the page can show the band name before sign-in. Needs a test on real phones. | Now | Built |
| 20 | Launch speed, step 2 (sw.js) | You | After phase 1 the app still waited for GitHub to send the page before drawing anything. Now it waits at most one second. Needs a test on a real phone and a slow connection. | Now | Built |
| 21 | One pane option, 50/50 split, standing invite code, email choices | You | You found the two panes messy on a desktop; Add song drifted over the details; the invite code expired and Share and Email invite were hidden; Email invite did nothing. Built; needs a look on a real desktop and a real email account. | Now | Built |
| 22 | Song structure | You | Optional free-text field on each song (for example `V C V C M8 V C Outro`), no dropdowns and no checking. Song details editor only for now: not in the Create a new song box, the song list or gig mode. Needs SQL v10 first. Prepared, awaiting review; nothing tested. | Now | Planned |
| 23 | Remove the GetSongBPM link and the Root notes box | You | Footer link removed (restore it if a GetSongBPM key is ever used). Root notes removed from the details editor, song rows and bass gig mode; column kept in the database for a later return. Prepared, awaiting review; nothing tested. | Now | Planned |
| 24 | Another key and BPM source for when Song Finder finds nothing | You | Needs the updated `lookup-song` file from `sql/` in the repo and a choice of source (free, no paid plan, terms checked). Edge Function redeploy, no SQL expected. | Next | Planned |
| 25 | Compact right-hand panel on desktop | You | Fit a lightly filled song without scrolling: one-line Chords and Notes that grow with their text, smaller buttons, rarely used parts under More. Wide-screen panel only. Prepared, awaiting review; needs a look on a real desktop and laptop. | Now | Planned |
| 26 | Automatically find a lyrics link | You | When a song is identified, offer a lyrics link to review: a specific Genius page when found, else search links. Manual replace and remove, never overwrite without asking, links only. New Edge Function and secret, no SQL. Prepared, awaiting review; not tested against live Genius. | Now | Planned |
| 27 | Guitar or bass view and progression link finder | You | Switch the chord/progression box between guitar chords and a bass line, remembered per person and song (bass is the default for bassists). A lookup like the lyrics one: it suggests chord or bass tab search pages, and Use puts the link in the box, asking before it overwrites notes. May become a separate link field beside manual notes. SQL v11. Tried by Tim and reported working; the layout is busy and will be tidied later. | Now | Done |
| 28 | Open button a little smaller | You | The larger Open button beside a stored link pushed other fields around, so it was reduced slightly (smaller text, padding and border; a little smaller touch target on phones). Tried by Tim and reported working; the layout is busy and will be tidied later. | Now | Done |
| 29 | Better progression suggestions | You | Suggested links often landed on pages without the song. Step 1 built: quoted title and artist, Google searches limited to Ultimate Guitar, Songsterr and Chordify, a YouTube lesson search for bass, brackets and "feat." dropped from the search, artist required. Step 2, a function that finds specific videos or pages, waits to see how step 1 does on real songs. | Now | Built (step 1) |
| 30 | Spotify and Moises links | You | Option to attach external listening links to a song: YouTube (already there), Spotify and a manual Moises link for a band's own or edited version. Stage 1 built: the boxes, safe link handling, Open buttons and a Listen panel in gig mode. SQL v12. Tried by Tim and reported working; the layout is busy and will be tidied later. | Now | Done |
| 31 | Find the most popular version's YouTube and Spotify link | You | Stage 2: a function (`find-listen-link`) that finds the link to the most popular version of the song, with Use saving at once and the overwrite question, always overridable by hand. Needs a YouTube Data API key and a Spotify client ID and secret as Supabase secrets. | Next | Planned |
| 32 | Role-based field views in gig mode | You | Re-order the fields in gig mode by instrument role (singer: lyrics, key, structure; guitarist and keyboards: chords, key, structure, BPM; bassist: chords or bass line, key, BPM; drummer: BPM, structure, notes), with a Backing singer role that adds lyrics. Fields not on a role's list sit under a collapsed More fields bar. Drummers keep the Time tile next to BPM. SQL v13. Tried by Tim and reported working; the layout is busy and will be tidied later. | Now | Done |
| 33 | Role-based field order in the Details view | You | First rows (Title to Key) stay the same for everyone; after Key the fields follow the role's gig mode order, then the rest in the usual order. Some of the order may change later, so it is kept as its own rule. Needs a test on real devices. | Now | Built |
| 34 | Settings: Band settings one level up, editable own name | You | Band settings out of Band members and access into their own screen from the menu; every person can change their own name. No SQL (people can already change their own profile). Needs a test on real devices. | Now | Built |
| 35 | Settings: roles under Band members, Back buttons | You | Role selection moved down to member management (Band members and access). Member management and Band settings get a Back to settings button as well as Close. Needs a test on real devices. | Now | Built |
| 36 | Reason can be added at any time (reason-only note) | You | The reason box dropped its text when nothing else had changed. A reason alone is now added to History as its own entry. SQL v15. Needs a test on real devices; also check that a reason with a change appears in History. | Now | Built |
| 37 | Close and Save always in view in the song details | You | A bar pinned to the top of the details (top right in the panel) with Close and Save, so neither needs scrolling to. No SQL. Needs a test on real devices. | Now | Built |
| 38 | Offline queue accepts reason-only notes | Claude | After the Codex offline modules were merged, the queue rejected the `note` item, so a reason typed alone was refused. `app/offline-queue.mjs` now accepts it, with 3 tests, and a stale duplicate test file was removed from the published `app/` folder. Commit `7e90b7d`, in `main`. Needs a test on a real device against the live database. | Now | Built |
| 39 | Add Song: Create a new song at the top | You | The Create a new song form was below the whole song list. It is now the first thing in the Add Song dialog, above the search box and the list. No SQL. Commit `b9b2025`, in `main`. Needs a look on real phones and tablets. | Now | Built |
| 40 | Tester guide and go-live checklist: instrument roles | Claude | The tester guide now says roles are chosen under Band members and access and describes what gig mode shows for each role. The go-live checklist has a new section B14 with role and gig mode checks for real devices. Docs only. | Now | Done |
| 41 | Link cleaning, first part | You | Links added under Sheet music, tabs and other links go through `cleanLink` when added (an unusable link is refused with a message). They use a stricter wrapper (`cleanWebLink`) that also refuses text with spaces and hosts with no dot. 11 Node tests added (`test/links.test.mjs`). Checked in headless Chromium with a stubbed database; not tested on a real phone. The lyrics link was deliberately left out (see 45). | Now | Built |
| 42 | Chords and bass-line field: review how the links are generated | You | Tim found issues with how the progression links in this field are generated, and asked for it to be left alone for now. The link-cleaning work deliberately did not touch it. The specific issues still need writing down. | Next | Idea |
| 43 | Link cleaning, remaining sites | Claude | After the Listen field and the UI cleanup on `chatgpt-dev` are merged, re-audit from `main`: the YouTube/Listen link on save and when shown, the Song Details link boxes, the "Your current link" lyrics item and the sheet music and tab list display. The lyrics link waits for backlog 45. Consider moving `cleanLink` into a tested module. | Next | Planned |
| 44 | Harden `cleanLink` itself | Claude | In a real browser `cleanLink` turned "not a link at all" into `https://not%20a%20link%20at%20all/` (Node's URL parser rejects it, so the Node tests missed it). The new link sites use a stricter wrapper, `cleanWebLink`; `cleanLink` and `core/src/links.ts` are unchanged. Fixing the shared function also changes the suggested, Spotify, Moises and chords/bass-line links, so it waits for the review in backlog 42. | Next | Planned |
| 45 | Lyrics field: accept pasted lyrics text | You | The Lyrics field is not only a link field. In future it should let singers paste their own lyrics (for example from Word documents) as well as, or instead of, linking to an external page. Today the box holds only a link, and it adds `https://` to anything typed, so plain text is not kept as text. Needs a design decision: a separate text field or one box that detects a link, who can see it (members only, as `docs/architecture.md` requires), and how it appears in gig mode. Link cleaning for the lyrics link waits for this. `AGENTS.md` allows lyrics text that members type or paste themselves; the app must never fetch, scrape or generate lyrics. | Later | Idea |
| 46 | Delete song: owner and admin only | You | Tim wants Delete song limited to owners and admins. Deferred and out of scope for the UI work. It is a permissions change: a song is soft-deleted by an update that editors are currently allowed to do, so enforcing it needs a database change (SQL v19, with tests that were actually run), the Delete button hidden in both Song Details and the Add Song library list, and the decision that editors can delete songs (and the access table in `docs/architecture.md`) updated. | Later | Idea |
| 47 | Move to another Setlist | You | Tim wants a Move to another Setlist option near the Song Details tool buttons. Not started. Open questions: move, or add to another setlist (a song can already be in several); where it lands in the target setlist; where the button goes. It could reuse the existing remove-from-setlist and add-to-setlist operations, so no SQL. Built as row 58 (Stage 3 chunk 5a). | Later | Built |
| 48 | UI Stage 1: landscape and short screens, tool button sizes | You | CSS only. On touch screens all four Song Details tool buttons are 44px. On short screens (under 500px tall, such as a phone held sideways) the sticky header and action bar are slimmer (pinned strip 122px to 100px) and gig mode is sized for the height, with the bottom clearance following the real metronome bar height. Checked in headless Chromium at phone, tablet and laptop sizes with the click running; not tested on real devices. See the UI Stage 1 section of `AI_HANDOFF.MD`. | Now | Built |
| 49 | UI Stage 2A: Song Details usability | You | Small CSS and row-count changes in `app/index.html`. Empty field headers (Chords, Bass line) no longer reserve the 44px touch height; the Guitar chords / Bass line switch and the Find button share one row on phones; Move up and Move down are secondary buttons so Save is the only filled button in the action bar; empty Chords and Notes boxes are shorter on phones and tablets. Song Details is about 114px shorter on a 390px phone and 63px shorter at 768px. Stage 2B (consistency) and 2C (responsive widths) not started. Needs a look on real devices. | Now | Built |
| 50 | UI Stage 2B: dialog title rows | You | Menu, Band members, Band settings, Add song and Sync dialogs now share one title row: the title takes the free space and Back and Close keep their own width (Close was 179px wide on a phone and the Band members title wrapped onto two lines). Markup and CSS only. The rest of the consistency audit found no other change worth making. Stage 2C (responsive widths) not started. Needs a look on real devices. | Now | Built |
| 51 | UI Stage 2C: details grid at in-between widths | You | The Title, Artist, Artist version, Time signature, BPM and Key boxes use one 3-column grid with a wider Title column (was 6 narrow columns from 761px and 3 equal columns in the two-pane panel). Title is 323px wide at 820px (was 121px). In the two-pane panel at 900px Title is 166px (was 129px) and Artist and Version are 111px (was 129px). Below 480px it stays 2 columns. The rest of the width audit (480 to 1100px) found no other change worth making. Needs a look on real devices. | Now | Built |
| 52 | Stage 3 chunk 1: first-time journey | You | A new member who has just joined (invite link or typed code) sees a one-time Welcome card: band name, access level, optional instrument tick boxes (saved to their own membership row, as under Band members) and a button per setlist; the first-created setlist is already open under it. Clearer wording when a band has no setlists (Viewer or Editor) and when a setlist has no songs. A failed load shows "Could not load your band" with Try again instead of "You are not in a band yet". No SQL, no change to sign-in, joining, membership or roles. New browser check `test/browser/onboarding-browser-check.py` (30 checks, stand-in database). Needs a real-phone check (go-live checklist B15). | Now | Built |
| 53 | Stage 3 chunk 2: feedback and small workflow fixes | You | Messages ("Roles saved", "Link copied", "Band renamed" and the rest) were drawn behind every open dialog and could not be seen; they now show above it. Messages added for creating a setlist or band and removing a song from a setlist. Create and add opens the new song's details so its chords and notes can be filled in at once. The song library says why it is empty and points to the create form. The Menu shows an app version line (backlog 9). No SQL. New browser check `test/browser/usability-browser-check.py` (30 checks). Needs a real-phone check (go-live checklist B16). | Now | Built |
| 54 | Stage 3 chunk 3: Gig Mode reach and next-song cue | You | In Gig Mode the next-song line and Previous / Click / Next are pinned just above the metronome bar, anchored at the bottom edge so they are in the same place for every song, instead of at the end of the page where a long chart pushed them off screen. On screens 600px tall or less (phones sideways, small windows) only the three buttons are pinned and the line scrolls with the page. The line now names what changes in the next song: tempo ("5 faster"), key change and time change, only when both songs have a value. Client-only. New browser check `test/browser/gig-browser-check.py` (235 checks). Needs real-phone checks, especially iOS Safari (go-live checklist B17). | Now | Built |
| 55 | Stage 3 chunk 3 follow-up: no page scroll behind Gig Mode | You | Found on a desktop after chunk 3: a second, useless vertical scroll bar showed beside the chart's own, because the page behind Gig Mode was still scrollable. The page is now locked while Gig Mode is open (`html.gigopen`) and the chart no longer chains scrolling into it (`overscroll-behavior: contain`). Needs a look on a desktop and a phone (go-live checklist B17). | Now | Built |
| 56 | Stage 3 chunk 4: dialogs, Find key and BPM, Click label | You | Dialog title rows (Close, Back) now stay in view while a dialog scrolls, at every width and with nothing showing above them. Find key and BPM moved beside the Key field in Song Details (Time signature, BPM, Key and the button share a row) and was added beside Key in **+ Add song**, where it fills BPM and Key before the song is created. The metronome bar button now reads Click and Stop, like the song and Gig Mode buttons. No SQL or Edge Function change. Needs a look on real phones (go-live checklist B18). | Now | Built |
| 57 | Stage 3 chunk 4b: Add Song results below Create and add | You | In **+ Add song**, the matches from Find key and BPM now appear below the Create and add button, so a long list can no longer push the button down the dialog. Two lines moved; no SQL or function change. Needs a look on real phones (go-live checklist B18). | Now | Built |
| 58 | Stage 3 chunk 5a (package 1): Move a song to another setlist | You | A **Move to another setlist** button in Song Details (editors and above). Pick the setlist in a small panel and tap Move song: the song is added to the end of the chosen setlist and removed from this one only; other setlists that contain it are untouched, and a song already in the destination is not moved. Uses the existing add and remove operations, so it works offline and needs no SQL (the destination's saved copy is also updated so it shows the song offline). Closes the idea logged as row 47. Needs a look on real phones (go-live checklist B19). | Now | Built |
| 59 | Stage 3 chunk 5b (package 2): Confirmation when links are saved | You | Saving a link in Song Details (lyrics, Listen, guitar chords, bass line) now says which link was saved or removed, for example "Lyrics link saved." or "Listen link removed.", and only after the change is safely saved on the device (offline it says it will sync). The extra links list says "Link added: …" and "Link removed.". A link that cannot be used or saved says "Not saved: …" in red instead. The message now sits just above the metronome bar, even while the click runs (it used to be covered). No SQL or function change. Needs a look on real phones (go-live checklist B20). | Now | Built |
| 60 | Stage 3 chunk 5c (package 3): A song with no BPM says so | You | If a song has no BPM saved, the click still starts at 120, but the metronome bar now says "No BPM saved · using 120" (the number follows the BPM box if you change it) and a message explains how to fix it. Songs with a BPM look as before. Nothing is saved to the song. Other ideas (a default per band or setlist, remembering your last tempo) were not built. No SQL or function change. Needs a look on real phones (go-live checklist B21). | Now | Built |
| 61 | Stage 3 chunk 5d (package 4): Member emails on Band members | You | Every member of a band sees every member's email address under their name on Band members and access. The addresses come from a new database function (SQL v19) that only answers for bands you belong to; they are not saved on the device, so they show while online. Until v19 is run the screen simply shows no emails. Needs SQL v19 first, then a look on a real phone (go-live checklist B22). | Now | Built |
| 62 | Stage 3 chunk 5e (package 5, part 1): Search links typed like a person searches | You | The search links under Find chords link and Find bass tab link no longer put the title and artist in quotation marks, and the plain Google search comes first, the way you search by hand (for example `Runnin' down a dream, Tom Petty bass tab`). The same four links per view as before; YouTube lessons and a search-API source are not part of this stage. No SQL or function change. Needs a look on real phones (go-live checklist B23). The direct Songsterr matching problems found in the review (spelling, popularity, wrong track) are the next part. | Now | Built |
| 63 | Stage 3 chunk 5f (package 5, part 2): Direct Songsterr tab pages for guitar and bass | You | Find chords link and Find bass tab link now offer the actual Songsterr tab page, with Open and Use like the lyrics finder: for bass the page that opens on the bass track (for example `tom-petty-runnin-down-a-dream-bass-tab-s81318`), for guitar the guitar page, chosen by the Guitar chords / Bass line toggle you had selected. Titles spelled differently (Runnin' or Running, "&" or "and") now match; the most viewed tab comes first; live, cover and near-empty uploads are left out; the row shows the track (for example Mike Campbell, Lead Guitar). The search links stay underneath. Needs the `find-progression-link` function redeployed in Supabase (no SQL). Needs trying on real songs (go-live checklist B24). Later, separate features: YouTube lesson results, a web-search source for direct Ultimate Guitar pages. | Now | Built |
| 64 | (add your next change here) |  |  |  |  |

## Decisions since the earlier plan
- **Songs belong to the band, not to a setlist.** A change to a song applies in every setlist. Per-setlist overrides
  were built and then removed at your request; their database columns remain but are unused.
- **Access levels replace admin and member:** owner, admin, editor, viewer. New people join as editors, or viewers if
  the invite says so. Editors can delete songs and setlists (kept in the history). Only the owner can delete the band
  or hand it on.
- **Instrument roles are separate from access levels** and are stored per band.
- **Band colour is a band setting** set by owners and admins. Light or dark mode stays personal.
- **Two people changing the same field offline is shown to the person syncing, who picks Use mine or Keep theirs.** The
  earlier design said the later change wins. This is different on purpose, so a change is never overwritten without
  anyone seeing it. If you prefer the earlier rule, it is a small change.
- **Emails carry codes, not links.** Links open in Safari rather than the installed iPhone app.
- **Lyrics stay a link for now.**
- **Song structure is free text, in the song details only for now.** No sections to pick, no checking of the notation.
- **Lyrics links are suggested, never fetched.** The app and the function only handle links; nothing downloads a lyrics page or copies lyrics, and the person always reviews a link before it is saved.
- **Root notes are hidden, not deleted.** The box is gone from the app; the database column and its values stay so it can return. Update: it has since returned as the Bass line (see below).
- **The Bass line is the old Root notes column.** No new column was needed. Guitar edits Chords, bass edits the Bass line, both saved and recorded in the history like any other field.
- **The guitar or bass view is remembered per person and song, on the account.** One small table (SQL v11), readable and changeable only by that person. A copy is kept on the device, so it works offline and before v11 is run.
- **Progression links are suggested, never fetched.** Find chords link and Find bass tab link only list search pages that open in a new page; Use puts the link in the box after asking before it replaces written notes. Nothing downloads chords, bass lines or lyrics.
- **Spotify and Moises links are two new song columns, shared by the whole band.** The YouTube box stays as it was. Moises is manual only: the app cannot look inside a band's Moises library. The automatic find of the most popular YouTube and Spotify link is the planned next step, and a manual entry always wins.
- **Gig mode shows each role's priority fields first and keeps everything else one tap away.** Fields not on a role's list are collapsed under More fields, not hidden, so nothing is lost on stage. Backing singer is a role that is used with another role, and it adds the lyrics after the other fields. The Details view follows the same role order after the Title to Key grid, with the rest in the usual order.
- **Band settings are separate from the members list, and you own your name.** Band settings is its own screen for owners and admins; the members list keeps people and invites. A person can change only their own name (a profile-level name shared by all their bands); owners and admins cannot rename other people.
- **A reason can be recorded at any time, as its own History entry.** History is only added to, so a reason with no other change becomes a new "Note added" line rather than editing an old entry. Roles are chosen at member-management level, and every second-level screen has a Back button to the general settings.
- **Close and Save are pinned to the top of the song details.** Save moved out of the button row into the bar. In two panes Close empties the right-hand panel rather than refusing to close, so the panel can be cleared.
- **Declined for now:** tap tempo, a Deezer-based tempo backup, bulk song import.

## Notes for whoever picks this up
- Run `cd core && npm install && npm test` before and after changes to `core/`. Keep `core/` free of platform code.
- For any change that includes SQL: run the SQL first, then upload the new `index.html` to `app/`
  and leave `config.js` alone. Open the app in a private window to avoid a stale copy.
- Lyrics: never ship or fetch lyrics. See "Lyrics and links" in `architecture.md`.
- Source accuracy for tempo and key varies. Show a confidence level and let the band's own values win.
- Open questions are listed at the bottom of `architecture.md`.
- Changes from this assistant go to the `claude-dev` branch and are merged into `main`. Other people and Codex work on other areas, and a deployment update now gives the branches separate live addresses, so always start from the current repository files, not an older upload.
