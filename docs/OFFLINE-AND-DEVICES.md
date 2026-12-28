# Aanvi on every device, even offline

Free forever. No premium, no account with us, no subscription.
Your Aanvi is *yours*: she learns your name, tone, answer length,
language mix and interests, and that learned profile travels with
your data.

## 1. Install her like an app (2 minutes, each device)

Aanvi is a PWA — a web page that installs like a native app.

1. Start her on your computer:
   ```bash
   git clone https://github.com/rssvaibhav2000-dot/AI-Portfolio.git
   cd AI-Portfolio
   python3 server.py
   ```
2. Open `http://127.0.0.1:8765` in Chrome/Edge/Safari.
3. Browser menu → **Install app** (desktop/Android) or
   **Share → Add to Home Screen** (iPhone/iPad).
4. She now opens full-screen from her own icon, on every device
   where you do this.

## 2. Offline behaviour (honest)

- The app shell is cached, so Aanvi **opens with no network**.
- Anything you type or say to her offline is **kept safe in a queue**
  on that device and runs the moment you are back online. The pill
  in the header tells you: `offline — Aanvi keeps your words safe`,
  then `N waiting to sync`, then `online`.
- Live data (memories, tasks) is never cached by the service
  worker; it comes from your server when reachable.
- Voice: listening uses your browser's speech recognition (Chrome
  may process it on Google's servers — only when you press Speak);
  her speaking voice is your device's own voice, chosen in
  PROFILE → *How Aanvi knows you → Her voice on this device*.
  Feeling changes her pace, pitch and pauses.

## 3. Same Aanvi on phone + laptop + tablet

Pick one — all free:

### A. Home Wi-Fi (simplest)
On the computer that runs Aanvi:
```bash
AANVI_HOST=0.0.0.0 python3 server.py
```
Then on your phone (same Wi-Fi) open `http://<computer-IP>:8765`,
install as above, and log in with your profile.
Only do this on a network you trust, and always use a profile
password — anyone on that Wi-Fi could otherwise open the page.

### B. Tailscale (private, works anywhere, computer must be awake)
[Tailscale](https://tailscale.com) puts your devices on one private
encrypted network. Its free Personal plan is for non-commercial use
(up to 6 users, unlimited personal devices — checked Dec 2026,
verify current terms). Install it on the computer and phone, start
Aanvi with `AANVI_HOST=0.0.0.0`, open the computer's Tailscale
address (`100.x.y.z:8765`) on the phone, install, log in.
If the computer sleeps, Aanvi sleeps with it — queued offline
words still sync when it wakes. For always-on, see FREE-CLOUD.md.

### C. Move by file (no network at all)
PROFILE → **Download my data** on one device, **bring my data in**
on the other. Memories, tasks, lists, shared notes *and what she
has learned about you* merge in; duplicates are skipped, nothing
is erased. Good for travel or a second computer.

### D. Free cloud (always on, even if your Mac sleeps)
See [FREE-CLOUD.md](FREE-CLOUD.md). Read the honesty box there
first: free cloud means your data lives on someone else's computer
and some free tiers wipe local files when they sleep.

## 4. Make her yours from day one

- Say `call me <name>`, `keep answers short`, `be playful`,
  `be calm`, `mix in Telugu` — she notes it and changes how she
  talks, immediately and from then on.
- PROFILE → **How Aanvi knows you** shows everything she learned.
  Change it, or **Forget what she learned** (memories/tasks stay).
- Optional smarter answers: install [Ollama](https://ollama.com),
  `ollama pull llama3.2`, then **Ask smarter**. The model runs on
  your device; her persona prompt (name, tone, interests, memories)
  goes with every question, so answers sound like *your* Aanvi.
  Without it she still answers warmly from memory — no paywall.
