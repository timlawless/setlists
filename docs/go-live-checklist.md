# Alpha go-live checklist (first band, Tuesday)

A to-do list, not a program: nothing to run. Work from the top, do each step by hand, tick the box when it is done.

Decisions for the alpha: no email setup (the "Forgot password?" and sign-in code buttons stay, and testers are told they
are in development), Confirm email stays off, and testers send problems to you on WhatsApp.

The tests for offline editing, conflicts, the flash limit, the logo, access levels and the first lookup passed on the
previous version. This release moves the app to the root address, adds band links and changes the song lookup, so the
checks below focus on those and then repeat a quick sanity pass.

## A. Install this release, in this order
- [ ] **A1. Back up the data** (Table Editor, Export as CSV for each table, or `pg_dump`). The free plan has no automatic backups.
- [ ] **A2. SQL.** Supabase, SQL Editor, new query: paste all of `schema_v8_band_link.sql`, Run. (Safe to run twice.)
- [ ] **A2b. SQL v9 (new).** Supabase, SQL Editor, new query: paste all of `schema_v9_invite_preview.sql`, Run. (Safe to run twice.) Do this BEFORE uploading the new `index.html`. Check: make an invite code in the app, then run `select * from public.invite_preview('YOURCODE');` : one row with the band name and level. Also put `schema_v9_invite_preview.sql` in the repository's `sql/` folder.
- [ ] **A3. Edge Function.** Edge Functions, `lookup-song`: replace the code with the new `lookup-song.ts` and Deploy. Verify JWT stays off.
- [ ] **A4. Deploy the reorganised app.** Commit and push the new `app/` folder and `.github/workflows/deploy-pages.yml` to `main`. In GitHub, open Settings → Pages and set Build and deployment → Source to **GitHub Actions**. The workflow publishes only `app/`; `docs/`, `sql/`, `core/`, `prototype/` and `archive/` are not published.
- [ ] **A4b. Preserve the old app URL.** The old `/setlist-pwa-v2/` path now contains a small redirect page to the app root. The previous implementation is retained under `archive/setlist-pwa-v2/`.
- [ ] **A4c. Keep configuration intact.** Check that `app/config.js` still contains the existing Supabase project URL and publishable key. Do not replace it with a service-role or secret key.
- [ ] **A5. Check the new address.** Open https://timlawless.github.io/setlists/ in a private window: the sign-in page appears,
      and the footer says "BPM and key data from GetSongBPM and Song Finder".
- [ ] **A6. Your own phone and laptop.** The old home-screen icon points at the old address. Delete it, open the new address
      and add it to the home screen again. Do the same for any browser tab you keep open.
- [ ] **A7. Leave email alone.** Confirm email stays off and SMTP stays unconnected.

## B. Tests
### 1. The new address
- [ ] Sign in at the root address. Your bands and setlists are there.
- [ ] Open the old address (`.../setlists/setlist-pwa-v2/`): it sends you to the root address.
- [ ] Install it fresh on an iPhone and on an Android phone and open it from the home screen.

### 2. Band link
- [ ] As owner: Band members and access, Band settings. Type an ending such as `wc` and tap **Save link**. The address bar shows `#wc`.
- [ ] Tap **Copy link**. Open the copied link in a private window, sign in: the band opens by itself.
- [ ] Switch to another band: the address changes (or the `#` part disappears if that band has no link).
- [ ] With a second account that is in the band: the link opens the band. The band link row shows in Band members, but the settings do not.
- [ ] With an account that is not in the band: the link shows a message saying you are not a member, and reveals nothing else.
- [ ] Try an ending that is taken by another band, one with capital letters or spaces, and a reserved one such as `admin`: each is refused with a clear message.

### 3. Song lookup
- [ ] On a song's Details, type **I Gotta Feeling** and the artist **Black Eyed Peas**, tap **Find key and BPM** (beside the Key box). The Black Eyed Peas recording is first in the list.
- [ ] Tap **Get tempo and key** on it. The tempo and key appear with a confidence level. Tap **Use**, then Save changes.
- [ ] Try the same title without an artist: you pick the right recording from the list yourself.
- [ ] If a message says Song Finder is busy, wait a few seconds and try again.

### 4. Quick check that nothing else broke
- [ ] Sign in, switch band and setlist, open gig mode, start the metronome (click is audible), make one offline edit and watch it sync.

