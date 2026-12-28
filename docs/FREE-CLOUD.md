# Free cloud: Aanvi awake even when your Mac sleeps

Goal: the same personal Aanvi, reachable from every device, for €0,
with no premium tier. This is achievable — with honest trade-offs.

## Honesty box (read first)

- **Cloud = your data leaves your device.** Memories, tasks and the
  learned profile would live on the host's disk. Only do this if
  you accept that, always use a strong profile password, and keep
  downloading your data file (PROFILE) as your own backup.
- **Some free tiers sleep and may not keep local files.** Keep your
  data file backup. Reimport it if a host restart loses local data.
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

## SnapDeploy route

SnapDeploy is the free host. Live link: https://aanvi-master-ac7b6.containers.snapdeploy.app/
Checked live: health ok, profile first, all 14 modules.

The repo `Dockerfile` is the deploy unit. Keep your data file backup.
Free hosting can sleep and may not keep local files. Turn on the
encrypted automatic backup in [BACKUP.md](BACKUP.md): one free Turso
database, three environment values, restore on startup.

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
| SnapDeploy free | €0 | Live, can sleep when idle | Keep data backup | Cloud host |
