# Free cloud: Aanvi awake even when your Mac sleeps

Goal: the same personal Aanvi, reachable from every device, for €0,
with no premium tier. This is achievable — with honest trade-offs.

## Honesty box (read first)

- **Cloud = your data leaves your device.** Memories, tasks and the
  learned profile would live on the host's disk. Only do this if
  you accept that, always use a strong profile password, and keep
  downloading your data file (PROFILE) as your own backup.
- **Some free tiers sleep and wipe local files.** Render's free web
  service spins down after 15 minutes idle, takes about a minute to
  wake, and *loses local filesystem changes (including SQLite) on
  every spin-down/restart/redeploy* (Render docs, checked Dec 2026:
  https://render.com/docs/free). That makes Render free fine for a
  demo, **wrong for your real Aanvi** unless you re-import your
  data file after each wake.
- **Hugging Face Spaces**: free accounts can no longer create
  Docker/Gradio compute Spaces (paid plan required; static Spaces
  stay free) — checked Dec 2026. Not a free home for this server.
- Free tiers change. Verify current limits before trusting one
  with anything you cannot re-import.

## Recommended free route: Oracle Cloud Always Free

A real small server that stays on, with persistent disk — the only
mainstream free tier that fits a personal always-on Aanvi
(checked Dec 2026; verify before signup):

- Ampere A1 ARM: 2 OCPUs / 12 GB RAM running all month
  (1,500 OCPU-hours + 9,000 GB-hours), home region only.
- 200 GB block/boot storage total, 10 TB outbound/month.
- Caveats: signup needs identity/card verification; capacity in
  some regions is scarce; Oracle may reclaim instances idle for
  7 days (very low CPU/network/memory) — normal daily use of
  Aanvi plus the OS usually stays above that, but keep your data
  file backup anyway. Stay inside the free shapes or trial-end
  rules can disable oversized instances.

### Setup (about 20 minutes, once)

1. Create the Always Free A1 instance (Ubuntu), 2 OCPU / 12 GB,
   in your home region. Save the SSH key.
2. SSH in, then:
   ```bash
   sudo apt update && sudo apt install -y python3 git
   git clone https://github.com/rssvaibhav2000-dot/AI-Portfolio.git
   cd AI-Portfolio
   ```
3. Run her as a service that restarts itself:
   ```bash
   sudo tee /etc/systemd/system/aanvi.service >/dev/null <<'EOF'
   [Unit]
   Description=Aanvi
   After=network.target
   [Service]
   WorkingDirectory=/home/ubuntu/AI-Portfolio
   Environment=AANVI_HOST=127.0.0.1
   Environment=AANVI_PORT=8765
   Environment=AANVI_DATA_DIR=/home/ubuntu/AI-Portfolio/data
   ExecStart=/usr/bin/python3 server.py
   Restart=always
   User=ubuntu
   [Install]
   WantedBy=multi-user.target
   EOF
   sudo systemctl enable --now aanvi
   ```
4. Reach her privately — do **not** expose port 8765 to the whole
   internet. Install Tailscale on the server and your devices
   (free Personal plan, non-commercial), then open
   `http://<server-tailscale-address>:8765` on phone/laptop,
   install the PWA, create your profile, and import your data
   file. Same Aanvi everywhere, Mac asleep or not.
   (Alternative: a reverse proxy with HTTPS + your own domain.
   More moving parts; Tailscale is simpler and private by default.)
5. Optional smarter answers on the server: install Ollama there
   and `ollama pull llama3.2` — 12 GB RAM handles it, still free,
   still no cloud AI bill. Her persona prompt keeps answers
   personal.
6. Back up weekly: PROFILE → **Download my data**, keep the file
   somewhere that is not the server.

## Quick demo route: Render free (data will not persist)

`render.yaml` in this repo deploys the Docker image as a free web
service. Use it to *show* Aanvi, not to live in her: sleep after
15 minutes idle, ~1 minute wake, local data lost on spin-down.
Import your data file after waking if you must.

## Docker anywhere

```bash
docker build -t aanvi .
docker run -p 8765:8765 -v aanvi-data:/app/data aanvi
```
The volume keeps profiles/memories across restarts. Put it behind
Tailscale or HTTPS, never naked on the public internet without a
profile password.

## Which should you choose?

| Route | Cost | Awake when Mac sleeps | Data persists | Private |
|---|---|---|---|---|
| Local + PWA + offline queue | €0 | No (queue syncs later) | Yes, your disk | Most |
| Home Wi-Fi / Tailscale to Mac | €0 | No | Yes, your disk | High |
| Oracle Always Free + Tailscale | €0 | **Yes** | **Yes, server disk** | High, but cloud disk |
| Render free | €0 | Wakes in ~1 min | **No — wiped on sleep** | Cloud disk, demo only |
