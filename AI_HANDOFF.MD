# Development handoff

A status snapshot for whoever picks this work up next (a person or an AI). Last updated: November 2026, after the deployed Songsterr progression lookup, manual-entry guidance and link-button spacing changes, the guitar or
bass view and progression searches, the Use-saves-at-once change, the Spotify and Moises links (SQL v12), role-based gig mode (SQL v13), the role-ordered Details view, the Settings changes, roles under Band members with Back buttons, reason-only notes (SQL v15), the v16 keep-alive check, and Stage 3 chunk 4 (December 2026).
Read `AGENTS.md` for the rules, `docs/architecture.md` for the design and `docs/roadmap.md` for the plan.
This file is updated with every set of files, together with the roadmap, the architecture notes and the commit message.
If it disagrees with the repository, the repository wins: correct this file.

## Note on the earlier version of this file
The earlier handoff described a React, Vite and Tailwind prototype, a `changes` table with patch and inverse columns,
Supabase realtime channels, and a refactor of `SetlistManager.tsx`. None of that matches the live app, which is a
single `index.html` in plain JavaScript, with history written by a database trigger and no realtime subscription. Those
parts were removed. If files like `useLiveSync.ts` or `SetlistManager.tsx` exist under `prototype/`, treat them as
experiments, not as the live app, and check with Tim before building on them.

## 0. Branches and delivery
- Work is split across `chatgpt-dev`, `claude-dev` and `codex-dev`; production is `main`. Each assistant's changes are made
  on its own branch and merged into `main` by pull request only when Tim asks. On 29 November 2026 `chatgpt-dev` was brought up to date with `main` (at `86f7043`) by merge commit `8001acc`; the merge contained documentation-only changes. Bring the
  working branch up to date with `main` before starting new work. Branch previews use their own GitHub Pages paths.
- Always start from the current repository files, never from an older upload or a copy kept in a chat project: those copies
  have been stale before (`index.html` and the docs). If the current file is not available, ask for it.
- Files are stored in the repository with LF line endings (checked on 27 November 2026 for `app/index.html`, the docs and
  the offline modules); on Windows, Git may show CRLF in a working copy. Keep each file's existing line endings when editing
  and check the diff shows only the intended lines.
- Tim uploads files through GitHub's web interface and runs SQL in the Supabase SQL Editor.

## 1. What exists
- **Live app:** `app/` (`index.html`, `config.js`, `sw.js`, manifest, icons), served by GitHub Pages at
  https://timlawless.github.io/setlists/
- **Backend:** one Supabase project. Postgres with row-level security, Auth, and three Edge Functions: `lookup-song` (tempo and
  key, GetSongBPM key optional, Song Finder as the backup), `find-lyrics-link` (suggests a Genius page, secret
  `GENIUS_ACCESS_TOKEN`) and `find-progression-link` (Songsterr tab lookup). All have Verify JWT off and check the caller themselves.
- **Database files:** historical v3-v8 and `check_schema.sql` are missing. v12 adds Spotify/Moises links, v13 adds the `backing` role, v14 adds offline operation receipts, v15 adds `add_song_note`, v16 adds the harmless keep-alive check, and v17 separates progression links from text notes and updates the offline RPC. v17 was run successfully against Supabase on 27 November 2026; all branches share that database. The v14/v17 RPC depends on v15's `add_song_note`. See `docs/architecture.md`.
- **`core/`:** a tested TypeScript library from the earlier plan. The web app does not use it yet.
- **`prototype/`:** a UI prototype with sample data. A reference only.

## 2. Features built
Sign-in (email and password, emailed codes, reset), a two-choice welcome screen, invite links and an accept-invitation page,
standing invite codes, bands with owner, admin, editor and viewer levels, band links (`#ending`), members screen, transfer of
ownership, instrument roles, gig mode, songs with all fields and links, Song structure (free text), setlist screen with
reordering, song library with search, setlist rename, duplicate and delete, owner-only band delete, change history with
reasons, key and BPM lookup (Song Finder, GetSongBPM when a key exists), lyrics link suggestions, band colour and logo,
metronome with iOS audio fix, beat dots and limited flash, offline reading, offline editing with sync, install help for
iPhone and Android, small-phone layout, two-pane or one-pane layout on wide screens with a compact right-hand panel.
- **Guitar or bass view (SQL v11):** the progression box has a Guitar chords / Bass line switch. Guitar edits `songs.chords`;
  bass edits `songs.root_notes` (the old Root notes column, brought back as the Bass line). The view is remembered per person
  and song (default bass for bassists, guitar for everyone else; anyone can switch on any song), stored in `song_views` with a
  copy on the device. Gig mode has the same switch for guitarists, keyboards and bassists.
