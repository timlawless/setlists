# Email setup for password resets and sign-in codes

This guide sets up a real email sender for the Setlist app's Supabase project, so that "Forgot password?", "Email me a sign-in code" and (later) a band leader's "send a reset email" can reach any band member. It takes about 30 minutes, costs nothing and needs no domain name of your own.

Written 23 December 2026. Dashboard menus move around: if a name below is not where it says, use the search box in the Supabase dashboard (for example search "SMTP") or tell me what you see.

## 1. What the app needs from the email service

| Need | Why | How this guide meets it |
| --- | --- | --- |
| Can email **any** address, not only your Supabase team | Supabase's built-in sender only emails members of your Supabase organisation, and only about 2 an hour. Band members are not on your team | A custom SMTP sender (Gmail) |
| The email shows a **6-digit code**, not a link | The installed iPhone app cannot be opened by a link (links open Safari), so the app asks people to type a code | Edited email templates that print `{{ .Token }}` |
| A steady **From address** people recognise | People who see an unknown sender may ignore it | A dedicated Gmail account named "Setlist app" |
| Enough volume for a band | A band needs a handful of emails a week | Gmail allows several hundred a day, and Supabase is limited to 30 an hour by default |
| A way to **see why** an email did not arrive | Email failures are otherwise invisible | Supabase's Auth logs, and a test routine below |
| **No secrets in the repository** | The sender password is as sensitive as an API key | It is stored only in Supabase |

## 2. Why Gmail, and why a separate Gmail account

- **Why Gmail:** Gmail's SMTP server (`smtp.gmail.com`) signs the message as Google, so receiving services trust it. The usual free email services (Brevo, Resend, Mailjet and others) need a domain you own: Brevo, for instance, treats `@gmail.com` as a "free domain" that cannot be authenticated, replaces the sender address, and mail to Gmail addresses can silently fail. Buying a domain (roughly 10 to 15 dollars a year) would open those options later; it is not needed now.
- **Why a separate account:** the "app password" Google gives for sending also lets whoever has it read and send mail from that account. Use a new account that holds nothing else, not your personal Gmail and not a school account.
- **Limits:** a personal Gmail account can send a few hundred emails a day (sources say 100 to 500; either is plenty here). Google can pause sending for up to 24 hours if it is exceeded.
- **Keep it alive:** sign in to the account now and then. If you ever change that Google account's password, Google cancels its app passwords and the app's emails stop until you make a new one.

## 3. Steps

### A. Create the sender account (about 10 minutes)
1. Create a new Google account. Suggested name: "Setlist app" and an address such as `setlist.app.noreply@gmail.com` (whatever is free). Google will ask for a phone number to verify it.
2. In that account, open https://myaccount.google.com/security and turn on **2-Step Verification**. App passwords cannot be made without it.
3. Open https://myaccount.google.com/apppasswords, name the password "Supabase Setlist" and create it. Google shows a 16-character code (four groups of four letters). **Copy it now: it is shown only once.** Keep it in a password manager. Do not put it in the repository, in a document in the repository, or in a chat.

### B. Switch on custom SMTP in Supabase (about 5 minutes)
1. Supabase dashboard, your project, **Authentication**, **Emails**, **SMTP Settings**. Turn on **Enable custom SMTP**.
2. Fill in:
   - **Sender email:** the new Gmail address (it must be the same address).
   - **Sender name:** `Setlist app`
   - **Host:** `smtp.gmail.com`
   - **Port number:** `465` (if that fails, use `587`)
   - **Minimum interval between emails being sent:** leave `60` seconds
   - **Username:** the full Gmail address
   - **Password:** the 16-character app password, typed without spaces
3. Save. Supabase raises its email limit from 2 an hour to 30 an hour once custom SMTP is on; **Authentication**, **Rate Limits** shows it. Leave it at 30.

### C. Edit the three email templates (about 10 minutes)
**Authentication**, **Emails**, **Templates**. The templates cannot be edited until step B is saved. Open each template below, replace its subject and message with the text here, and save. The part that matters is the line with `{{ .Token }}`: Supabase replaces it with the 6-digit code.