### 5. Sign-up and invite
- [ ] As owner: open Band members and access. The Editor invite code is already shown, with **Share invite**, **Email invite**, **Copy invite link** and **Copy code only**, and you did not have to press anything. Paste the link somewhere to read it: it ends `#join-` and the 8-character code.
- [ ] Open the plain address in a private window, signed out: you see "Welcome to Setlist" with two big buttons and no form yet.
- [ ] Tap **I am new: create my account**: the card has a coloured top band, a welcome line, and name, email, password, confirm password and invite code boxes with one **Create my account** button. Tap **I already have an account** under it: the card turns plain, the name, confirm and code boxes go, and one **Sign in** button and **Trouble signing in?** appear.
- [ ] Fill in the create form with a fresh test email, the code typed in lower case with a space in the middle, and tap **Create my account**. You join the band in one go and see "You have joined ...".
- [ ] Repeat with a second fresh email and the code box left empty: you land on "Welcome! You are not in a band yet" with a code box. Type the code there: it joins. Repeat once with a wrong code: a friendly message, the account is still made, and the code box stays.
- [ ] Open the invite link in a private window, signed out: you see "Join [band name]" and "You are invited as Editor", then email, password and confirm boxes, an optional name, one **Accept invitation and join** button, and no invite code box.
- [ ] Reload the page after signing in once, then sign out: you land on the sign-in form, not the first-visit buttons.
- [ ] On the sign-in form type an email and password and tap the keyboard's **Go** (or Enter): a known user signs in. Try a wrong password or an unknown email: a message stays on screen, tells new people to tap **I am new: create my account**, and opens **Trouble signing in?**. Do this on a real iPhone and a real Android phone, not only a laptop.
- [ ] In the create form the keyboard key reads **Next** on every box except the invite code box, where it reads **Go**. Next moves down the form; Go creates the account. Type two different passwords and tap Go: it says the passwords do not match and nothing is created.
- [ ] Sign up with `name@gmial.com`: the app asks "Did you mean gmail.com?". A blank name, a short password and an email with no `@` are each refused with a clear message.
- [ ] Tick **Show password**: the password becomes visible.
- [ ] After making a code tap **Share invite**. On a phone the share sheet opens with the whole message (app address, iPhone steps, code, invite link). On a laptop the message is copied: paste it somewhere to read it.
- [ ] Tap **Email invite**: your mail app opens with a subject and body filled in and no recipient. (A laptop with no mail program set up may do nothing.)
- [ ] On an iPhone: install first, then create your account inside the installed app and type the code in the **Invite code** box. (A code remembered in Safari does not reach the installed app.)
- [ ] Try a band link ending that starts with `join-`: it is refused.

