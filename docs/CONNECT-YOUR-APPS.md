# Connect your apps to Aanvi

Open Aanvi → **APPS** tab → tap **Connect** on the app you want.
That is the whole idea. This page explains the one honest catch.

## What connects, and how

| App | How | Free? |
|---|---|---|
| Gmail, Google Calendar, Drive, Docs | Sign in with Google | Yes |
| Outlook | Sign in with Microsoft | Yes |
| Canva, Zoom | Sign in | Yes, your own account |
| Instagram, Facebook | Sign in, or paste a key | Yes, Meta's rules apply |
| Notion, GitHub, Tailscale, Gumroad | Paste one key | Yes |
| DeepL | Paste one key | Free plan included |
| ChatGPT (OpenAI) | Paste one key | **No — pay per use.** ChatGPT Plus does not include this |
| Any other app | Paste its address + key | Depends on the app |

Everything is **read-only**: recent mail, what is coming up, recent
files, your designs, your products. Aanvi never sends, posts, pays
or deletes through a connection.

## The one catch, in plain words

Hosted apps (the kind with a company server) register themselves
once with Google/Microsoft/etc., so their Connect button is pure
sign-in. Aanvi is free and runs on *your* device — there is no
Aanvi server and no shared secret to register with, and shipping
someone else's secret inside the code would be both broken and
dishonest.

So for sign-in apps you do a **one-time, ~3-minute setup**: the
APPS tab gives you numbered steps, a button that opens the right
page, and the exact address to paste where it asks for a
"redirect address". You copy two codes back into Aanvi. After
that, Connect is one tap and a normal sign-in, forever, on every
device where you repeat the paste (the codes are yours).

Key apps skip even that: make a key in the app, paste it, done.

## Where your keys live

- Only on this device, in `data/connectors-<your profile>.json`,
  readable only by your user account.
- Never shown back in the page, never sent anywhere except to the
  app itself when Aanvi reads for you.
- **Disconnect** deletes the key here. For a full cut, also remove
  Aanvi in that app's own settings (connected apps / API keys).
- Guest and each profile have separate connections.
- If you run Aanvi on a free cloud host, your keys live on that
  host — use a strong profile password and HTTPS, and prefer
  read-only keys (which is all Aanvi asks for anyway).

## Limits worth knowing

- **Instagram** needs a Business or Creator account linked to a
  Facebook Page; personal accounts cannot connect at all. Meta
  reviews apps before *other people* can use yours — your own
  account works immediately.
- **Canva / Zoom**: fine for your own account; sharing with others
  needs their review.
- **Notion** only sees pages you explicitly share with the
  integration.
- **Tailscale** keys expire (90 days max) — reconnect when one does.
- **Outlook** work/school accounts may need an admin's approval.
- **DeepL** free plan has a monthly character limit.
- **ChatGPT** API use is billed by OpenAI per use. The free local
  helper (PROFILE → Smarter answers, Ollama) needs no key.
