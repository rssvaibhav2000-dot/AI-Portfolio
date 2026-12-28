# Aanvi on your home screen — tap, talk, done

No terminal. No code. This is the whole install.

## Get your Aanvi address

Live link: https://aanvi-master-ac7b6.containers.snapdeploy.app/

1. Open the link on your phone.
2. Create your profile. That is the first screen.
3. Install below.

**Honest limit:** free hosting can sleep. Keep your data file safe.
PROFILE, then *Download my data*. It moves everything between homes.

Already running Aanvi somewhere? Open that address on the phone.
Install needs **HTTPS** or localhost.

## Install on the phone

- **Android / Chrome:** TODAY shows **📲 Install Aanvi on this
  phone** — one tap. (Or browser menu → *Install app*.)
- **iPhone / iPad:** **Share → Add to Home Screen**. Apple allows
  no website to show a one-tap install button; this is the whole
  install, and it is still no code.
- After installing she opens full-screen from her own icon, with
  long-press shortcuts: **Talk to Aanvi**, **Daily brief**,
  **Browser**.

## Talk-first home

TODAY opens with one big button: **🎙 Talk to Aanvi**. Tap it, speak
naturally, and things happen while you talk — reminders
("remind me to call mum tomorrow at 5pm"), memories, lists, the
browser ("open youtube.com", "search web for trains"), and
"daily brief" read aloud. She stops when you say stop.

Phone truths, plainly:

- The microphone needs your tap first, every session. Browsers do
  not allow a web app to listen always-on, and Aanvi does not try.
- Speech recognition may use your browser vendor's service (Chrome
  does); only while you are talking to her. Her voice is your
  phone's own.
- iPhone: tap Talk and choose Allow when iOS asks for the microphone.
  If no prompt appears, check Settings, Privacy and Security,
  Microphone, then Aanvi or Safari. In Safari, aA, Website Settings,
  Microphone, Allow also works. iPhone records each turn and sends
  it only to your connected Groq, OpenAI or Gemini brain for
  transcription. Groq has a free tier. Typing always works.
- With the app closed or the phone locked, a web app cannot run,
  browse or remind you by itself. Reminders nudge you while Aanvi
  is open; background checks (below) run where her *server* runs.
  Anything that happened while you were away waits in the daily
  brief. Push notifications are not bundled — they need a push
  server, and pretending otherwise would be a lie.

## Browser inside Aanvi

The **BROWSER** tab is a real browsing panel: address/search bar,
back/forward/reload, saved pages (★) and recents on this device,
*Open outside* for your normal browser, *Remember page* to save a
page into memory. Talking works too: "open …" and "search web
for …" land here.

Honest limit: some sites — banks, many logins, anything with
`X-Frame-Options`/CSP frame protection — refuse to open inside
another app. That is their security working; use *Open outside*.
Aanvi never sees or stores passwords typed in the panel.

## Background checks: Aanvi alone, you not looking

Say **"watch example.com every 60 minutes for tickets"** or use
BROWSER → *Background checks*. While her server is awake she
re-reads that public page on schedule, remembers what she finds,
and puts it in your daily brief. If the thing appears, an approval
entry waits for you — she tells you, she never acts alone.

Safety rails, enforced in code (`aanvi/browser_checks.py`):

- Public http/https pages only. Localhost, private-network and
  cloud-metadata addresses, logins inside the URL and non-standard
  ports are refused; redirects are re-validated at every hop.
- Read-only GET, size- and time-capped. No login, no cookies, no
  form filling, no CAPTCHA solving, no buying/booking/sending —
  ever. Consequential follow-ups become *Waiting for your OK*.
- No JavaScript rendering (standard library only): pages that
  build themselves in a browser, or need a login, may read as
  empty. The check says so instead of guessing, and a site that
  blocks bots shows its real answer (e.g. 403).

Where checks run decides when they run: your computer awake, or a
cloud host. Mac asleep = checks sleep, then catch up on wake.
Phone app closed = nothing runs on the phone. That is the honest
shape of a free, no-premium, self-hosted assistant.

## NEAR: long-distance, together

**NEAR** is for two people in two places, consent first: plan a
date (idea generator by mood, both cities' times, countdown, and a
reminder), watch together (film queue, votes, tonight's pick,
countdown press-play on call with your own accounts), play
together (would-you-rather, word chain, and create-your-own quiz
games), and a daily prompt you both answer. Say "date idea",
"daily prompt" or "would you rather" while talking.

Honest shape: both phones see the same NEAR when they use the
same Aanvi address and profile, or when the data file moves
between them. There is no location tracking, no surveillance and
no account sharing — presence by consent, not by watching.