### 6. Install help (needs real phones)
- [ ] iPhone, in Safari, app not installed: an Install card with three steps appears above the sign-in page. Follow it: Add to Home Screen works and the icon opens the app full screen.
- [ ] iPhone, link opened from inside WhatsApp: see whether Add to Home Screen is missing. If it is, tap **Copy link** on the card, paste it in Safari: the page opens there. (The app cannot tell WhatsApp's own browser from Safari, so the Copy link hint always shows on iPhone.)
- [ ] Open the installed app: no card. Sign in once. Menu, **How to install on your phone**: it says the app is already installed.
- [ ] **Not now** hides the card, and it stays hidden after a reload. The menu button brings it back.
- [ ] Android, Chrome: an **Install app** button appears on the card and installs the app. (It only appears when Chrome offers installation.)
- [ ] On a laptop browser: no Install card.

### 7. Small-phone layout (needs a real phone)
- [ ] Setlist: about four songs fit on the screen with the metronome bar showing, and each row is easy to read. BPM and key come first, then the artist.
- [ ] Tap a song's title: its details open, with **Move up** and **Move down** at the top. Tap the title again to close them.
- [ ] Every button and box is easy to hit with a thumb, with no mis-taps between neighbours.
- [ ] Tap **▶ Click**: the metronome bar grows to show the song title and the button says **■ Stop**. Stop it: the bar shrinks again.
- [ ] Open the menu (☰): it fills the screen. Scroll to the bottom: **Close** is still at the top. Try **Band members and access** and **+ Add song** the same way.
- [ ] With one band the top bar shows the band name and the setlist picker. Turn the phone sideways: nothing is cut off or hidden behind the metronome bar.

### 8. Metronome dots and sound (needs real phones)
- [ ] Tap **▶ Click** on a 4/4 song: four big dots, one lights on each click, beat 1 is green, and the lit dot lines up with what you hear. Stop: the dots go dark.
- [ ] A 3/4 song shows three dots and a 6/8 song shows six.
- [ ] On a tablet or laptop the dots sit in the middle of the metronome bar all the time. On a phone they only appear while the click is running, in a row above the controls.
- [ ] Gig mode: start the click: the dots still show at the bottom.
- [ ] iPhone: with the side silent switch ON, tap **▶ Click**: you should still hear it (the app asks iOS to play sound anyway). Write down your iOS version.
- [ ] iPhone: open the page inside WhatsApp and tap **▶ Click**. Either you hear it, or a warning appears above the dots and the dots keep flashing.
- [ ] Menu, **Test tone**: you hear a beep, and the lines under it say `audio: running`.
- [ ] Ask the tester who heard and saw nothing for their iPhone model, iOS version, browser, and what the `audio:` line says after **Test tone**.

### 9. Tablet and laptop layout (needs a real tablet or laptop)
- [ ] Tablet held sideways (about 1000 px wide or more) or a laptop: the setlist is on the left and the first song's details are on the right, with the metronome dots along the bottom.
- [ ] Tap a different song: the right side switches to it and the chosen row has a green outline. Tap the chosen row again: the details stay.
- [ ] Edit a field in the right side and tap **Save changes**: it saves. **Move up**, **Move down**, **Lookup** and **Remove from setlist** all work from there.
- [ ] Scroll the list: the right side stays in view and scrolls by itself if it is tall. Nothing is hidden behind the metronome bar.
- [ ] Turn a tablet from sideways to upright: the right side goes away and the open song's details appear inside its row. Turn it back: the right side returns.
- [ ] Text is a little larger and easy to read from arm's length.

### 10. Fast start and saved sign-in (needs real phones)
- [ ] Sign in once, close the app completely, reopen it: you should see your setlist almost at once, and the sign-in card should never flash up. If your phone had to wait for the server you may see "Loading your setlists…" instead, never the sign-in card.
- [ ] Switch on airplane mode, close and reopen the app: your saved setlist still shows.
- [ ] Reopen the app on a slow connection: the setlist appears first and quietly refreshes a moment later. If you were typing in a song when the refresh arrived, your typing must not be wiped.
- [ ] If the server no longer accepts your saved login (for example after a long time), you land on the sign-in screen with the message "Your saved sign-in has expired. Please sign in again."
- [ ] Ask a tester who said "it looks like it's making me log in again" to try the new version and tell you if it still looks that way.

### 11. Launch on a slow connection (needs a real phone)
- [ ] Upload `sw.js` with the other files. The first launch after the upload may still behave the old way; the new offline helper takes over from the next launch.
- [ ] Open the app on a slow connection (for example weak Wi-Fi, or switch Wi-Fi off and use a weak mobile signal). The app should open from the saved copy within about a second, never a blank screen for several seconds.
- [ ] Upload a small change you can see in the app (for example a different word in `index.html`), then open the app on a good connection: the change shows on the first launch. On a slow connection it may only show on the second launch.
- [ ] Airplane mode: close the app and reopen it: it still opens from the saved copy.
- [ ] Open https://timlawless.github.io/setlists/?check=1 on a slow connection: a link with something extra after the address has no saved copy, so it waits for the network. That is expected.

### 12. Invitation page (needs SQL v9 and a real phone)
- [ ] Make a new invite code, tap **Share invite**, send it to yourself on WhatsApp, and tap the link on a phone that is signed out.
- [ ] The page names the band and the level. Type a new email and a password twice, leave the name empty, tap **Accept invitation and join**: you are in the band at once, and your name shows as the start of your email.
- [ ] Open the same link with an email that already has an account: you are moved to **Sign in** with a message saying so, and signing in adds you to the band.
- [ ] Open an old or mistyped link: the welcome screen with "That invitation is no longer valid."
- [ ] iPhone: after accepting in Safari, add the app to the Home Screen and open it: it asks you to sign in once with the same email and password.
- [ ] Before SQL v9 is run (only as a test): the link opens the normal create form with the code filled in, so nothing breaks.

### 13. Panes and the standing invite code (needs a laptop or a wide tablet)
- [ ] A wide window (about 1000 px or more) opens with two panes, split 50/50: the setlist on the left, the song details on the right. **Add song** and **Gig mode** sit above the setlist only, level with the top of the details.
- [ ] The details panel is as tall as the window, down to the metronome bar, even for a short song, and scrolls inside itself when a song has more to show. Start the metronome with **Click**: the bar grows and the panel shortens to match.
- [ ] Tap **One pane** at the top: the details panel goes, the setlist becomes one column, and tapping a song opens its details inside the row. The button now says **Two panes**. Close the tab and open it again: your choice is remembered.
- [ ] Members screen: **Share invite** and **Email invite** are visible without making a code. **Email invite** on a computer shows **My email app**, **Gmail**, **Outlook** and **Copy message**: Gmail and Outlook each open a new message in your browser with the invitation filled in.
- [ ] Open the screen again next week (or after a reload): it is the same code. Tap **Make a new code**: it warns you, and then the old code stops working (try it from a private window: it says the invitation is no longer valid).
- [ ] Switch the list to **Viewer**: a separate Viewer code is shown (made the first time).
- [ ] An old 7-day code you made earlier keeps working until it runs out, but the screen shows the new standing code.

### 14. Instrument roles and gig mode (needs real phones and a tablet)
- [ ] Menu (☰), **Band members and access**: under **My roles in this band** there are six tick boxes: Singer, Guitarist, Bassist, Drummer, Keyboards and Backing singer. Tick one: "Roles saved" appears and the role shows under your name in the member list. Close the screen and open it again: the tick is still there.
- [ ] Roles belong to each band: switch to another band (if you are in one): its tick boxes are separate.
- [ ] A Viewer account can still tick its own roles.
- [ ] No role ticked: open **Gig mode**. It shows BPM and key and a hint: "Pick your role under Band members and access (menu ☰) and your own fields come first here."
- [ ] Singer: gig mode puts the lyrics link first, then key and song structure. Backing singer: the lyrics link.
- [ ] Guitarist and Keyboards: chords first, then key, song structure and BPM. The **Guitar chords / Bass line** switch works, and the choice is remembered for that song.
- [ ] Bassist: the Bass line shows by default, then key and BPM.
- [ ] Drummer: BPM is shown very large, with the time signature, song structure and notes.
- [ ] Two roles ticked (for example Singer and Guitarist): the fields for both appear, once each.
- [ ] Each song in the setlist shows a short line for your role: Lyrics link (singer, backing singer), Chords or Bass (guitarist, keyboards, bassist) and Time (drummer).
- [ ] Song details: your role's fields (lyrics, chords, song structure, notes) come before the other fields, and BPM, key and time signature stay in the grid.
- [ ] Gig mode on a phone and on a tablet, held sideways on a music stand, with each role: nothing is cut off or hidden behind the metronome bar, and the text can be read at arm's length.

### 15. First-time journey after joining (needs real phones; automated checks use a stand-in database only)
- [ ] With a brand-new email, tap an invite link on a phone that is signed out and accept it. You land on a **Welcome to [band]** card with your access level, six instrument tick boxes and a button for each setlist, and the first setlist's songs are already listed under it. The page is never blank.
- [ ] The setlist showing is the band's first-created setlist, not the one the band owner last used.
- [ ] Tick an instrument in the card: "Roles saved" appears and the tick stays. Menu, **Band members and access**, **My roles in this band** shows the same tick.
- [ ] Tap a different setlist in the card: it opens and the card goes away. Reload: the card does not come back and the same setlist opens.
- [ ] Tap **Got it** on another new account: the card goes away and does not return.
- [ ] Sign in again as someone who joined a long time ago: no Welcome card.
- [ ] A band with no setlists, joined as a Viewer: the card and the page say to ask an Owner, Admin or Editor; no create box. Joined as an Editor: the card says to create the first one and the box is there.
- [ ] A band whose first setlist is empty: a boxed note says it has no songs yet and points to the setlist list at the top.
- [ ] Join by typing a code on the "Welcome! You are not in a band yet" card instead of using a link: the same Welcome card appears.
- [ ] Airplane mode on a phone that has never opened this band, then open the app: "Could not load your band" with **Try again**, not "You are not in a band yet". Switch the connection on, tap Try again: the band loads.
- [ ] iPhone: join in Safari, then install and sign in inside the installed app. (The Welcome card shows in the browser you joined in; the installed app has its own storage, so it does not repeat it there.)

### 16. Messages, new songs and the Menu version (needs real phones and a tablet)
- [ ] Menu (☰), tap **Test tone**: the message "Test tone sent" (or the no-sound warning) shows at the bottom of the screen, above the Menu, not hidden behind it. Do the same with a role tick box in **Band members and access** ("Roles saved") and with **Copy invite link** ("Link copied").
- [ ] Rename a setlist: "Setlist renamed" shows after the Menu closes. Create a setlist: "Setlist “name” created" shows and the new setlist is open.
- [ ] Open a song's details, tap **Remove from setlist** and confirm: "Removed “title” from this setlist" shows.
- [ ] **+ Add song**, type a title in **Create a new song**, tap **Create and add**: the dialog closes, the new song is at the end of the setlist with its details open (Chords, Notes and the rest), the screen has scrolled to it, and a message says it was added.
- [ ] **+ Add song**, type something that matches nothing in the search box: "No song matching “…”. You can create it above." In a band with no songs at all: "This band has no songs yet. Create the first one above."
- [ ] The very bottom of the Menu says "Setlist app version: Stage 3, chunk 4" (or a later chunk). After the next upload, check this line before testing so you know the phone has the new copy.

### 17. Gig Mode: pinned buttons and the next-song cue (needs real phones and a tablet; the automated check cannot show iOS Safari)
Start by opening the Menu: the last line should read "Setlist app version: Stage 3, chunk 4" (or a later chunk). Use a song with a long chart (a dozen or more lines of chords) and one with a short chart.
- [ ] **iPhone, Safari, upright:** open Gig Mode on the long chart and scroll the chart up and down with your thumb. The next-song line and **Previous / Click / Next** stay pinned just above the metronome bar and never jump or flicker while you scroll. Watch for the strip drifting up when Safari's address bar slides away or comes back.
- [ ] **iPhone, Safari, upright, short chart:** the buttons are in the same place as on the long chart (at the bottom, just above the metronome bar), not floating in the middle of the screen.
- [ ] **iPhone, installed app (from the Home Screen):** the same two checks.
- [ ] **iPhone, sideways:** only the three buttons are pinned (no next-song line), the next-song line scrolls with the chart just above them, and you can still see the chart. Tap **Click** so the metronome bar is taller and look again: how much chart is left? Write the screen model down. Note whether the buttons feel too tall or too close to the bottom edge.
- [ ] **Android phone upright and sideways:** the same checks.
- [ ] **Tablet upright and sideways, and a laptop:** the whole strip (cue and buttons) is pinned and the chart has plenty of room.
- [ ] **The cue:** with two songs in a setlist that differ in tempo and key, the line above the buttons names what will change, for example "Next: Long Chart · 105 bpm (5 faster) · C (key change)", with the changes in bold colour. Two songs with the same tempo, key and time signature show no change words. A different time signature shows "(time change)". On the last song it says "Last song in the setlist".
- [ ] **Start the metronome with Click and tap Next:** the click keeps going at the next song's tempo, and the counter and title change.
- [ ] **Rotate the phone while in Gig Mode:** the strip changes between the whole version and the buttons-only version without losing your place in the setlist.
- [ ] **Laptop or desktop, with a window short enough that the chart needs scrolling:** only one scroll bar shows while Gig Mode is open (the chart's own), and the page behind it does not scroll. Close Gig Mode: the page scroll bar comes back if the setlist is long. On a phone or tablet, scroll a chart to its end and keep dragging: the page behind does not move.
- [ ] **Leave Gig Mode open for a minute or two** (screen wake lock) and then lock and unlock the phone: it comes back to the same song with the strip in place.

### 18. Dialogs, Find key and BPM and the Click button (needs real phones; the automated check cannot show iOS Safari)
Start by opening the Menu: the last line should read "Setlist app version: Stage 3, chunk 4b" (or a later chunk).
- [ ] **iPhone, Safari and the installed app:** open the Menu (☰) and scroll to the bottom with your thumb. The title row with **Close** stays at the top the whole time and nothing shows above it, not even in the strip under the status bar. Tap **Close**. Repeat for **Band members and access**, **Band settings** and **+ Add song**. Turn the phone sideways and repeat with the Menu.
- [ ] **Android phone:** the same, and check that the title never wraps to two lines and Close does not shrink.
- [ ] **Laptop or tablet:** open the Menu in a short browser window so it has to scroll: **Close** stays in view at the top of the panel, and the panel's rounded top corners still look right.
- [ ] **A song's details:** **Time signature, BPM, Key and Find key and BPM** are on one row. On a small phone the button text is on two lines and still easy to tap (44px). Tap it: the matches appear under the row. Tap **Use** on one: BPM and Key fill in; Save changes keeps them.
- [ ] **A Viewer account:** the same row without the button.
- [ ] **+ Add song:** type a title (and artist), tap **Find key and BPM** beside Key: matches appear **below the Create and add button**, and the button stays where it was (it must never be pushed down or off the screen, even with a long list); **Use** fills BPM and Key but leaves a typed Artist alone; **Create and add** saves them. Close and reopen **+ Add song**: the list and boxes are empty.
- [ ] **The metronome bar:** the button says **▶ Click**, changes to **■ Stop** while the click runs, and goes back to **▶ Click**. The song's own button and the Gig Mode button use the same words.

### 19. Move to another setlist (needs real phones and a band with two setlists)
Start by opening the Menu: the last line should read "Setlist app version: Stage 3, chunk 5a" (or a later chunk).
- [ ] Open a song's details: **Move to another setlist** sits with History, Remove from setlist and Delete song, and is easy to tap (44px).
- [ ] Tap it: a small panel names the song and its setlist and lists only the **other** setlists, starting with "Choose a setlist…". **Move song** is greyed out until you choose one. **Cancel** and **Close** change nothing.
- [ ] Choose a setlist and tap **Move song**: the toast says "Moved “…” to “…”", the song leaves this setlist, and the rest of this setlist is unchanged. Open the other setlist: the song is at the **end**.
- [ ] A song that is also in a third setlist: it is still in the third setlist afterwards.
- [ ] A song already in the setlist you choose: the panel says so and nothing moves.
- [ ] **Offline:** open both setlists once, switch on airplane mode, move a song: the toast says it is saved on this device and will sync, the other setlist already shows it, and after you reconnect the sync chip clears and the move is still there after a refresh.
- [ ] **Offline, a setlist you have never opened:** the move stops with "Could not move…Nothing was changed", and the song stays put.
- [ ] A **Viewer** account has no Move button. A band with only one setlist says so instead of opening an empty panel.

### 20. Messages when links are saved (needs real phones)
Start by opening the Menu: the last line should read "Setlist app version: Stage 3, chunk 5b2" (or a later chunk).
- [ ] Open a song's details, then "More: lyrics, listening, links and change reason". Type a link in **Lyrics link**, tap **Save changes**: a message says **Lyrics link saved.** Do the same for **Listen link**.
- [ ] Paste a link into the **Chords** box (Guitar chords) and into the **Root notes** box (Bass line), then Save: each says **Guitar chords link saved.** or **Bass line link saved.**
- [ ] Change two links and Save once: the message names both. Clear a link and Save: it says **removed**, not saved.
- [ ] Type nonsense (for example `javascript:alert(1)`) in a link box and Save: a **red** message starts "Not saved:" and names the link; the old link is still there after a refresh.
- [ ] Start the metronome (**▶ Click**), then save a link on a small phone: the message sits **above** the metronome bar and is not covered.
- [ ] Use a suggestion from **each** lookup: **YouTube lookup** (Listen link), **Find lyrics link**, and **Find chords link** or **Find bass tab link**. In every case **Use** saves at once, with no need to tap Save changes, and the message names the link. Where a link is already saved, Use asks before replacing it (the question shows the current and new links on separate lines); tap Cancel and nothing changes.
- [ ] Under **Sheet music, tabs and other links**: Add link says **Link added: …**; an unusable link is red; the **×** button says **Link removed.**
- [ ] Airplane mode: save a link. The message says it is saved on this device and will sync; it syncs after you reconnect.
- [ ] Saving a change with no link in it (for example only the title) shows no link message, as before.

### 21. A song with no BPM (needs real phones)
*Status (Tim, 22 December 2026): basic sanity checks passed.*
Start by opening the Menu: the last line should read "Setlist app version: Stage 3, chunk 5c" (or a later chunk).
- [ ] Find or make a song with **no BPM** (clear the BPM box in Song Details and save). In the setlist tap **▶ Click** on it: the click starts, a message says no BPM is saved and the click uses 120, and the metronome bar shows **No BPM saved · using 120** beside the song title.
- [ ] While it runs, tap **+** a few times: the note's number follows the BPM box, and the words still say no BPM is saved.
- [ ] Tap **▶ Click** on a song that **has** a BPM: its tempo is used and there is no note or message.
- [ ] Gig Mode with the click running: tap **Next** to the song with no BPM: the note appears; tap **Previous**: it goes.
- [ ] On a small phone with a long song title, the note fits in the bar and nothing is pushed off screen or sideways.
- [ ] Open that song's details afterwards: the BPM box is still empty (120 was never saved).

### 22. Member emails (needs SQL v19 and a real phone)
*Status (Tim, 22 December 2026): confirmed: member emails show as wanted.*
- [ ] **Back up first, then run SQL v19.** Supabase, SQL Editor, new query: paste all of `schema_v19_member_emails.sql`, Run. (Safe to run twice; it adds one function and changes nothing else. It does not matter whether v18 has been run.) Also put the file in the repository's `sql/` folder. Do this BEFORE uploading the new `index.html`.
- [ ] Menu, last line reads "Setlist app version: Stage 3, chunk 5d" (or a later chunk).
- [ ] **Band members and access**, signed in as the owner: under each name there is a small email address, then the instrument line. Yours is shown too.
- [ ] Sign in with an editor and with a viewer account: both see everyone's email address.
- [ ] Switch on airplane mode and open Band members and access again: the saved list shows, with no emails and no error.
- [ ] With two bands, the list for each band shows only that band's members and their emails.
- [ ] A long email wraps inside the screen: nothing is pushed sideways on a small phone.
- [ ] Only if you want to test the "v19 not run yet" case: upload the page before running the SQL on a throwaway copy: the list shows names and no emails.

### 23. Search links for chords and bass tabs (needs real phones)
*Status (Tim, 22 December 2026): superseded in part: the search links stay as the fallback under the lookup and were covered by B28.*
No SQL or function change this time: upload the new `index.html` only (leave `config.js` alone).
- [ ] Menu, last line reads "Setlist app version: Stage 3, chunk 5e" (or a later chunk).
- [ ] Open a song that has a title and an artist (for example Runnin' Down a Dream, Tom Petty). In Song Details tap **Find bass tab link**. Under any direct Songsterr results, the first search link is **Search Google: bass tab**; tap **Open search**. The Google search box shows `Runnin' Down a Dream, Tom Petty bass tab` with no quotation marks, and one of the top few results is the right tab (your usual way of finding it).
- [ ] The other bass links still work: Ultimate Guitar, Songsterr and the YouTube bass lesson search.
- [ ] Switch to **Guitar chords** and tap **Find chords link**: the first search link is **Search Google: chords** (plain, no quotation marks), then Ultimate Guitar, Songsterr and Chordify.
- [ ] Try a song whose title you type with the other spelling (Running or Runnin'): the plain Google search still finds the tab.
- [ ] Leave the artist empty and tap Find: it asks for the artist and shows no links.
- [ ] Direct Songsterr results, Use, and the replace-link question behave exactly as before.

### 24. Direct Songsterr tab pages (needs the function redeployed and real phones)
*Status (Tim, 22 December 2026): superseded by B28 (DuckDuckGo lookup); no longer to be run.*
- [ ] **Redeploy the function first.** Supabase, Edge Functions, `find-progression-link`: replace the code with the new `sql/find-progression-link.ts` and Deploy. Verify JWT stays OFF. No SQL. Then upload the new `index.html` (leave `config.js` alone); the order does not matter.
- [ ] Menu, last line reads "Setlist app version: Stage 3, chunk 5f" (or a later chunk).
- [ ] Open Runnin' Down a Dream by Tom Petty (try the title as "Running Down a Dream" too). Select **Bass line** and tap **Find bass tab link**. The first result reads "Songsterr · Jeff Lynne | Synth Bass tab"; **Open** shows the page `tom-petty-runnin-down-a-dream-bass-tab-s81318` on the bass track. A "(With strings)" version may follow it; live versions and covers should not appear.
- [ ] Tap **Use**: the bass-line box fills at once and the message says "Bass line link saved."
- [ ] Select **Guitar chords** and tap **Find chords link**: the first result is "Songsterr · Mike Campbell | Lead Guitar tab"; **Open** shows the guitar page. **Use** saves it in the chords box and leaves the bass link alone.
- [ ] Try the same with Tom Petty and the Heartbreakers as the artist: the same tab is first.
- [ ] Try five songs from your real setlists (include one with "&" in the artist, one with a dropped g, one less famous, one that is a cover). For each, note whether the right page is first, in the top four, or missing: this is the real test, and any that go wrong are exactly what to send me (the Songsterr address `https://www.songsterr.com/api/songs?pattern=ARTIST%20TITLE&size=20` shows what Songsterr itself returns).
- [ ] The four search links are still underneath, plain Google search first.
- [ ] Sign in as a viewer: direct results show **Open** but no **Use**.

### 26. Tab pages from Songsterr and Ultimate Guitar (needs the secret, the function and the page)
*Status (Tim, 22 December 2026): superseded by B28 (DuckDuckGo lookup); no longer to be run.*
B24 and B25 describe the earlier Songsterr-only versions; use this section instead.
- [ ] **Add the secret.** Tavily dashboard: copy your API key (it starts `tvly-`; never paste it into a chat, the repository or `config.js`). Supabase, Edge Functions, **Secrets**: add a secret named `TAVILY_API_KEY` with that value and save.
- [ ] **Redeploy the function.** Supabase, Edge Functions, `find-progression-link`: replace the code with the new `sql/find-progression-link.ts` and Deploy. Verify JWT stays OFF. No SQL.
- [ ] **Upload the page:** `app/index.html` (leave `config.js` alone). Open the app in a private window. Menu, last line reads "Setlist app version: Stage 3, chunk 5h" (or a later chunk).
- [ ] Runnin' Down a Dream by Tom Petty: select **Bass line**, tap **Find bass tab link** (it takes a few seconds). Up to four results, each with Open and Use: a Songsterr bass page (`…-bass-tab-s81318` should be among them, and a "(With strings)" page may sit next to it) and Ultimate Guitar bass tabs (the original before "ver 2", with a view count). Live versions should not appear when studio tabs exist. **Open** shows each page.
- [ ] **Use** on a Songsterr result and then on an Ultimate Guitar result: each saves at once with "Bass line link saved."; the second asks before replacing.
- [ ] Select **Guitar chords** and tap **Find chords link**: Ultimate Guitar chords first, then a tab, with Songsterr guitar tabs among them; **Use** saves into the chords box and leaves the bass link alone.
- [ ] Try five songs from your real setlists (include one with "&" in the artist, one with a dropped g, one less famous, one cover). For each note whether the right page is first, in the top four, or missing. Anything wrong is what I need to tune the next version.
- [ ] If the grey line says the key was not accepted (401 or 403), the secret is wrong or missing; if it says busy (429), wait a minute. Supabase, Edge Functions, `find-progression-link`, Logs: each Find leaves a line with the instrument, title, artist, the search service's status and the number of results.
- [ ] Tavily dashboard: each uncached Find uses 2 of the 1,000 monthly credits. Check the count moves as expected.
- [ ] The four search links are still underneath, plain Google first; as a viewer you get Open but no Use.

### 27. Songs where no tab page is found (function only)
*Status (Tim, 22 December 2026): superseded by B28 (DuckDuckGo lookup); no longer to be run.*
- [ ] **Redeploy the function:** Supabase, Edge Functions, `find-progression-link`: replace the code with the new `sql/find-progression-link.ts` and Deploy. Verify JWT stays OFF. Do not upload `index.html` (unchanged) and leave the `TAVILY_API_KEY` secret as it is.
- [ ] Try three or four songs that returned "No close tab page was found" before. Some may now work (more results are requested).
- [ ] For each that still fails, send me: the song and artist **exactly as typed in the app**, whether you were on Bass line or Guitar chords, and the **whole grey line** (it now ends with a bracket such as `(Songsterr: 10 pages, 2 tab pages, 2 of the right kind; Ultimate Guitar: … Closest: … (title 50, artist 0))`).
- [ ] Optional: Supabase, Edge Functions, `find-progression-link`, Logs shows the same account for every Find, including the ones that worked.

### 28. DuckDuckGo lookup with Open and Use (supersedes B24 to B27)
*Status (Tim, 22 December 2026): confirmed working: the Tom Petty bass line was found with Open and Use.*
- [ ] **Redeploy the function:** Supabase, Edge Functions, `find-progression-link`: replace the code with the new `sql/find-progression-link.ts` and Deploy. Verify JWT stays OFF. No SQL, no key.
- [ ] **Upload the page:** `app/index.html` (leave `config.js` alone). Open the app in a private window. Menu, last line reads "Setlist app version: Stage 3, chunk 5j" (or a later chunk).
- [ ] **Tidy up:** delete the secret `TAVILY_API_KEY` (Supabase, Edge Functions, Secrets); delete or revoke the key in the Tavily dashboard; delete `test/fixtures/tavily-songsterr-bass.json`, `tavily-ultimate-guitar-bass.json` and `tavily-ultimate-guitar-chords.json` from the repository.
- [ ] Runnin' Down a Dream by Tom Petty: select **Bass line**, tap **Find bass tab link**. **Best case:** two rows with Open and Use (a Songsterr bass page ending `-bass-tab-s81318` and an Ultimate Guitar bass tab). **Open** shows each page; **Use** saves at once ("Bass line link saved."), the second asking before replacing.
- [ ] **If instead** the grey line says "DuckDuckGo did not give the server a usable answer (…)": the server was refused. The two **Open best match** links should then open the top Songsterr and Ultimate Guitar pages from your phone, as in your own test. Please send me the whole grey line (it holds the status numbers).
- [ ] Hard to Handle by The Black Crowes on **Guitar chords**: an Ultimate Guitar chords page (`…the-black-crowes/hard-to-handle-chords-…`) and a Songsterr guitar tab.
- [ ] Try five songs from your real setlists (include one with "&" in the artist, one with a dropped g, one less famous, one cover). For each note whether the page is right, wrong or missing; a grey line starting "No close tab page was found" lists what DuckDuckGo returned and why it was rejected: send me those.
- [ ] Viewers get Open but no Use. The four search links are still underneath, plain Google first.

### 29. Typing slips in the artist or title (function only)
*Status (Tim, 22 December 2026): confirmed working: "Black Crows" still returns a Use link.*
- [ ] **Redeploy the function:** Supabase, Edge Functions, `find-progression-link`: replace the code with the new `sql/find-progression-link.ts` and Deploy. Verify JWT stays OFF. Do not upload `index.html` (unchanged).
- [ ] Hard to Handle with the artist typed "The Black Crows" (or "Black Crowes"): **Guitar chords** gives an Ultimate Guitar chords page and a Songsterr guitar tab, each with Open and Use.
- [ ] Try the artist "The Black Keys" with the same title: it should still be refused with a grey line saying the top result was a different artist.
- [ ] Try two or three other songs where you suspect a spelling slip in your setlist. A grey line starting "No close tab page was found" lists what DuckDuckGo returned and why it was refused: send me any that look wrong.

## C. Before you invite anyone
- [ ] Keep the previous `index.html` so you can roll back (GitHub keeps every version).
- [ ] Create the band with your account. Choose its link ending. Add a few songs and a setlist.
- [ ] Open Band members and access: your invite code is already there and stays the same until you make a new one, so it can be used by several people. Tap **Share invite** (or **Copy code only** and **Copy invite link**).
- [ ] Dry run `tester-guide.md` with a fresh account on a phone that is not yours.
- [ ] Send the two WhatsApp messages from `tester-guide.md` section 1: the link and install steps first, then the code on its own.

## D. During the alpha
- **Problems arrive on WhatsApp.** Paste them to me with the phone model, what the person did and what happened.
- **A forgotten password** (the reset buttons need email, which is off): in the SQL Editor run
  `update auth.users set encrypted_password = extensions.crypt('TempPass-123', extensions.gen_salt('bf')) where email = 'their@email.com';`
  and tell them the temporary password, then ask them to change it in the menu. I could not test this against Supabase
  itself, so try it first on a throwaway account of your own.
- **Before any update:** back up, run any SQL first, then upload, and check in a private window.
- **Keep the project active.** A free Supabase project pauses after a week without use.

## E. Later
Email sending: follow `docs/email-setup.md` (a dedicated Gmail account as the sender, the three email templates, then test sign-in codes and reset). A domain of your own is optional and only needed if Gmail's limits are ever outgrown. Confirm email stays off.
When email is set up, use the root address as the Site URL in Supabase. If you contact GetSongBPM again, give them the root
address: the link back to them is on that page.