- **Progression link finder:** Find chords link / Find bass tab link calls the deployed `find-progression-link` Edge Function, which searches Songsterr and returns direct tab pages when it finds a close title/artist and instrument match. If no suitable Songsterr match is found, the app offers search links instead; these are deliberately search results, not direct tab links. The artist must be filled in first. The Chords and Bass line fields now show guidance to enter notes manually or paste a link when Find does not locate the desired version. Use stores a selected direct URL separately from editable progression text, with Open and Remove link controls. Replacing an existing saved link asks first; using a suggestion never overwrites typed notes. Pasting a URL into the text box is also recognised and moved to the separate link field on Save. Gig mode shows Open for the selected progression.
- **SQL v17 progression-link separation:** adds `songs.chords_url` and `songs.bassline_url`, migrates existing HTTP(S) URLs out of `chords` and `root_notes` while preserving actual notes, and extends the offline RPC's accepted song fields. Tim ran the corrected `sql/schema_v17_progression_links.sql` successfully in Supabase on 27 November 2026. No need to rerun it.
- **Listen link (SQL v18, pending; do not apply yet):** Song Details uses one generic `Listen` field backed by `songs.youtube_url`; it accepts YouTube, Spotify or Moises URLs. The current `chatgpt-dev` UI offers **YouTube lookup** as the primary action; after results it shows “Don't like any of these versions? Try Spotify instead”, linking to Spotify's public web search for the same artist and title. This avoids the failing Spotify public token/API endpoint and does not require Premium. YouTube results fill the field when Use is tapped; the user still presses Save changes. Moises is manual paste only. SQL v18 drops the empty `spotify_url` and `moises_url` columns and updates `apply_offline_operation`, including compatibility for legacy queued provider-specific URLs. The live read-only check found 52 songs, six YouTube links, zero Spotify links and zero Moises links. **Do not apply v18 yet:** review/test the app and deploy the matching `find-listen-link` function before applying the migration. Gig Mode is intentionally unchanged.
  large Open button beside a stored link. Spotify and Moises entries go through `cleanLink` (Spotify's `si` tracking dropped); a bad
  entry is refused. Moises is pasted by hand (the app cannot see a Moises library). Gig mode has a Listen panel: Moises version,
  YouTube, Spotify, only the ones that exist.
- **Role-based gig mode (SQL v13):** each role puts its own fields first. Singer: Lyrics, Key, Structure. Guitarist and Keyboards: Chords,
  Key, Structure, BPM. Bassist: Chords (bass line by default), Key, BPM. Drummer: BPM, Time, Structure, Notes. Backing singer (new role,
  `backing`, used with another role) adds the lyrics after the other fields. Roles merge in the order of the roles list. Other fields
  that have something in them wait under a collapsed More fields bar.
- **Role-ordered Details view:** the first rows (Title to Key) are the same for everyone. After Key the lyrics link, progression,
  structure and notes follow the role order from gig mode (without Key, BPM and Time, which are in the grid), then the rest in the
  usual order. `detailOrder(roles)` holds the rule so it can change later. No SQL.
- **Settings:** Band settings (name, link ending, colour, logo, delete band) has its own screen opened from the menu, for owners and
  admins; Band members and access keeps the list, invites and Leave. Every person can change their own name (Edit name on their row, or
  Your name in the Account section); it is written to their own `profiles` row, so no SQL was needed. My roles in this band is now under Band members and access, and Band members and Band settings each have a Back button to the menu.
- **Pinned Close and Save bar:** the song Details start with a sticky bar holding Close and Save changes (one Save only). Close folds the
  row (phone, one pane) or empties the right-hand panel (two panes). Look up, History, Remove and Delete stay below the fields.
- **Reason-only notes (SQL v15):** a reason typed with no other change is sent as a `note` item through the offline queue to
  `add_song_note(song, note)`, which adds a new History entry ("Note added") without touching the song or rewriting history.
- **Queue support for reason-only notes (fixed 26 November 2026, commit `7e90b7d`):** after the Codex offline modules were
  merged, `app/offline-queue.mjs` accepted only its own item types, so a `note` item was rejected. It now accepts `note` (a
  song id and non-empty text are required), with three tests in `test/offline-queue.test.mjs`. A stale duplicate of that test
  file in the published `app/` folder (`app/offline-queue.test.mjs`) was removed in the same commit. SQL v17, which is applied
  on the live database, redefines `apply_offline_operation` and keeps its `note` branch. Not tested: a reason-only note synced
  against the live database from a real device.
- **Add Song dialog:** Create a new song is the first thing in the dialog, above the search box and the song list (commit
  `b9b2025`, merged in PR #20). Nothing else in the dialog changed. Not tested on real devices.
- **Link cleaning, first part (29 November 2026):** links added under Sheet music, tabs and other links are now cleaned when they are added, and an unusable one is refused with "That does not look like a valid web link." (an empty box still says "Add a link first"). It uses `cleanWebLink`, a small stricter wrapper around `cleanLink` that also refuses text containing spaces and addresses with no dot in the host, because headless Chromium turned "not a link at all" into `https://not%20a%20link%20at%20all/` through `cleanLink` itself (Node's URL parser rejects it, so Node tests alone missed it). `cleanLink` and `core/src/links.ts` have the same weakness and were not changed (backlog 44), so the existing suggested, Spotify, Moises and chords/bass-line links still use it as before. 11 Node tests in `test/links.test.mjs` run the page's own functions, and `test/browser/links-browser-check.py` (Playwright; setup is in its header) runs the real page in headless Chromium with a stubbed database: 7 of 7 checks pass, and it fails on the page without this change. Deliberately NOT changed: the Lyrics field (Tim: it is not only a link field and should later accept pasted lyrics text, backlog 45), the YouTube link on save and the Song Details link boxes, the "Your current link" lyrics item and the sheet music and tab list display (waiting for the unmerged `chatgpt-dev` UI and Listen work, backlog 43), and the chords and bass-line field (left alone on Tim's instruction until its link generation is reviewed, backlog 42). Checked in headless Chromium with the real page and a stubbed Supabase; not tested on a real phone or against the live database. An earlier version of this change also cleaned and refused the lyrics link and was withdrawn for the reason above; it never reached `app/index.html` on `main`, although docs commit `ad5cc04` described it.
- The GetSongBPM link was removed from the footer while no key is in use.

## 3. State of the work
`docs/roadmap.md`, "In progress and waiting", is the authoritative list of what is installed and what is awaiting review.
- **Tried by Tim and reported working:** the iPhone install test, and the recent sets: SQL v11 to v13 (guitar or bass view, Spotify and Moises links, role-based gig mode with the Backing singer role), Use saving at once, and the Open button. Tim says it all works, but the views have become busy and need tidying later.
- **Delivered, not yet confirmed on real devices:**
  the compact right-hand panel, Song structure (SQL v10), lyrics link suggestions (needs the `find-lyrics-link` function
  deployed and `GENIUS_ACCESS_TOKEN` saved), the compact right-hand panel and the earlier items listed in the roadmap
  (offline editing, flash limit, sign-in and invite changes, launch speed, install help).
- **Layout refinement (merged into `main`):** artist names now wrap in setlist cards; editor field/progression/button spacing is tighter on desktop single-pane and the dual-pane left list, with a further compact mobile override. Gig Mode spacing and metronome scroll clearance were mobile-scoped (screens under 700px wide); short screens such as a landscape phone are now covered too (see the UI Stage 1 section at the end). The song Details `More` section now works in both single-pane and split-pane layouts; role-prioritised fields stay visible, while less-used lyrics/listening fields, other links and the change reason remain available under `More`. The open state is retained when the view redraws. Details Open and Remove link controls now share a compact 26px height and consistent vertical alignment, including the progression fields; this CSS-only adjustment (commit 57555f4) was accepted as sufficient and is not to be reopened. An initial textarea-height tweak was too subtle to count as a confirmed improvement. Real-device review (Flip 7, S24, desktop single- and dual-pane) is still outstanding. Headless Chromium measurements and screenshots were taken on 1 to 3 December 2026 (see the UI Stage 1 section); nothing has been tested on a real device.
- **Delivered, awaiting review:** the role-ordered Details view, the Settings changes (Band settings screen, editable own name), roles under Band members with Back buttons, and reason-only notes (SQL v15: run it first). The Details view and Settings changes are one `index.html`, no SQL. Also the pinned Close and Save bar (one `index.html`, no SQL).
- **Not yet reported on:** the tighter progression searches (roadmap backlog 29). Whether they reach the right song is still unknown.
- **Waiting:** the email service for reset and sign-in codes (SQL v7 needs it), the GetSongBPM API key, and a second lookup
  source for songs Song Finder cannot find.
- **Not built:** Google sign-in, history restore, MusicBrainz and merging lookup sources, full lyrics text, per-band app icon,
  high-contrast mode, `cleanLink` on every stored link (done for suggested, progression, Spotify, Moises and added links; the lyrics link, the YouTube link and the display sites are backlog 43 and 45), automatic finding of the most popular YouTube and Spotify link.

## 4. Next tasks, in order
1. Test the latest changes on real devices: the guitar or bass switch and Use in the right-hand panel and the phone layout,
   the overwrite question, the Open button size, gig mode, and the compact panel on a real desktop.
2. Help Tim finish the email setup and test reset and sign-in codes in the installed iPhone app.
3. Test offline editing on real devices (airplane mode, then a deliberate conflict from a second account).
4. Finish applying `cleanLink` to every stored link (a gap against `AGENTS.md`). The first part is done (see section 2); the rest waits for ChatGPT's Listen field and UI cleanup to merge, then needs a fresh audit from `main` (roadmap backlog 43). Leave the chords and bass-line field alone until backlog 42 has been reviewed, and leave the Lyrics field alone until backlog 45 has settled what it holds.
5. Restore the missing v3-v8 migration files and `check_schema.sql`, and put the earlier permission tests in the repository. The v11 tests were run on an in-memory Postgres and are not stored yet. The offline queue/state tests are stored; live SQL integration still needs a non-production Supabase run.
6. Improve progression lookup coverage if useful. Real-song testing confirms the deployed Songsterr lookup works for some versions, but less well-known or alternate versions may fall back to search links. Manual progression entry and pasted links are the supported fallback; do not treat search links as direct tab pages.
7. Google sign-in and history restore.
8. Listen links stage 2: a `find-listen-link` function that finds the most popular YouTube video and Spotify track for a song, with Use saving at once and the overwrite question, always overridable by hand. It needs a YouTube Data API key and a Spotify client ID and secret as Supabase secrets.
9. Check role-based gig mode on a real phone and tablet (sideways on a music stand), with each role and with two roles, and tune the order if the band wants it different. Do the same for the role-ordered Details view. Also check that saving your own name works against the real database.
9b. Check the pinned Close and Save bar on real devices: that it sticks under the top bar on a phone (including iPhone), in one pane and in two panes, and does not clash with the metronome bar.
10. Confirm that a reason typed WITH a change shows in History on the real database (the History trigger may have lost the copy in a later SQL file), and investigate why one save writes two History rows for the same song a fraction of a second apart. The three read-only queries are in the roadmap, item 15.
11. Done (28 November 2026): `docs/tester-guide.md` now says roles are chosen under Band members and access ("My roles in this band") and describes what gig mode shows, and `docs/go-live-checklist.md` has a new section B14 with role and gig mode checks. The checklist never said roles were in the menu; it simply had no role checks. The B14 checks have not been run on a real device.
12. Tidy the published `app/` folder. `app/index.html.codex-before-auth-fix` is a backup copy of an older page, and everything
    in `app/` is public. `app/setlist-pwa-v2/index.html` is the redirect from the old address and should stay. Move or delete
    the backup only when Tim agrees.
13. Review how the chords and bass-line progression links are generated. Tim found issues with it and asked for that field to be left alone for now (roadmap backlog 42).
14. Decide how the Lyrics field takes pasted lyrics text (roadmap backlog 45). Tim: it is not only a link field, and singers should be able to paste in their own lyrics, for example from Word documents.
15. Real-device check of the UI Stage 1 changes (see the UI Stage 1 section at the end): a phone held sideways (gig mode and Song Details, with the click running), the Song Details tool buttons on a touch screen, and an unfolded Flip. Not done yet.

## 5. Things learned the hard way
- Use `@supabase/supabase-js@2` from the CDN. An older pinned version rejected the newer `sb_publishable_` keys and
  reported it as "invalid login credentials" or "failed to fetch".
- The Edge Functions need Verify JWT off and check the caller themselves with `getUser`.
- Row-level security makes a forbidden update succeed with zero rows, not an error. Check the row count.
- Run SQL before uploading the page that needs it, or the page cannot load the new columns. The guitar or bass view is the
  exception: until v11 is run the choice waits on the device and nothing breaks.
- Supabase's built-in email sender only reaches team members and allows about 2 emails an hour. Real users need SMTP.
- On iPhone, a link opens in Safari, not the installed app, so emails use codes. The click is muted by the silent
  switch unless the audio session is set to playback with a looping silent audio element. There is no install button;
  people must use Share, then Add to Home Screen.
- `supabase-js` can announce a sign-in again when the tab regains focus. Reloading on that event discards unsaved edits,
  so reload only when the user id changes.
- The page reloads from the server after a sync finishes, unless the person is typing in the song. An unsaved edit elsewhere
  in the panel can be lost on that reload. Use on a suggestion therefore clicks the normal Save, which saves everything typed.
- The database trigger that records history also fires for rows removed by a band delete. It skips them, and a second
  trigger removes the band's history. A test caught this; keep the test.
- Deleting a band cascades, so use a typed confirmation.
- GitHub Pages cannot route paths such as `/band-name`. Use a `#` link, or move the hosting.
- Chrome on a laptop had its own volume set to zero in the system mixer, which looked like an app bug.
- Reading a repo file in Python text mode turns CRLF into LF without warning. Open with `newline=''` (or in binary) so the file keeps its line endings.
- The History trigger ignores an update where only `songs.change_note` changed, so a reason alone is never logged by it. Use `add_song_note` (SQL v15) for that, and never rewrite earlier History entries.
- The offline code was changed on two branches (this one added the `note` queue item; Codex added SQL v14 and split the offline logic into modules). A merge on GitHub can silently keep one version of a changed function, and after the merge the queue module did reject `note` until it was fixed in `7e90b7d`. Both branches are now in `main`. After any future merge, read the queue, `runOp`, `flush` and the cached reads, run `node --test test/*.test.mjs`, and test offline editing again.
- Everything in `app/` is public.
- Testing available to the assistant: an in-memory Postgres (PGlite) with a stand-in for Supabase auth for SQL and row-level
  security, and a simulated browser (jsdom) with a stand-in database for page logic. There is no real browser, phone, tablet or
  Supabase project. In the stand-in, a saved edit comes back as a conflict, so read both the queue and the issues lists.

## 6. How to work with Tim
- Tim is an experienced IT professional and a teacher. He prefers step by step work and asks for outputs he can use
  straight away.
- Before starting a request, label it small, medium or large, and ask first if it is large. Ask one question at a time.
- Deliver complete replacement files and exact steps: SQL Editor first, then the upload, and what to leave alone
  (`config.js`). Files go to the `claude-dev` branch.
- With every set of files, give a detailed git-style commit message: a short summary line, then an extended description with the
  changes in each file and what was tested and not tested.
- With every set of files, update `docs/roadmap.md`, `docs/architecture.md` and this file, and check them against the repository.
  Tim will adjust the details of this workflow.
- When asking a question about the working document of requests, quote the exact lines it is about, with the lines around them.
- Say plainly what was tested and what was not. Never claim a device behaviour works without a real device.
- Offer a recommendation and a default, then ask one question at a time when something needs deciding.

## 7. Open decisions
Web address and hosting (GitHub Pages, or a new domain), same-field conflict rule (ask, current, or later change wins),

### Longer-term product questions
- Google and Apple sign-in.
- How to rank well-known song versions and define the "most popular" version for automatic YouTube and Spotify searches.
- Pruning removed songs and old history, and deciding how long to retain history on the device.
- Whether a progression link needs its own field alongside manual chords and bass lines, and how to improve progression suggestions so they identify the correct song.
- Whether other instrument roles also want the time signature displayed in gig mode.

## 8. Phase 1 offline audit (2026-11-19)
Status note (27 November 2026): the offline audit and the Phase 1 and Phase 2A work described in this section and the
sections after it were done on `codex-dev` and are now in `main`; `codex-dev` has no commits that `main` lacks. The text is
kept as the record of what was audited and built at the time, and the commit hashes refer to `codex-dev`. Statements that the
v14 migration is not applied to Supabase were true on 21 November 2026. SQL v17 also creates the offline receipts table
(`create table if not exists`) and redefines the idempotency RPC, and v17 was run successfully on 27 November 2026, so the
live database should now have those objects; whether v14 itself was run separately is not recorded. The integration test
`test/offline-idempotency.sql` has still not been run. Browser, device and live-Supabase behaviour is still unverified unless
a later line says otherwise.
Audited on `codex-dev` at `f37bf91` after fetching `origin/main`, `origin/claude-dev` and `origin/codex-dev`.
No application code or Supabase configuration was changed, and no device tests were run. The current implementation
and proposed next steps are documented in the Offline section of `docs/architecture.md` and in the Phase 1 entry in
`docs/roadmap.md`.

- The web app implements its own cache and queue in `app/index.html`; it does not use `core/src/offlineQueue.ts`.
  Previously opened band data, setlists, songs, library, links and members are cached in `localStorage`. There is no
  complete-band preload. The service worker keeps the app shell and CDN library available after a successful online
  installation, but does not cache Supabase requests.
- The current offline chip relies on `navigator.onLine`, so it can say online when Supabase cannot be reached; it is
  hidden when there is no local `user`. Reconnect attempts queue flush but do not guarantee refreshing cached reads
  when there was no queued change. Some management actions and all server lookups require connectivity.
- Startup has a provisional fast path: it reads a saved Supabase user id and draws cached data while auth initializes.
  This is not current server authentication. If initialization yields no session, the app can hide the cache. Offline
  access after a server revocation cannot be prevented until the device reconnects; do not describe cached access as
  authenticated or server-confirmed.
- The queue is persisted in `localStorage`, but storage write errors are swallowed and malformed queue JSON resets
  in-memory queue state. Conflicts have Use mine / Keep theirs; other failed queue items can be dismissed but have no
  retry action. Treat durable queue retention as unverified.
- Main and Claude docs are newer than this Codex handoff. Their current `app/index.html` also has lyrics/progression
  “Use” actions that save immediately; the Codex branch version audited here still requires the normal Save action.
  Do not import those unrelated UI changes as part of Phase 1 without separate scope approval.

### Phase 1 scope recorded by the audit
The audit proposed separate connectivity/authentication state, clear offline and pending-sync status, explanations for
server-only actions, cached viewing during offline auth initialization, and careful recovery after reconnect. Stage 1 was
subsequently approved and implemented below. Stage 2 and Stage 3 remain to be approved. Keep Supabase auth configuration,
SQL, database/Edge Functions, IndexedDB, queue redesign and new authentication mechanisms out of scope unless separately
authorized. Test on desktop browsers and actual iOS/Android devices before claiming PWA/offline behavior is verified.

### Stage 1 implementation status (2026-11-19)
Stage 1 is implemented on Codex `codex-dev` (not merged or deployed). `app/offline-state.mjs` contains the pure
four-state reducer; `app/index.html` records browser events, Supabase fetch outcomes, cache reads/scans and remote
`getUser()` confirmation. Auth remains unknown when an offline check cannot complete. Locally queued edits and view
preferences do not sync until the online identity check confirms the same user. The service worker precaches the new
module and uses cache version 2 so installed app copies can obtain it.

Reducer tests are in `test/offline-state.test.mjs`. The environment's shell has no `node` executable, but the 10-case
suite passed in the embedded Node test runner and the app module passed a syntax parse. No browser, Supabase project or
real device was available for integration tests.
Next task is Stage 2: a clear offline/pending-sync experience and explanatory behavior for actions requiring Supabase.

## Phase 2A.1 durable queue implementation (2026-11-20)
Implemented on `codex-dev` after fast-forwarding to `origin/codex-dev` at `1cc76c7`. The application now opens
`setlists-offline-queue` IndexedDB version 1, with `operations` and `metadata` stores. New operation batches are
validated and transactionally stored before entering the active sync queue. The existing localStorage queue and issue
keys are retained and still loaded; this stage does not migrate or delete their existing contents. New operations are
mirrored there when possible, and IndexedDB acknowledgement/resolution receipts prevent stale mirrored operations from
replaying after server completion or an explicit issue resolution. Cached app data remains in localStorage.

The UI reports saving, saved locally/waiting to sync, or a local persistence failure with a retry action. Failed
IndexedDB writes remain visible as unsaved drafts only in the open page; they are not sent, and closing the page loses
those drafts. Existing conflict detection and the Phase 1 authenticated-access gate remain in use. Service-worker cache
version 3 precaches the new queue module.

Automated tests use Node's built-in runner and an in-memory IndexedDB test double. Queue and Phase 1 state tests pass;
the inline app module and queue module pass syntax checks. `core`'s Vitest suite could not run because Vitest is not
installed, and dependencies were not installed. No browser, Supabase or real-device testing was performed. At the time,
legacy migration and sync acknowledgement recovery were follow-up work; migration is implemented in the Phase 2A.2
section below. Cached app-data migration remains Phase 2C.

## Phase 2A.2 migration and recovery implementation (2026-11-20)
Implemented on `codex-dev`, based on Phase 2A.1 commit `a5b83ffd5ce222b287ed593aabd78fca3de54cca`. IndexedDB is now
version 2, adding `issues` and `quarantine` stores. On queue load, the app reads the existing `q:<user id>` operation
array and `qi:<user id>` issue array, validates each record, and imports valid entries in source order. The source keys
are retained; `saveQ()` preserves their records and only appends unseen IDs. Acknowledgement/resolution receipts prevent
retained completed operations from being re-imported.

Migration uses transactional, repeatable writes and a `verifying` then `complete` metadata marker. Operations, issues and
quarantined malformed/divergent entries are reread before completion is recorded. A retry after an aborted migration
can safely resume from retained localStorage. IndexedDB wins for a same-ID payload mismatch; the localStorage copy is
quarantined and reported. Malformed records are quarantined, and operation/issue ID overlap is held as blocked so an
already rejected item is not resent.

If IndexedDB cannot open/read, migration verification fails, or stored queue data is malformed, the UI warns that saved
changes are inaccessible, exposes a queue-read retry, and blocks queue synchronization until recovery succeeds. The
Phase 1 authentication gate and existing song conflict handling remain in place. Service-worker cache version is 4.

Tests: Node's built-in runner passed the queue and Phase 1 suites (31 cases at implementation time). Coverage includes
valid operations/issues, duplicate/repeat migration, interrupted writes, malformed data, source-array retention,
IndexedDB precedence, account ID collisions, open/read failures and completion verification. The tests use the existing
in-memory IndexedDB test double; browser-native IndexedDB, multiple tabs, PWA/device restart and live Supabase behavior
were not tested. No dependencies were installed. Existing localStorage source records are retained and can grow over
time; quarantine has no record-editor UI. Lost Supabase responses can still cause duplicate submissions because
server-side idempotency is outside this phase. Phase 2C cache migration remains separate.

## Phase 2A.2 correction follow-up
The follow-up on `codex-dev` preserves source order within IndexedDB and legacy localStorage while interleaving by valid
timestamps. Equal or missing timestamps use a deterministic legacy-first fallback; known song, setlist-song and link
creation dependencies take precedence, and the Sync dialog reports fallback decisions. Divergent duplicate legacy IDs
retain the first FIFO occurrence only when there is no existing IndexedDB authority; later variants are stored and
verified in quarantine. Ownership metadata is validated before user filtering, so malformed ownership pauses queue load.
Tests cover interleaving, a cross-source dependency, missing timestamps, duplicate variants and malformed ownership.
Native IndexedDB and real-device behavior remain unverified. Phase 2A.3 follows in the implementation status below.

## Phase 2A.3 reliable synchronization implementation (2026-11-21)
Implemented on `codex-dev` after verifying the Phase 2A.2 correction commit and fetching `origin`. The durable queue
remains FIFO; startup and lock acquisition recover interrupted `inFlight` rows, and only one tab syncs per user at a
time using Web Locks, with a renewable expiring IndexedDB lease fallback. BroadcastChannel reports active sync and
queue changes between tabs. Retryable network, rate-limit and service failures use exponential backoff with jitter;
authentication failures pause for re-confirmation, while conflicts, permissions and validation failures stay visible.

Every operation type now uses `public.apply_offline_operation` from `sql/schema_v14_offline_operation_idempotency.sql`.
The invoker-security RPC applies changes through the caller's existing RLS and records user-scoped receipts in the
same transaction. Repeating the same operation ID and payload returns the prior outcome; a changed payload under the
same ID is rejected. Song edits retain field-level base/current conflict handling, including Spotify and Moises URL fields.
Run schema v14 after v12/v13 and before the updated
app is served; service-worker cache version is 5.

The queue and offline-state suites passed (41 tests) and the inline app module parsed. `test/offline-idempotency.sql`
provides a rollback-only Supabase integration check, but no PostgreSQL/Supabase runtime was available, so that test was
not run. The migration is not applied to the live Supabase project; do not treat server idempotency as validated or
deployed. Browser-native IndexedDB, multi-tab Web Locks, reconnect/crash recovery and real-device/PWA updates remain
untested. No dependencies were installed. Phase 2B has not started.

## v14 migration static-check correction (2026-11-21)
The empty song-edit field set is checked with `v_set = '{}'::jsonb` after validating that `v_set` is an object. The
unsupported `jsonb_object_length` call has been removed. `test/offline-idempotency-migration.test.mjs` statically checks
the object validation, empty-object comparison and absence of `jsonb_object_length`/`json_object_length`. The migration
was not applied to Supabase; the rollback-only integration test still requires a non-production Supabase project.

Google and Apple sign-in, how to rank "well known" song versions, pruning of removed songs and old history, how long
to keep history on the device, whether a progression link gets its own field beside the manual chords and bass line, and how to make the progression suggestions land on the right song, and what counts as the "most popular" version for the automatic YouTube and Spotify find, and whether other roles also want the Time signature in gig mode.


## UI library trial and responsive Details grid (2026-11-29)
The first Bootstrap 5.3.9 CSS-only trial made button styling slightly more even and Gig mode look a little better, but introduced inconsistent padding and font sizing. It also imposed unhelpful field sizing in Details; the setlist view showed no meaningful improvement. The global Bootstrap stylesheet has therefore been removed rather than patched around. The local Bootstrap asset and its service-worker precache entry are removed; the service-worker cache version is bumped to 9.

The six-field song metadata grid now uses six equal columns when the full-width Details panel has room, three columns in narrower layouts and in the two-pane desktop layout, and two columns on small phones. This deliberately avoids an unbalanced five-fields-plus-one layout. Details-panel buttons have a small shared Setlists-specific sizing rule; Gig mode and the setlist view retain their existing styling. This is a first scoped correction for preview and user review, not a commitment to a third-party UI framework. No browser/device visual test has been performed for this change.

## Song Details CSS consolidation (2026-11-29)
Removed the mobile-only Details overrides for label/input spacing, progression controls and button rows, plus the desktop split-pane-specific label, form-control, button and lookup-row styling. These were replaced with a shared `.detail-ui` ruleset so the list editor and split-pane editor use the same baseline. The global `.btns` flex behaviour is locally neutralised for Details lookup actions so they size to content instead of stretching. Touch devices retain a deliberate 44px target for progression Open/Remove controls. This is a CSS-only refactor on `chatgpt-dev`; visual review across single-pane, split-pane and phone layouts is still required. No automated browser/device visual test was run.

## UI Stage 1: landscape and short screens, tool button sizes (2026-12-03)
Finishes the remaining worthwhile part of the earlier UI experiment. It is CSS only: one block of 24 added lines at the end of the stylesheet in `app/index.html`. No JavaScript, markup, SQL, Supabase function or `cleanLink` change (everything outside the stylesheet is byte-identical to the committed file). The Open-button spacing fix in commit 57555f4 was accepted as sufficient and was not touched.

What changed:
- **Touch screens (`pointer:coarse`):** all four Song Details tool buttons (Look up key and BPM, History, Remove from setlist, Delete song) are 44px tall. Before, a 34px override beat the touch rule. The Details panel is about 20px taller on a phone and the buttons still wrap to two rows.
- **Short screens (`max-height:500px`), Song Details:** the sticky header and the sticky action bar stay pinned but take less height (header padding 3px, action bar padding 2px). Their buttons and selects keep the full touch size. In two-pane mode the pane offset and height follow the real header height (`--hdrH`) instead of the fixed 76px.
- **Short screens, gig mode:** smaller title, tiles, panels and buttons, sized by screen height. The bottom clearance now follows the real metronome bar height (`--barH`), which grows when the click is running. The drummer's large BPM tile is capped at 58px on screens under 700px wide, so it is no larger than before there.
- Portrait phones, tablets and laptops (1180x820 and 1366x768, two-pane and one-pane) are unchanged.

Measured in headless Chromium with a stubbed database and a fully populated sample song (not on real devices):
- **Pinned strip on Song Details (header + action bar), landscape:** 844x390 122px (31%) to 100px (26%); 740x360 34% to 28%; 667x375 33% to 27%; 932x430 two-pane 29% to 23%; 1006x412 30% to 25%.
- **Gig mode, first panel starts at (px from the top):** 844x390 guitarist 204 to 146 and drummer 622 to 383; 740x360 guitarist 260 to 146; 667x375 drummer 282 to 250. The drummer's BPM tile at 844x390 went from 390px tall to 226px.
- **Metronome clearance with the click running:** the last content is at least 15px clear of the bar at every landscape size tested (the bar is 102px to 139px tall, 139px under 700px wide). Before the change the clearance was 67px to 108px, but with a fixed padding that did not follow the bar.
- 104 portrait, tablet and laptop measurements are identical to the baseline apart from the tool button sizes; no horizontal overflow, clipped controls or page errors; 65 Node tests and the 7-check links browser check pass.

Decisions and trade-offs:
- Unsticking the header was tried and dropped. It gave the most room (the pinned strip fell to 15%) but scrolled the band and setlist pickers and the menu out of view. Keeping the header sticky and slimmer gives 26%. Further savings, if wanted: smaller action-bar buttons (about 23%, but below the 44px touch size) or unsticking (15%).
- An earlier draft also changed one line of JavaScript so that wide but short screens used one pane. It was dropped as outside the CSS-only scope, so two-pane mode on large landscape phones (900px wide or more) still works as before, with the slimmer strip.
- Observed, not changed: with the click running on a screen under 700px wide the bar is 139px (37% of a 375px screen): a title row, a beat-dot row and the controls. At 761px to 899px wide the six equal columns make Title and Artist narrow (a deliberate earlier choice). In the Add Song dialog the Delete column wobbles when long titles wrap.
- Deferred ideas from Tim: Delete song for owners and admins only (roadmap backlog 46) and a Move to another Setlist option (backlog 47). Neither is started.

Still outstanding: real-device testing (task 15 above). No test file was added for this change; the measurements came from the existing headless scripts and are not stored in the repository.

## UI Stage 2A: Song Details usability (2026-12-05)
First pass of Stage 2 (Song Details only). Consistency (2B) and intermediate-width layouts (2C) are not started and wait for review of this pass. Changes in `app/index.html` only: six CSS rules and three `rows` values. No SQL, Supabase function, `cleanLink`, JavaScript logic or Stage 1 rule changed.
- **Field headers:** `.fieldhead` no longer has a fixed minimum height; the 30px (44px on touch) height applies only when the header holds an Open button (`:has(.openbtn)`). Chords and Bass line headers had an empty 30 to 44px gap above their boxes.
- **Guitar chords / Bass line switch:** can shrink (`flex:1 1 180px`, `min-width:0`), buttons do not wrap their text, so the switch and the Find button share one row at 390px and wider. At 360px and 320px the Find button still wraps to its own row.
- **Action bar:** Move up and Move down are transparent with muted text (full ink colour when enabled); Save stays the only filled button. Sizes unchanged.
- **Empty boxes:** on phones and tablets (single-pane view) Chords and Bass line start at 3 rows (was 4) and Notes at 2 (was 3). The wide two-pane panel is unchanged.
Measured in headless Chromium with a stubbed database and a fully filled sample song, not on real devices: Song Details height 927 to 812px at 360px wide, 908 to 794px at 390px, 660 to 597px at 768px. No horizontal overflow from 320 to 1024px wide; light and dark checked at 390px; 65 Node tests and the 7-check links browser check pass.
Observed, not changed: the row header and the Title, Artist, Key and BPM boxes show the same information on phones (kept, the Title to Key rows are a settled decision); Delete song looks the same as the other tools (Tim said to leave it).

## UI Stage 2B: consistency (2026-12-05)
Audited the setlist list, gig mode and the Menu, Band members, Band settings, Add song and Sync dialogs at 390px and 768px, light and dark, against the Song Details work. Heading sizes (15px), label sizes (13px), input and button heights (44px on touch) and dialog padding already agree across dialogs, and the list and gig mode needed no change. One inconsistency was fixed:
- **Dialog title rows:** the title row used `.row` with `flex:1 1 120px` buttons and an inline `flex:3` on the title, so Close was 179px wide on a phone and the Band members title was squeezed to 74px and wrapped. The five inline `style="flex:3"` attributes were removed and one rule added: the title takes the free space, Back and Close keep their own size (Close 69px, Back 107px). Menu, Band members, Band settings, Add song and Sync share it.
Measured in headless Chromium with a stubbed database, not on real devices. No horizontal overflow from 320 to 1024px; 65 Node tests and the 7-check links browser check pass.
Observed, not changed: the Menu has three filled buttons (Create band, Join band, Create setlist) and the Add song library puts Delete beside Add at the same size; both are product decisions, not inconsistencies.

## UI Stage 2C: in-between widths (2026-12-05)
Rendered Song Details and the setlist with the click running at 480, 600, 700, 760, 820, 899, 900, 1000 and 1100px wide, using a long title and artist version to find cramped boxes. One change in `app/index.html`:
- **Details grid (`.meta-grid`):** one rule, 3 columns with Title 1.5 times the width of the others, from 481px up; 2 columns at 480px and below as before. The old rules (6 columns from 761px, 3 equal columns under 760px and in `body.dual`) were removed. Title is 323px wide at 820px (was 121px) and nothing is cut off from 700px to 899px with a 33-character title. Cost: the six boxes take two rows instead of one at 761 to 899px and in one-pane mode on wide screens. In the two-pane panel Title grows (129 to 166px at 900px) and Artist and Version shrink (129 to 111px), so a long artist version is still cut off there.
Measured in headless Chromium with a stubbed database, not on real devices. No horizontal overflow from 320 to 1024px; 65 Node tests and the 7-check links browser check pass.
Observed, not changed: from 480 to 699px the metronome bar is 139px tall while the click runs (dots on their own row); moving that to 600px means changing the phone block that Stage 1 tuned, so it was left. The two-pane breakpoint stays at 900px; at 900 to 1000px the panel is tight, with the tool buttons wrapping to two rows.

## Stage 3, chunk 1: first-time journey (2026-12-05)
Self-contained change in `app/index.html` plus tests and docs. No SQL, Supabase, Edge Function, authentication, `join_band`, membership or role-rule change.
- **Current behaviour that was kept:** a new member's setlist is chosen from their OWN `last_setlist_id` (null on a new row), then this device's saved choice, then the first-created setlist (the dropdown default). Another member's last-used setlist is never used.
- **Welcome card (`#welcome`, `drawWelcome`):** `redeemPending` and `joinFromInput` call `markWelcome(bandId)`, which sets `welcome:<userId>:<bandId>` in browser storage. While that key exists the card shows the band, access level, instrument tick boxes (saved by the shared `saveMyRoles`, the same update as under Band members and access) and a button per setlist. Choosing a setlist, or Got it, removes the key. Existing members and anyone who joined before this update never see it. The key lives on the device that joined, so the installed iPhone app does not repeat it.
- **Empty states:** `#noslMsg` explains who can create a setlist (Viewer: ask an Owner, Admin or Editor); `#emptySl` is a boxed note with plain wording and a pointer to the other setlists.
- **Load failures:** `loadFailed` is set when the bands, the setlists or the open setlist cannot be read and nothing is saved on the device. `#loadFail` ("Could not load your band", Try again) replaces the old, wrong "You are not in a band yet" / "No setlists yet" / empty-setlist messages in that case.
- **Roles code:** `drawRoles` and the roles `onchange` now use `roleBoxes` and `saveMyRoles`; behaviour is the same.
- **Tests:** `test/browser/onboarding-browser-check.py` (30 checks) runs the real page in headless Chromium against an in-memory stand-in for Supabase: invite link and new account, typed code, existing member, no setlists (Viewer and Editor), empty first setlist, load failure and retry, wide screen. It fails against the previous `index.html`. 65 Node tests, the 7-check links browser check and the width and overflow checks still pass.
- **Not tested (manual, see go-live checklist B15):** real phones and Safari or iOS, the real database and row-level security (the stand-in has no RLS), the real sign-up and join functions, a real email address.
- **Known gaps:** a member who re-uses an invite link they have already used sees the card again (join_band succeeds quietly); a phone offline with a saved sign-in and nothing saved on the device still waits on sign-in confirmation and does not reach the new failure card (existing behaviour, left alone).

## Stage 3, chunk 2: feedback and small workflow fixes (2026-12-06)
Client-only changes in `app/index.html`, plus a browser check and docs. No SQL, Supabase, Edge Function, authentication, membership or role change.
- **Messages above dialogs (the main fix):** a modal dialog is drawn above everything outside it, so the `#toast` message was invisible whenever a dialog was open (Roles saved, Link copied, Band renamed, Access level changed and so on). `say()` now moves `#toast` into the open dialog (`dialog[open]`), and a capturing `close` listener moves it back to the page when that dialog closes, so a message raised just before a dialog closes itself (Setlist renamed) still shows. Measured with the toast's `pointer-events` switched on, because `elementFromPoint` ignores elements that ignore taps.
- **New messages:** creating a setlist or a band, and removing a song from a setlist.
- **Create and add:** the new song's id is set as `openId` before the setlist is drawn, so its details open and the page scrolls to it (`scrollIntoView({block:'nearest'})`). The queued operations are unchanged (`songNew`, then `slAdd`).
- **Library wording:** `drawLib` says "This band has no songs yet. Create the first one above." or "No song matching “…”. You can create it above." instead of "No songs found".
- **Version line:** `APP_VERSION` (currently "Stage 3, chunk 2") is shown at the bottom of the Menu. Change it with every upload so a stale copy on a phone is easy to spot.
- **Tests:** `test/browser/usability-browser-check.py` (30 checks at 390px and 1100px: messages above dialogs, rename and create messages, remove message, Create and add, library wording, version line, no JavaScript errors). It reuses the stand-in database in `onboarding-browser-check.py`, which now gives inserted rows an id and a creation time like the real database; 18 of the 30 checks fail against the previous `index.html`. The onboarding check (30), the links check (7), 65 Node tests, the width and overflow checks and the JavaScript-error runs still pass.
- **Not tested (manual, go-live checklist B16):** real phones and Safari or iOS, the real database, a real email address.
- **Considered and left for later:** the Menu's three filled green buttons and Delete beside Add in the song library (product choices, no reported problem); reordering the Add song dialog so the search list comes before the Create form (could cost the common create-first task a scroll, needs a decision from real use); remembering the last band across devices (needs a database column, so needs your approval first); an Undo for removing a song.
- **Observed, not changed:** when the Menu is scrolled on a phone, content shows in the 12px above its pinned Close row (the dialog's top padding); the "Saved changes unavailable" chip appears in the fake test environment only because the fake has no durable storage, not in the real app.

## Stage 3, chunk 3: Gig Mode reach and next-song cue (2026-12-06)
Client-only changes in `app/index.html`, a new browser check and docs. No SQL, Supabase, Edge Function, authentication, membership or role change; the data Gig Mode shows and the role ordering are unchanged.
- **Pinned strip (`.gstrip`):** the next-song line (`.next`) and the three buttons (`.gnav`) are wrapped in `.gstrip`, which is `position: sticky; bottom: 0` inside `#gig`. `#gig` is now sized to stop at the top of the metronome bar (`inset: 0 0 var(--barH, 96px)`, the same `--barH` the two-pane panel uses) instead of reserving 150 to 230px of padding underneath, so the strip pins to the bar and follows it when the bar grows while the click runs. `#gig` is a flex column and the strip has `margin-top: auto`, so with a short chart the buttons still sit at the bottom edge, in the same place for every song. `#gig > *` is `flex: none` so nothing in the column can shrink.
- **Short screens:** at 600px tall or less (`@media (max-height: 600px)`) `.gstrip` becomes `display: contents`, so only `.gnav` is sticky and the line scrolls with the chart; the buttons use the existing small phone size (15px text, 8px padding, 44px minimum on touch screens), so the pinned bar is 57px tall with its padding on every short screen and each label fits on one line at 320px wide. The switch is a single value; if it feels wrong on a real phone, change `600px` in that media query.
- **Measured room for the song with the click running** (distance from the top of the screen to the pinned part): 390x844 589 to 611px (short and long chart); 375x667 412px; 844x390 231px; 667x375 179px; 820x1180 971px; 1180x820 609px. In the smallest sideways case the chart area is small (about 40 to 80px) because the bar (102 to 139px), the Close row, the title and the instrument switch already take most of the screen; the pinned buttons cost about 57px of that. If that proves too tight, the alternative is to unpin below about 400px tall (change the media query), which gives the chart about 57px more but puts the buttons back at the end of the page on those screens.
- **Cue (`nextCue(cur, nx)`):** "Next: title · 105 bpm (5 faster) · C (key change)", plus "· 6/8 (time change)" when the time signature differs. A change is named only when both songs have a value (tempo difference needs both above 0; key and time signature are compared ignoring case and spaces). Changes are bold in the accent colour (`.chg`). The line is limited to three lines on the full strip (two clipped the third change on 320 and 360px wide phones when tempo, key and time signature all differ) and is not clipped at all on short screens, where it scrolls with the page.
- **Version:** `APP_VERSION` is now "Stage 3, chunk 3".
- **Tests:** `test/browser/gig-browser-check.py` (235 checks, headless Chromium, same stand-in database): nine screen sizes (phone upright, small phone, phone sideways, tablet both ways, laptop) with short and long charts, with the click running and stopped; buttons on screen above the bar, no sideways scrolling, buttons at the bottom edge, last panel and line not hidden when scrolled to the end, room for the song at least 120px; a sweep of 23 heights around the 600px switch (280 to 844) at 844, 390 and 320px wide; the five cue cases, plus a song that changes tempo, key and time signature at once on five narrow or short screens; arrow keys; Click start and stop; role ordering; no JavaScript errors. The onboarding (30), usability (30) and links (7) checks, the 65 Node tests (links 11, offline-queue 34, offline-recovery 8, offline-state 10, offline-idempotency-migration 2) and the width and overflow checks still pass.
- **Not tested (manual, go-live checklist B17):** iOS Safari and the installed iPhone app. WebKit could not be installed in the test environment, so how Safari draws a sticky strip inside a fixed, scrolling area, and what happens when its address bar slides away, has not been seen. Also not tested: real Android phones and tablets, a music stand, and how the buttons feel in the hand. `display: contents` on the strip (short screens) is the other thing to watch on Safari.
- **Considered and left out:** swipe to change song, a setlist note shown large, auto-advance and a count-in (wait for pilot feedback); the offline and reconnect browser test (kept separate, as agreed).
- **Known behaviour:** the sideways-phone layout has no landscape-specific safe-area padding for the notch on the left and right (unchanged from before).


## Stage 3, chunk 3 follow-up: no page scroll behind Gig Mode (2026-12-07)
Reported after chunk 3 was merged and tested: on a desktop a second vertical scroll bar showed beside the chart's own, and it did nothing. Cause: the page behind Gig Mode (setlist and its bottom padding for the metronome bar) was still taller than the window, so the browser's own scroll bar stayed visible next to the one on `#gig`. Measured with real scroll bars switched on in headless Chromium: the document was 795px tall in a 700px window (863px in 768px) both before and after chunk 3, so the page behind was already scrollable; it showed more clearly once `#gig` stopped at the top of the metronome bar.
- **Fix (client-only, `app/index.html`):** `openGig` adds the class `gigopen` to `<html>` and `closeGig` removes it (these are the only two places Gig Mode opens and closes). `html.gigopen, html.gigopen body { overflow: hidden }` stops the page scrolling and removes its scroll bar; `#gig { overscroll-behavior: contain }` stops a chart that has reached its end from scrolling the page behind it (phones and tablets).
- **Tests:** `test/browser/gig-browser-check.py` now has 239 checks. The four new ones run a second Chromium with real scroll bars at 1100x700 and 1366x768: no page scroll bar while Gig Mode is open (width 0px; 15px on the previous page, so these fail without the fix), the chart still has its own, and the page scrolls normally again after Gig Mode closes. The onboarding (30), usability (30) and links (7) checks, the 65 Node tests (links 11, offline-queue 34, offline-recovery 8, offline-state 10, offline-idempotency-migration 2) and the width and overflow checks still pass.
- **Not tested:** iOS Safari and Android (the scroll-chaining part, `overscroll-behavior`, needs a real phone; iOS supports it from 16), and a Mac with overlay scroll bars. `APP_VERSION` is now "Stage 3, chunk 3b".

## Stage 3, chunk 4: dialogs, Find key and BPM, Click label (2026-12-11)
Client-only changes in `app/index.html`, a new browser check and docs. No SQL, Supabase, Edge Function, authentication, membership or role change; the `lookup-song` request and reply are unchanged. The work was started in an earlier session that hit its usage limit; it was recovered from a saved copy of the page and a patch (the patch applied cleanly to `claude-dev` at `a7620c0` and the saved page matched it byte for byte), then finished here.
- **Dialog Close stays in view:** `dialog>.row:first-child` (the title row with Back and Close) is `position: sticky; top: 0` in all five dialogs at every width (before, only at 520px or less). A `--dpt` variable holds each dialog's top padding (14px, or 12px plus the safe area on a full-screen phone dialog); the row takes the same amount back with a negative margin and its own top padding, so nothing scrolls into view above it. This also fixes the chunk 2 note about content showing in the 12px above the pinned Close row. The five inline `margin:0` on the title rows were removed because they would override that margin.
- **Song Details:** Title, Artist and Artist version are one grid; under it Time signature, BPM, Key and **Find key and BPM** share one row (`.keyrow.keyrow-det`). The button is 7em wide and wraps to two lines so the row fits at 360px. A Viewer gets the row without the button. The old button in the tool row (History, Remove, Delete are what is left) and the separate full-width row from the recovered patch are gone.
- **Add Song:** BPM, Key and **Find key and BPM** share a row (`.keyrow`); results list `#nLookup` sits below the Create and add button (moved there in chunk 4b). It uses the typed title and artist (a title is required), keeps its own state (`addLk`) apart from Song Details (`matches`, `cands`), and is cleared by `resetAddLookup` when the dialog opens and after Create and add. Use fills BPM and Key, and Artist only when it is empty. Nothing is saved until Create and add. Shared helpers: `lookupCall`, `getRecording`, `drawLookup(ul, st)`.
- **Click label:** the bar button reads "▶ Click" and "■ Stop" (markup, `start()`, `stop()`), matching the song buttons and Gig Mode.
- **Version:** `APP_VERSION` is now "Stage 3, chunk 4".
- **Tests:** `test/browser/chunk4-browser-check.py` (132 checks: 33 at each of 360, 390, 820 and 1100px; headless Chromium, the same stand-in database with a canned lookup reply). It covers Close visible and tappable after scrolling every dialog to the bottom in a 420px-tall window, the Details row (order, same row as Key, no sideways scroll, a Viewer has no button), the lookup flow in Details (including Get tempo and key and Use), the Add Song flow (empty title, lookup, Use, nothing queued until Create and add, queued row carries the BPM and key, list cleared on reopening) and the Click and Stop label on the bar, song and Gig Mode buttons. With the sticky rule removed in a scratch copy, 16 of the 132 fail (every dialog at every width), so the Close checks do detect the fault. Existing checks still pass: 65 Node tests, onboarding 30, usability 30, gig 239, links 7. `core/` was not touched and its tests were not re-run. Screenshots of the two new rows at 360 and 1100px were looked at.
- **Not tested (manual, go-live checklist B18):** iOS Safari and the installed iPhone app (a sticky row inside a scrolling dialog with a safe-area inset, and the Safari toolbar changing the visible height), real Android phones, the real `lookup-song` function and Song Finder (the check uses a canned reply), the real database. WebKit could not be installed here.
- **Known behaviour:** the Add Song Use button does not set time signature, artist version or the catalog reference as Song Details does; a new song is created with title, artist, BPM and key only (unchanged: the queued `songNew` row never carried the others).

## Stage 3, chunk 4b: Add Song results below Create and add (2026-12-12)
Small follow-up to chunk 4, requested by Tim: with Find key and BPM in Add Song, a long list of matches pushed **Create and add** far down the dialog. `#nLookup` now follows the Create and add row instead of preceding it, so the button keeps its place and the matches appear underneath. Two lines swapped in `app/index.html`; `APP_VERSION` is "Stage 3, chunk 4b". No SQL, function or behaviour change. Song Details is unchanged (its results stay under the row).
- **Tests:** `test/browser/chunk4-browser-check.py` gained check 4c2 (the results sit below the button; the button keeps its position within the dialog and stays on screen), so it now has 136 checks (34 at each of 360, 390, 820 and 1100px), all passing. With the old order restored in a scratch copy, 4c2 fails at every width (the button moved from 257px to 551px at 360px). Existing suites still pass: 65 Node tests, onboarding 30, usability 30, gig 239, links 7.
- **Wide screens:** the dialog is centred, so when matches appear the whole panel grows upward a little; the button does not move within it and stays on screen.
- **Not tested:** real phones (iPhone, Android) and the real lookup function; manual check in go-live checklist B18.

## Stage 3, chunk 5a: Move a song to another setlist (2026-12-12)
Work package 1 of Tim's five-package list (the packages are separate commits, each reviewed before the next). Client-only: **no SQL, no Edge Function, no queue, service worker or PWA change**. SQL v17 is live; v18 was not touched.
- **What it does:** a **Move to another setlist** button in Song Details (`data-a="move"`, editors and above, between History and Remove) opens `#moveDlg`: the song and its current setlist, a `<select>` of the *other* setlists starting at "Choose a setlist…", and Move song (disabled until a setlist is chosen) and Cancel. The deliberate two steps replace a confirm box.
- **How:** a move is one `enqueue(slAdd, slRemove)` call, add first. `slAdd` is a new `setlist_songs` row in the destination (id made on the device, `position` = highest in the destination + 1, the same end-of-list convention as Add song); `slRemove` soft-deletes only this setlist's row. A song can be in several setlists (no uniqueness rule), and the others are untouched. If the add cannot be sent, the queue keeps the remove behind it (a blocked item holds back later ones), so the song is never lost.
- **Guards:** the destination's songs are read with `cached(ck('items:' + dest), …)` (saved copy, or the server when online). If the destination already has the song, nothing moves and the toast says so. If the destination cannot be read (offline and never opened), the toast says "Could not move … Nothing was changed". A band with one setlist gets a toast instead of an empty dialog. Viewers have no button, and `move` is in the view-only guard list.
- **Offline display gap found and fixed here:** `overlayQueueCache` can only rebuild a queued `slAdd` if it has the song's details, which here existed only in the source setlist's saved copy, so the destination did not show the song offline. The move now writes the new entry into `items:<dest>` after the save succeeds.
- **Tests:** new `test/browser/move-song-browser-check.py`: 90 checks (30 at each of 360, 820 and 1100px). The stand-in database gained a minimal `apply_offline_operation` (slAdd inserts once per id, slRemove soft-deletes) so the end state is checked after a real sync: removed here, added at the end of the destination, other setlists unchanged, operations sent are `slAdd` then `slRemove`, state survives a reload, Cancel, a duplicate in the destination, a Viewer, a one-setlist band, an offline move (queued, destination shows it, sent on reconnecting) and an offline move to a never-opened setlist (clear failure, nothing queued). The test user needs a UUID id (`VALID_USER_ID` in `offline-queue.mjs`), as real Supabase ids are. Without the offline display fix, the offline destination check fails. Existing suites still pass (see the commit message for counts).
- **Not tested:** real phones and real Supabase (the stand-in replaces `apply_offline_operation`; the real function's `slAdd` and `slRemove` handling was read, not run), iOS Safari, two people moving the same song at once, many-setlist bands. Manual checks are in go-live checklist B19.
- **Known behaviour:** the sync dialog describes a move as two entries ("Add … to the setlist", "Remove … from the setlist"); there is no single "Move" wording there.
- **Version:** `APP_VERSION` is "Stage 3, chunk 5a".

## Stage 3, chunk 5b: confirmation when links are saved (2026-12-13)
Work package 2. Client-only: **no SQL, Edge Function, queue, service worker, PWA or link-cleaning change** (`cleanLink` and friends are untouched). SQL v17 is live; v18 was confirmed applied by Tim's check and was not touched.
- **Finding:** the Save handler said nothing after a normal save. The only success toast was "Link saved automatically", and only for the Use shortcuts, so typing a link and tapping Save changes simply redrew the panel. (The generic "Saved on this device · waiting to sync" notice appears briefly and names nothing.)
- **Change:** after `enqueue` resolves true, `linkSaveMessage(set)` names the link fields in the change (`LINK_NAMES`): "Lyrics link saved.", "Lyrics link and Listen link saved.", "Listen link removed.", with a sentence about syncing when offline. Use shortcuts save through the same handler, so they get it too. A change with no link field behaves as before (no message). Extra links (`addlink`, `dellink`) say "Link added: …" and "Link removed.".
- **Problems are different:** `say(message, 'bad')` shows the existing toast in red. Unusable Listen, chords and bass links now say "Not saved: that does not look like a valid web link. Check the …" (red, nothing queued; the old text is still contained in the message, which the existing links check relies on). If the durable queue write fails (`enqueue` resolves false) a link change says "Not saved: the … could not be saved on this device…" (red) and no success message is shown. The existing red local-save notice with Retry is unchanged.
- **Layout fix found while testing:** the toast sat at a fixed `bottom: 120px`, so on a phone while the metronome was running (the bar grows to show the dots) it was drawn over the bar. It now uses `--barH` (the bar's measured height). This affects every toast, not only link messages.
- **Tests:** new `test/browser/link-feedback-browser-check.py`: 58 checks (29 at each of 360 and 1100px; headless Chromium, the stand-in database extended with a minimal `apply_offline_operation` for song, linkAdd and linkDel). It covers saving, updating and removing each link type, two at once, the Use-free typed paths, invalid links (nothing queued, red, "Not saved"), offline wording and syncing, a forced local-save failure (`IDBDatabase.transaction` made to throw: red message, no success message, nothing sent), the extra links list, the toast being on screen and clear of the metronome bar while the click runs (this check failed before the `--barH` fix), and a Viewer. Existing suites pass: 65 Node tests, onboarding 30, usability 30, gig 239, links 7, chunk4 136, move-song 90. The Use shortcuts (lyrics, chords and bass suggestions) were not driven in the browser because they need the Edge Functions; they share the tested Save path.
- **Not tested:** real phones (iOS Safari, installed app, Android), the real Supabase function, the suggestion functions, screen-reader behaviour. Manual checks are in go-live checklist B20.
- **Known behaviour:** a normal save with no link in it is still silent apart from the generic notice (unchanged, out of scope); a generic "Saved" toast would be a one-line follow-up if wanted.
- **Version:** `APP_VERSION` is "Stage 3, chunk 5b".

## Stage 3, chunk 5b2: Listen Use saves at once, like lyrics (2026-12-13)
Follow-up to package 2, requested by Tim: the lookup Use buttons should all behave the same. Client-only; no SQL, Edge Function, queue, service worker, PWA or link-cleaning change.
- **Before:** Use on a lyrics suggestion and on a chords or bass suggestion filled the box and clicked Save for you; Use on a Listen (YouTube) suggestion only filled the box and said "Tap Save changes to keep it".
- **Now:** `listenuse` does what `lyruse` and `proguse` do: after the replace question (when a different link is already saved) it fills the box, registers `autosavedLinkNotices[sid]` and clicks Save. The package 2 message then says "Listen link saved." The help line under the Listen results now says "Use saves the link straight away".
- **Small bug fixed in the same handler:** the Listen replace question was written with doubled backslashes, so it showed a literal `\n` instead of line breaks (lyrics and chords were correct).
- **Deliberately not changed:** Find key and BPM's Use (`usematch`) still fills the boxes and waits for Save changes. Tempo and key are not links, and the instruction was about link lookups.
- **Tests:** `test/browser/link-feedback-browser-check.py` now has 74 checks (37 at each of 360 and 1100px), with canned replies for the three lookup functions: Listen Use saves at once and names the link; replacing a saved Listen link asks first with real line breaks, agreeing saves, declining saves nothing; lyrics Use and chords Use each save at once. With the old Listen behaviour put back in a scratch copy, the Listen checks fail. Existing suites unchanged (see the commit message).
- **Not tested:** the real lookup functions and real phones; checklist B20 covers each Use button by hand.
- **Version:** `APP_VERSION` is "Stage 3, chunk 5b2".

## Stage 3, chunk 5c: a song with no BPM says so (2026-12-14)
Work package 3 ("BPM defaults for the metronome"). Client-only: **no SQL, Edge Function, queue, service worker or PWA change**. SQL v17 is live; v18 was not touched.
- **Scope, as chosen by Tim:** songs with no BPM: stop silently using 120 and show clearly that no BPM is saved. The other readings offered (a default BPM per band or setlist, remembering the tempo set by hand) were not chosen and were not built.
- **Before:** `loadSong` did `$('bpm').value = s.bpm || 120`. A song with no BPM clicked at 120 with nothing on screen to say 120 was a stand-in (the bar title shows only the song's name).
- **Now:** `DEFAULT_BPM` (120) is a named constant and `clickNoBpm` records whether the loaded song has a usable BPM (a BPM of 0 or empty counts as none). While it does, a small outlined note in the metronome bar (`#nowNote`, next to the title) reads "No BPM saved · using 120". `drawNowNote()` redraws it whenever the BPM box changes (typing, − and +), so the note always shows the tempo actually being clicked and still says the song has none saved. Moving to a song that has a BPM (including with Previous and Next in Gig Mode while the click runs) clears it. Tapping Click on such a song also raises a message: "No BPM saved for this song, so the click uses 120. Add one in Song Details."
- **Behaviour kept on purpose:** the click still starts at 120 (a working click was judged better than a refusal); it only stops being silent about it. Nothing is written to the song: the 120 is never saved. The BPM box on a fresh page load still shows 120, and `tick()` still clamps to 20 to 300.
- **Tests:** new `test/browser/metronome-default-browser-check.py`: 34 checks (17 at each of 390 and 1100px; headless Chromium, the stand-in database): song with a BPM (no note, no message), song with none (note, tempo 120, message, click running), the note following +, − and typing, a BPM of 0, moving to a song with a BPM, the note fitting inside the bar with no sideways scrolling, Gig Mode Next and Previous with the click running, and no JavaScript errors. Existing suites unchanged: 65 Node tests, onboarding 30, usability 30, gig 239, chunk4 136, link-feedback 74, move-song 90, links 7.
- **Not tested:** real phones (the note's fit on a 320px phone with a long title), iOS Safari, a screen reader reading the note.
- **Version:** `APP_VERSION` is "Stage 3, chunk 5c".

## Stage 3, chunk 5d: member emails on the Band members screen (2026-12-14)
Work package 4. **Needs SQL v19 (new, not yet run on the live database; run it before uploading the page).** No Edge Function, queue, service worker or PWA change. v19 is independent of v18: it does not matter whether v18 has been run.
- **Decision (Tim):** every member of the band can see every member's email address (the options offered were owners and admins only, which was recommended, every member, or owner only). Emails are never shown across bands.
- **Why SQL:** emails live only in Supabase's `auth.users`, which the app cannot read, and `profiles` holds just the display name. `sql/schema_v19_member_emails.sql` adds one function, `band_member_emails(p_band)` (SECURITY DEFINER, `stable`, `set search_path = public`), returning `(user_id, email)` for the members of that band only when `public.is_band_member(p_band)` is true for the caller. Revoked from `public` and `anon`, granted to `authenticated`. No table, policy or existing function is changed, and no email is copied into a public table. Safe to run twice.
- **App:** `loadMembers` draws the list as before, then `loadMemberEmails` calls the function and redraws with each email as small text under the name (escaped, wraps with `word-break`). The emails live in `memEmails` in memory only: they are **not** added to the saved member list (`c:<user>:members:<band>`), so they are not stored on the device, they do not show offline, and `memEmails` is cleared on sign-out and on each reload of the list. If the function is missing (v19 not run) or the call fails, the screen shows no emails and no error. `APP_VERSION` is "Stage 3, chunk 5d".
- **Tests:** `test/sql/member-emails-sql-check.mjs`: 14 checks on PGlite (a real Postgres engine) with a stand-in for `auth.users`, `auth.uid()`, the `anon` and `authenticated` roles and `is_band_member` as in v1; it runs the real v19 file twice. It covers owner, editor and viewer (see all members), a non-member, a member of another band, a missing band, a signed-in role with no user id, anonymous visitors (refused), no direct read of `auth.users`, no new `email` column, and one function after two runs. Two deliberately weakened copies were also run (membership check removed: 3 checks failed; grant to `anon` added: 2 checks failed), so the checks catch leaks. `test/browser/member-emails-browser-check.py`: 36 checks (18 each at 390 and 1100px, headless Chromium, stand-in database): owner, editor and viewer all see the emails; each email sits with its own member before the instrument line; nothing is saved on the device; offline shows the saved list with no emails and no error; back online they return; v19 missing gives no emails and no error; markup in an email is shown as text and does not run; a very long email wraps without sideways scrolling; no JavaScript errors. The stand-in in `onboarding-browser-check.py` gained a `band_member_emails` function (members only; `db.no_member_emails` stands for "v19 not run yet"). Existing suites unchanged: 65 Node tests, onboarding 30, usability 30, gig 239, chunk4 136, link-feedback 74, move-song 90, links 7, metronome-default 34.
- **Not tested:** the function on the real Supabase project (the SQL Editor runs as an administrator with no signed-in person, so only the Band members screen proves it there: go-live checklist B22), real phones, iOS Safari, screen readers. The PGlite check uses a stand-in for Supabase, so it proves the logic and the grants, not Supabase's own setup.
- **Not built:** tapping an email to write to someone, or copying it; showing emails anywhere other than Band members and access; hiding emails from members who would rather not share (everyone in a band is visible to everyone else).

## Stage 3, chunk 5e: search links typed the way a person searches (2026-12-15)
Work package 5, first part (the second part, fixing the Songsterr matching, is still to do: see the findings below). Client-only: **no SQL, Edge Function, queue, service worker or PWA change, and nothing to redeploy in Supabase.**
- **What changed:** the search links under Find chords link and Find bass tab link (`progSearchLinks` in `app/index.html`) no longer put the title and artist in quotation marks. Tim's own habit is to Google `Runnin' down a dream, Tom Petty Bass Tab` and look at the top few results; quoted words must all match exactly, so a page spelling the title differently was missed. Each view still has four links, the same four as before, but the plain Google search is now first. Guitar view: Google chords, Ultimate Guitar chords, Songsterr, Chordify. Bass view: Google bass tab, Ultimate Guitar bass tabs, Songsterr bass tabs, YouTube bass lesson search (kept as it was). The site searches are still Google `site:` searches. Direct Songsterr results, Use, autosave and the confirm-before-replace are untouched. `APP_VERSION` is "Stage 3, chunk 5e".
- **Decisions (Tim):** the search-API source and YouTube lesson results are separate later features; YouTube lessons are not part of this stage and a web-search API account is not set up yet. Ultimate Guitar tabs are never scraped: only search links, or links returned by a search API later.
- **Tests:** new `test/browser/progression-search-links-browser-check.py`: 26 checks (13 each at 360 and 1100px; headless Chromium, stand-in database): the order and text of the four links in each view, the plain first search, no quotation marks anywhere, site searches keep their sites, the YouTube search is unchanged, links open safely in a new tab, (Live), feat. and with are tidied out, no artist gives a message and no links, no JavaScript errors. It fails against the previous page (it shows the old quoted searches). Existing suites unchanged: 65 Node tests, onboarding 30, usability 30, gig 239, chunk4 136, link-feedback 74, move-song 90, links 7, metronome-default 34, member-emails 36.
- **Not tested:** how good Google's results are for these searches (the sandbox cannot reach Google, so the check reads the links the app builds), real phones, iOS Safari.

### Findings from the package 5 review (not yet fixed; this is the plan for the next part)
Tested by running the deployed ranking code (`rankSongs` in `sql/find-progression-link.ts`, copied unchanged) against a real Songsterr search response for Tom Petty's Runnin' Down a Dream, which Tim supplied. The sandbox could not call Songsterr itself.
1. **Spelling breaks the match.** A title typed "Running Down a Dream" gives no direct result for guitar or bass, with either artist form, because Songsterr's title is "Runnin' Down a Dream" and the scorer treats the words as different. Titles that drop a final g are common.
2. **Obscure uploads rank first.** With the exact title and the artist "Tom Petty and the Heartbreakers", a 1-view tab (song 7735294) ranks ahead of the 56,063-view tab (81318), and two live versions take the other slots. With the artist "Tom Petty", a "(With strings)" variant ranks second.
3. **The guitar track shown is the first guitar-like track**, here "Acoustic Overdubs" (2,672 views), not the lead guitar Songsterr marks as popular (`popularTrackGuitar`, 56,063 views). The response also has per-track view counts, `popularTrackBass`, `isJunk` and `hasChords`, all unused.
4. **Name matching:** `&` is stripped, so "Hall & Oates" never matches "Hall and Oates"; a title that is only a prefix of the typed one, or the reverse, still scores.
5. **Bass track deep link is unverified:** the link opens the song's default track. The right URL for a specific track is not known; Tim should open a song, select the bass track and report the address bar.
6. **No automated test covers the ranking.** The planned fix should save the real response as a fixture and test against it.
7. Songsterr is an unofficial endpoint (terms not reviewed) and suits rock and metal best, so a second source is still wanted. Google's Custom Search JSON API closed to new customers on 20 January 2026 and shuts on 1 January 2027, so it is not an option; independent search APIs (for example Brave, about $5 of free credit a month, card on file) are the lawful route to direct links from Ultimate Guitar and others.

## Stage 3, chunk 5f: direct Songsterr tab pages for guitar and bass (2026-12-16)
Work package 5, part 2. **The `find-progression-link` Edge Function changed: it must be redeployed in Supabase** (Edge Functions, `find-progression-link`, replace the code with `sql/find-progression-link.ts`, Deploy; Verify JWT stays OFF). No SQL, queue, service worker or PWA change. The page change is one line, and the page still works with the old function, so the order of upload and deploy does not matter.
- **Goal (Tim):** the end pages themselves, not search pages: for example `https://www.songsterr.com/a/wsa/tom-petty-runnin-down-a-dream-bass-tab-s81318`. The result rows work like the lyrics finder (Open and Use; Use saves at once and asks before replacing). Guitar or bass is decided by the Guitar chords / Bass line toggle selected when Find is tapped (this was already how the page works). The search links from chunk 5e stay underneath as the fallback.
- **Bass page address:** confirmed by fetching Tim's link. Bass pages use `{artist}-{title}-bass-tab-s{id}` and open on the popular bass track (the page showed "Jeff Lynne | Synth Bass"). The old code built the plain `-tab-s{id}` page for bass too, which opens on the default track (lead guitar for this song). Guitar still uses `-tab-s{id}`. A separate Songsterr chords page may exist (`hasChords`) but its address is not known, so it is not used.
- **Matching, rewritten:** words are compared loosely: `&` is "and", apostrophes disappear, a dropped final g is the same word (runnin' and running), a leading "the" is ignored in artists, "feat." parts are ignored. Title scores 50 (same), 45 (same once brackets and " - ..." are ignored), 20 (one starts with the other, and the shorter has 3+ words or is the typed one). Artist scores 50 (same), 40 (one name starts with the other, for example Tom Petty and Tom Petty and the Heartbreakers), 30 (they share a named artist). Titles containing live, acoustic, cover, karaoke, tribute, remix, demo, instrumental, unplugged, rehearsal, version, lesson, backing, strings, session or medley lose 20 points unless the typed title has that word too. A result needs a title score of 20 or more, an artist score of 30 or more, and 60 or more in total.
- **Ranking and track:** results are ordered by that score plus 3 x log10(views + 1) of the chosen track, so a tab with tens of thousands of views beats a 1-view upload. Entries marked `isJunk` are skipped. The track is Songsterr's `popularTrackGuitar` or `popularTrackBass` when it really is a guitar or bass track, otherwise the most viewed one (a track whose instrument says "voice" but whose hash says guitar is not treated as a guitar). When one result has 100+ views, results with under 0.5% of its views are dropped. At most four are returned. Each carries `track` (instrument), `trackName` (for example "Mike Campbell | Lead Guitar") and `views`; the page now shows `trackName`.
- **Searches:** the function asks Songsterr for the artist as typed and, when a backing band is named ("and the", "& the", "feat", "with"), also for the main artist alone, in parallel, and merges the answers.
- **Real example (Tom Petty, Runnin' Down a Dream, from Tim's real response):** before, "Running Down a Dream" returned nothing for guitar or bass; with "Tom Petty and the Heartbreakers" a 1-view tab ranked first. Now the 56,063-view tab (song 81318) is first whichever way the title and artist are typed, with the lead guitar track for guitar and the bass track for bass, and a "(With strings)" version second. Live versions, the Luke Combs cover and the entries with artist and title swapped are not offered.
- **Tests:** `test/progression-ranking.test.mjs` (13 tests, run by `node --test test/*.test.mjs`; needs Node 22.13 or newer for `module.stripTypeScriptTypes`) loads the exact ranking block from `sql/find-progression-link.ts` (between the `BEGIN ranking` and `END ranking` comments) and runs it against `test/fixtures/songsterr-runnin-down-a-dream.json`, a hand-copied subset of Tim's real response (the nine matching entries with full track lists and popularity fields, plus unrelated songs). Seven deliberately broken copies were each caught (bass address, variant penalty, popularity, dropped-g tolerance, near-empty filter, popular-track choice; the artist threshold is also covered by the total-score rule). `test/browser/progression-direct-browser-check.py`: 30 checks (15 each at 360 and 1100px) with a stand-in function: guitar and bass selection decide what is asked for, Open goes to the right page in a new tab, Use saves at once with the right message into the right box and leaves the other link alone, viewers get Open but not Use, and the chunk 5e search links are still underneath. The whole function file was also parsed and its request handler run with fake Supabase and Songsterr answers (two searches, the bass result is exactly Tim's URL). Existing suites unchanged: onboarding 30, usability 30, gig 239, chunk4 136, link-feedback 74, move-song 90, links 7, metronome-default 34, member-emails 36, progression-search-links 26.
- **Not tested:** the deployed function against the live Songsterr (the sandbox cannot reach it, so the two parallel searches and Songsterr's real answers for other songs are untested), Deno type-checking (no Deno in the sandbox), real phones, iOS Safari. The fixture covers one song; other songs may expose rules that need tuning, and more real responses (a less famous song, a cover) would be the best next evidence.
- **Still open:** a separate Songsterr chords page; direct pages from other sites (needs a search API: Brave, about $5 of free credit a month, card on file, or similar; Ultimate Guitar is never scraped); YouTube lesson results. Songsterr's API is unofficial and its terms were not reviewed.

## Stage 3, chunk 5g: gentler requests to Songsterr (2026-12-16)
Work package 5, part 3. **Function only: `find-progression-link` must be redeployed in Supabase (Edge Functions, `find-progression-link`, replace the code with `sql/find-progression-link.ts`, Deploy, Verify JWT OFF). The page (`index.html`) is not changed (APP_VERSION stays "Stage 3, chunk 5f"), and there is no SQL.**
- **What Tim found:** after chunks 5e and 5f, Find still showed only search links, with the grey line "Songsterr search returned 429". So the function has probably never returned a live Songsterr result from Supabase: every earlier test used stand-ins, and nothing could be checked live from the sandbox (an earlier review said so but did not point out that the live call might be failing outright).
- **Browser route ruled out (Tim's console test):** a page on timlawless.github.io cannot read Songsterr's search API: the browser blocks the answer for lack of `Access-Control-Allow-Origin`, although Songsterr answered Tim's own connection with 200. So Songsterr's 429 is specific to the function's requests from Supabase's servers (shared addresses, and an unfamiliar identifier, are the suspects; neither is confirmed).
- **Path A (this chunk), a cheap try that may not be enough:**
  - One Songsterr search per lookup. The second search (main artist alone, for names like "Tom Petty and the Heartbreakers") is only sent when the first found no clearly popular tab (a track with 1000+ views), and its answers are merged. If the first search fails, the second is not sent.
  - A 429 is retried once after the pause Songsterr asks for in `Retry-After` (1.5 seconds if absent or not a number, never more than 3 seconds).
  - The request identifier is now `Mozilla/5.0 (compatible; SetlistApp/1.0; +https://timlawless.github.io/setlists/)`, as the Listen function uses, instead of a bare `SetlistApp/1.0`.
  - A refusal now shows a clear grey line: for 429, "Songsterr is limiting requests right now (429). Try again in a minute; the search links below still work."; for other numbers, "Songsterr search returned N; use the search links below instead."
  - Results found are kept for 6 hours (was 10 minutes) per function instance, empty answers for 10 minutes, failures never. At most 300 entries are kept. Each lookup writes a line to the function's logs (Edge Functions, `find-progression-link`, Logs): the instrument, title, artist, Songsterr's status and the number of results.
  - The request logic now sits in the marked block (`songsterrSearch`, `lookupSongsterr`) so tests can drive it with fake answers; the overall time limit is 20 seconds.
- **If it still shows 429 after redeploying, the next step is Path B:** a web-search API (for example Brave, about $5 a month of free credit, card on file) queried with `site:songsterr.com` and similar, which returns the actual tab pages without calling Songsterr's API at all and can also return Ultimate Guitar pages. It needs Tim's account and key as a Supabase secret. Tim has agreed to this order (A, then B if still 429).
- **Tests:** `test/progression-ranking.test.mjs` now has 21 tests (8 new): one request and a browser-compatible identifier when the first answer is popular; second search only when needed, merged; 429 retried once after the requested pause and the retry can succeed; pause cap of 3 seconds and the 1.5-second default (also for a date-style Retry-After); two 429s give the clear message, nothing is kept and no second search is added; other failures reported with their number; second search refused but first results still offered; an unreadable answer counts as no match. Seven deliberately broken copies were each caught. The whole request handler was also run with a fake Supabase and a fake Songsterr (429 then 200 gives the bass page for Tim's example, repeats are served from memory with no request, an always-429 Songsterr gives the clear message and is asked again next time). All 86 Node tests pass. The browser suites were not re-run: the page and their stand-ins are unchanged.
- **Not tested:** the deployed function against the live Songsterr (the sandbox cannot reach it, so whether the identifier and fewer requests stop the 429 is unknown), Deno type-checking (no Deno in the sandbox).

## Stage 3, chunk 5h: tab pages from Songsterr and Ultimate Guitar through a search API (2026-12-17)
Work package 5, part 4. **Three things to do, in this order: (1) add the Supabase secret `TAVILY_API_KEY`, (2) redeploy the function `find-progression-link` (replace the code with `sql/find-progression-link.ts`, Deploy, Verify JWT OFF), (3) upload `app/index.html` (leave `config.js` alone). No SQL.** Until the secret exists the function says "The tab search is not set up yet (the TAVILY_API_KEY secret is missing)" and the search links still work.
- **Why the design changed:** the Songsterr search API refused the function's requests from Supabase (429 after chunks 5e and 5f, then 403 after 5g), and Songsterr's browser CORS settings stop the page asking it directly (Tim's console test). Songsterr and Ultimate Guitar have no official keyed API (unlike Genius for lyrics). Tim did not want a card on file, which rules out Brave, so the function now uses Tavily's search API (free allowance of 1,000 credits a month, no card). Songsterr's own search API is no longer called.
- **What it does:** per Find, two Tavily searches run in parallel, one limited to `songsterr.com` and one to `ultimate-guitar.com` (`POST https://api.tavily.com/search`, `Authorization: Bearer <key>`, `search_depth` basic = 1 credit each, `max_results` 10, `include_domains`, no answer or raw content). Queries: bass `{title} {main artist} bass tab` for both sites; guitar `... chords` for Ultimate Guitar and `... guitar tab` for Songsterr. The main artist is the name before "and the", "& the", "feat", "with".
- **Which pages are kept (address patterns, everything else is dropped):** Songsterr `https://www.songsterr.com/a/wsa/{artist}-{title}-tab-s{id}` (guitar) and `…-bass-tab-s{id}` (bass, opens on the bass track; drum pages ignored); the artist is read from the address once the title (from the page title, which is cut short on long ones) is taken off its end. Ultimate Guitar `https://tabs.ultimate-guitar.com/tab/{artist}/{song}-{chords|tabs|bass}-{id}`; "(ver N)" and "N views" are read from the snippet when present. Songsterr search pages, artist and song listing pages, UG artist pages and forum threads, Musicnotes, Genius, Scribd, Wikipedia and every other site are never offered. Only https.
- **Ranking:** the same title and artist scoring as chunk 5f (loose spelling: runnin'/running, "&"/"and"; live, cover, karaoke, strings and similar versions lose 20 points unless typed). Then: for guitar, chords before a tab; the original version before "(ver 2)"; more views; the title spelled exactly as typed (a weak tie-break: Tavily gives no popularity for Songsterr, so the main "Runnin' Down a Dream" tab and the "(With strings)" tab, whose page titles differ only in a capital A, cannot be told apart otherwise); then Tavily's own order. At most four results: the best two from each site, taking turns, Songsterr first. Each result carries `source`, `kind` (Bass tab, Guitar tab or Chords), `note` ("ver 2", "32,395 views"), `url`, plus `track` (= kind) so an older page still displays it.
- **Failures:** if one site's search fails the other's pages are still shown (and nothing is kept); if both fail the grey line says why (401/403 key not accepted, 429 busy, other number, or not reachable). Found results are kept in memory for 6 hours, empty answers for 10 minutes, failures never. Each lookup logs the status and number of results (Supabase, Edge Functions, `find-progression-link`, Logs). Cost: 2 credits per uncached Find, about 500 Finds a month on the free allowance.
- **Page change:** direct results now show "Ultimate Guitar · Bass tab · 32,395 views" or "Songsterr · Bass tab"; the host check accepts `songsterr.com` and `tabs.ultimate-guitar.com` only; Use works for both (still asks before replacing a saved link, saves at once, says "Bass line link saved." or "Guitar chords link saved."). An older function's answer shape still displays. `APP_VERSION` is "Stage 3, chunk 5h".
- **Evidence:** built against three real Tavily answers Tim ran in the Tavily Playground for Tom Petty, Runnin' Down a Dream (Songsterr bass, Ultimate Guitar bass, Ultimate Guitar chords), saved trimmed in `test/fixtures/tavily-*.json`. They contain the page Tim linked (`tom-petty-runnin-down-a-dream-bass-tab-s81318`, 4th of 10 in Tavily's own order).
- **Tests:** `test/progression-ranking.test.mjs` (17 tests, run by `node --test test/*.test.mjs`; needs Node 22.13 or newer): page recognition and rejection on the real answers, ranking and interleaving, guitar versus bass, spelling and artist variations, the Tavily request (address, method, bearer header, body, per-site queries), partial and total failures, unreadable answers, plus ordering rules with made-up pages. About two dozen deliberately broken copies of the function were run (for example: wrong address pattern, no live-version penalty, no version or view ordering, no instrument filter, no site filter in the request, wrong bearer header, failures kept, no taking turns); all were caught except four that are redundant by design (the artist threshold is also covered by the total-score rule; the two-per-site limit is enforced twice; the drum-page check is backed up by the title and address cross-check; decoding an apostrophe entity does not matter because the artist comes from the address). A real bug was found by the real data while building (the Songsterr address pattern read "bass" as part of the artist and title). `test/browser/progression-direct-browser-check.py`: 34 checks (17 each at 360 and 1100px), with a stand-in function: guitar or bass is asked for as selected; both sites' results shown with their labels; an unknown site's result is never shown; Open goes to the right page in a new tab; Use saves at once into the right box, asks before replacing, leaves the other link alone; viewers get Open only; the search links stay underneath; an older answer shape still displays. The whole request handler was also run with a fake Supabase and fake Tavily (two searches, four results, repeat from memory, 429 not kept, missing key). All 82 Node tests and the existing browser suites pass: onboarding 30, usability 30, gig 239, chunk4 136, link-feedback 74, move-song 90, links 7, metronome-default 34, member-emails 36, progression-search-links 26.
- **Not tested:** the deployed function against the live Tavily (the sandbox cannot reach it; the request format comes from Tavily's documentation and the answers Tim pasted), Deno type-checking (no Deno in the sandbox), other songs than the Tom Petty one (Tim should try five of his own), whether Tavily's index finds tab pages for less famous songs, real phones, iOS Safari. Ultimate Guitar guitar-tab pages (`-tabs-`) and chords pages (`-chords-`) were seen once each; Songsterr guitar pages (`-tab-s`) were not seen in a Tavily answer, only inferred from the bass pattern.
- **Open:** Tavily's terms for caching and showing results were not reviewed; its free allowance and ownership may change; Songsterr and Ultimate Guitar addresses could change shape. YouTube lesson results are a separate later feature.

## Stage 3, chunk 5i: the "no close tab page" message explains itself (2026-12-18)
Work package 5, part 5. **Function only: redeploy `find-progression-link` (replace the code with `sql/find-progression-link.ts`, Deploy, Verify JWT OFF). The page (`index.html`) is not changed (APP_VERSION stays "Stage 3, chunk 5h"); the secret `TAVILY_API_KEY` stays; no SQL.**
- **What Tim found after chunk 5h:** it works for some songs (for example Mustang Sally) but for many others the grey line says "No close tab page was found on Songsterr or Ultimate Guitar." and only the search links follow. The cause is not known: the sandbox cannot call Tavily, and the three real answers saved as fixtures are all for one song. Candidates: Tavily's top 10 held no tab page for the song (listing and artist pages ranking first); the title or artist as typed in the app not matching the site's spelling closely enough; only an "official" or "pro" page existing on Ultimate Guitar; Tavily's index lacking the song.
- **Change 1 (diagnosis):** when nothing matches, the grey line now carries a plain account in brackets, for example `(Songsterr: 10 pages, 4 tab pages, 4 of the right kind; Ultimate Guitar: 10 pages, 3 tab pages, 3 of the right kind. Closest: Songsterr "Runnin' Down a Dream" by "Tom Petty" (title 0, artist 50); …)`: per site how many pages Tavily returned, how many were tab pages, how many were the right kind (bass, or chords or guitar tab); and the two closest tab pages with their title and artist scores (title 50, 45 or 20, artist 50, 40 or 30; a page needs title 20 or more, artist 30 or more and 60 or more in total). A site whose search failed is named with its status. The same account goes into the function logs on every lookup, found or not. This is deliberately temporary: once the matching is tuned the detail can be taken out of the grey line (it stays in the logs).
- **Change 2 (more coverage, same cost):** each search now asks Tavily for up to 20 results instead of 10. A basic search costs 1 credit whatever the number of results, so the cost per Find is unchanged (2 credits).
- **Tests:** `test/progression-ranking.test.mjs` is now 20 tests (3 new): the message and detail on a song that matches nothing, a wrong-kind answer (no "Closest") and a failed site, and the detail kept on a successful lookup; the request test now expects `max_results` 20. Five deliberately broken copies of the new code were each caught. All 85 Node tests pass; the page and the browser suites are unchanged and were not re-run. The handler was run with a fake Supabase and fake Tavily and wrote the expected message and log line.
- **Not tested:** the live Tavily (the sandbox cannot reach it), so whether 20 results fixes any of the failing songs is unknown; Deno type-checking.
- **Next step (needs Tim):** after redeploying, try several of the failing songs and send me each song as typed in the app (title and artist) together with the whole grey line. The scores will show whether the pages were never returned (counts of 0 tab pages), were the wrong kind, or were found but rejected (title or artist score too low), and which rule to change.