**Reset Password** (used by "Forgot password?")
- Subject: `Your Setlist password reset code`
- Message:
```html
<p>Hello,</p>
<p>Your Setlist password reset code is:</p>
<h2 style="letter-spacing:4px;font-family:monospace">{{ .Token }}</h2>
<p>Type it into the Setlist app, together with your new password. The code can be used once and stops working after an hour.</p>
<p>If you did not ask for this, ignore this email: your password has not changed.</p>
```

**Magic Link** (used by "Email me a sign-in code")
- Subject: `Your Setlist sign-in code`
- Message:
```html
<p>Hello,</p>
<p>Your Setlist sign-in code is:</p>
<h2 style="letter-spacing:4px;font-family:monospace">{{ .Token }}</h2>
<p>Type it into the Setlist app. The code can be used once and stops working after an hour.</p>
<p>If you did not ask for this, ignore this email.</p>
```

**Confirm signup** (only used if "Confirm email" is ever switched on; keep Confirm email OFF for now, as the app does not need it)
- Subject: `Confirm your Setlist email address`
- Message:
```html
<p>Welcome to Setlist.</p>
<p>Your confirmation code is:</p>
<h2 style="letter-spacing:4px;font-family:monospace">{{ .Token }}</h2>
<p>Type it into the Setlist app to finish creating your account.</p>
```

Leave the other templates (Invite user, Change email address, Reauthentication) as they are.

### D. Check three more settings (about 3 minutes)
1. **Authentication**, **URL Configuration**: Site URL is `https://timlawless.github.io/setlists/`. (The code flow does not use links, but Supabase wants a Site URL.)
2. **Authentication**, **Providers** (or **Sign In / Providers**), **Email**: **Confirm email** stays OFF. Email OTP length stays 6. Email OTP expiry can stay 3600 seconds (one hour).
3. Same page: if there is a setting called **Secure password change** (asking for a recent sign-in or a code when changing a password), leave it OFF. The app's reset flow changes the password straight after the code is checked.

## 4. Test it (about 10 minutes)
The app already contains a "Forgot password?" button (signed out, tap "I already have an account: sign in", then open "Trouble signing in?"). Use it to prove the email works **before** any further code is written.

1. Make a throwaway account: in the app tap "I am new: create my account", use an email address you can read (not the sender address) and a password you will remember. No invite code is needed. (Confirm email is off, so it is created at once.) Sign out.
2. Sign-in screen, **Trouble signing in?**, type that email, tap **Forgot password?**. A code box appears.
3. Within a minute an email should arrive from "Setlist app" with a 6-digit code. **Check the Spam folder too.**
4. Type the code and a new password (8 or more characters) and tap Continue. You should see "Password changed" and be signed in.
5. Repeat with an address at a different provider (for example an Outlook, iCloud or school address) to see that it is not only Gmail that gets the email.
6. Tap **Email me a sign-in code** for the same account and check that email shows a code too.

When finished you can delete the test account: Supabase, **Authentication**, **Users**, the three dots on that user, **Delete user**.

## 5. If something does not work

| What you see | Likely cause | What to do |
| --- | --- | --- |
| The app says it could not send, or "Email address not authorized" | Custom SMTP is not switched on or not saved | Redo step B, make sure "Enable custom SMTP" is on and saved |
| The app says to wait (about 60 seconds) | Supabase allows one email per address per minute | Wait a minute and try once |
| Nothing arrives, and the app showed no error | Spam folder; wrong Gmail app password; sending paused | Look in Spam. Then **Logs**, **Auth** in the Supabase dashboard (search the last hour for `smtp` or `535` or `534`) |
| Logs show `535` or `534-5.7.9` | The app password is wrong or was cancelled, or 2-Step Verification is off | Make a new app password (step A3), paste it into step B2 |
| Logs show a daily-limit message (`550-5.4.5`) | Gmail's daily limit reached | Wait up to 24 hours |
| The email arrives but shows a link and no code | The template was not saved with `{{ .Token }}` | Redo step C |
| "Token has expired or is invalid" | Wrong digits, the code is over an hour old, or a newer code was requested | Request a fresh code and type it exactly |

## 6. Afterwards
- Tell me the test worked (or paste the Auth log lines if not). I then build the visible "Forgot password?" link, the clearer messages and the band-leader reset option on top of it.
- If the app ever outgrows Gmail, buy a domain, verify it with Resend or Brevo (both have free plans) and change only the SMTP settings in step B. Nothing in the app changes.
- Update `docs/roadmap.md` "In progress and waiting" item 2 when this is working.
