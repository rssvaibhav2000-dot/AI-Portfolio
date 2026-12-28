# Backup: so a free host restart cannot erase Aanvi

SnapDeploy free has no persistent disk. A restart can lose `./data`,
which holds profiles and everything each profile shared. This is the
fix that is built in.

## Recommendation: encrypted backup to free Turso

One encrypted snapshot of the whole data folder, saved automatically
after changes settle, restored on startup only when the local data
folder is empty. Live data is never overwritten by a restore.

Why Turso, checked 28 Dec 2026:

| Option | Free, no card | Fit | Catch |
|---|---|---|---|
| **Turso** | 100 databases, 5 GB, 500M rows read, 10M written a month | SQLite native, simple HTTP API, one blob row | Crossing a free limit blocks the database; idle databases may archive, so keep using it |
| Neon | 100 projects, 1 GB each, 100 CU hours, no idle pause | Strong Postgres | Heavier than one blob needs; compute suspends at limit |
| Supabase | 500 MB database, 1 GB files, 2 projects | Full backend | Free projects pause after about 7 idle days |
| Upstash | 250 MB, 500K commands a month, 1 database | Simple REST | Smallest room; idle free databases can be deleted |
| Your Google Drive | Your own Drive space | Data sits in the user account | Needs a Google OAuth client from the operator plus consent from every user, and tokens to guard |

Google Drive in the hidden app folder is the best user owned route
later. It is not the fastest safe fix today because the operator
must first create and verify a Google OAuth client. Turso needs one
free account from the operator and no action from users.

## Privacy, plainly

- The snapshot is encrypted on the Aanvi server before it leaves:
  ChaCha20 plus HMAC SHA256, key stretched with scrypt.
- Turso stores ciphertext only. The key is an environment variable
  on the host, never in this repo, never shown in the app.
- Each user still sees only their own profile. Nothing is shared
  with other users.
- The person who runs the host can see data while Aanvi uses it.
  Encryption protects a leaked backup database. It does not hide
  data from the operator.
- **Download my data** in PROFILE stays the copy the user owns.
  Aanvi now reminds weekly when no download is recorded.

## Exact setup for the operator (about 5 minutes, no card)

1. Create a free account at turso.tech. Do not add a card.
2. Create one database, name it `aanvi-backup`.
3. Copy its URL, like `libsql://aanvi-backup-yourorg.turso.io`.
4. Create a database auth token for that database. Copy it once.
5. Make a long random backup passphrase, 32 characters or more.
   Keep it in a password manager. Losing it loses the backup.
6. On SnapDeploy, open the Aanvi container environment settings and
   add these three values. Never paste them in chat or git:
   - `AANVI_BACKUP_KEY` = the passphrase from step 5
   - `TURSO_DATABASE_URL` = the URL from step 3
   - `TURSO_AUTH_TOKEN` = the token from step 4
7. Redeploy the same container. The link stays the same.
8. Open Aanvi and log in. Automatic backup is selected by default
   and saves itself on profile creation, login, data changes and
   startup. PROFILE shows the last saved time. No button to tap.

After that it is automatic: profile creation and login save
immediately, other changes save automatically after one second,
startup saves existing data by itself, and a
restart with an empty disk restores profiles before login opens.

**Before any redeploy:** check PROFILE, Automatic backup says on
with a recent last saved time. If host storage is not connected
yet, a redeploy can erase every
profile on that host. A profile already lost that way, with no
backup and no downloaded data file, cannot be recovered. Creating
the same username again makes a new empty profile.

## Self hosted alternative

Set `AANVI_BACKUP_KEY` and `AANVI_BACKUP_FILE=/safe/place/aanvi.bak`
instead of the Turso values. Same encryption, one file you control.

## Limits

- Snapshot cap 25 MB. Past that, backup reports an error in PROFILE
  and Download my data is the route until data is trimmed.
- One latest snapshot, not history. A bad save can replace a good
  one, so the weekly download still matters.
- Free tiers change. Check Turso limits before trusting them with
  the only copy of anything.
