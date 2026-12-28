"""Encrypted automatic backup for hosts with no persistent disk.

SnapDeploy free containers can lose ./data on restart. This module
snapshots the whole data directory (profile hashes, per profile
SQLite, brain and connector settings), encrypts it on this server,
and stores ONE encrypted blob in a free Turso database owned by the
operator. On startup, if the local data directory is empty, the blob
is fetched, decrypted and restored before profiles open.

Privacy shape, plainly:
- Turso only ever sees ciphertext. The key never leaves this server
  and is never in the repo: it comes from the AANVI_BACKUP_KEY
  environment variable set by the operator on the host.
- Encryption is ChaCha20 with HMAC SHA256 (encrypt then MAC),
  key stretched with scrypt from the operator passphrase.
- Users still see only their own profile. Nothing is shared with
  other users. The operator who runs the host can already see data
  in use, so this protects against a leaked backup database, not
  against the operator. Download my data stays the user owned copy.

Enable with environment variables on the host (never in git):
    AANVI_BACKUP_KEY        long random passphrase, operator only
    TURSO_DATABASE_URL      libsql://name-org.turso.io
    TURSO_AUTH_TOKEN        database token from Turso
Or, for a self hosted copy, AANVI_BACKUP_FILE=/path/outside/data.
"""

import base64
import hashlib
import hmac
import io
import json
import os
import secrets
import sqlite3
import struct
import tarfile
import threading
import time
import urllib.error
import urllib.request

MAGIC = b"AANVIBK1"
MAX_BLOB_BYTES = 25 * 1024 * 1024
_ALLOWED_SUFFIXES = (".db", ".json")


# ------------------------------------------------------------- crypto

def _rotl(v, c):
    return ((v << c) | (v >> (32 - c))) & 0xFFFFFFFF


def _quarter(x, a, b, c, d):
    x[a] = (x[a] + x[b]) & 0xFFFFFFFF
    x[d] = _rotl(x[d] ^ x[a], 16)
    x[c] = (x[c] + x[d]) & 0xFFFFFFFF
    x[b] = _rotl(x[b] ^ x[c], 12)
    x[a] = (x[a] + x[b]) & 0xFFFFFFFF
    x[d] = _rotl(x[d] ^ x[a], 8)
    x[c] = (x[c] + x[d]) & 0xFFFFFFFF
    x[b] = _rotl(x[b] ^ x[c], 7)


def _chacha20(key, nonce, data, counter=0):
    constants = b"expand 32-byte k"
    state = list(struct.unpack("<4I", constants)
                 + struct.unpack("<8I", key)
                 + (counter,) + struct.unpack("<3I", nonce))
    out = bytearray()
    for offset in range(0, len(data), 64):
        block = list(state)
        for _ in range(10):
            _quarter(block, 0, 4, 8, 12)
            _quarter(block, 1, 5, 9, 13)
            _quarter(block, 2, 6, 10, 14)
            _quarter(block, 3, 7, 11, 15)
            _quarter(block, 0, 5, 10, 15)
            _quarter(block, 1, 6, 11, 12)
            _quarter(block, 2, 7, 8, 13)
            _quarter(block, 3, 4, 9, 14)
        keystream = struct.pack(
            "<16I", *[((block[i] + state[i]) & 0xFFFFFFFF)
                      for i in range(16)])
        chunk = data[offset:offset + 64]
        out.extend(bytes(a ^ b for a, b in zip(chunk, keystream)))
        state[12] = (state[12] + 1) & 0xFFFFFFFF
    return bytes(out)


def _keys(passphrase, salt):
    material = hashlib.scrypt(
        passphrase.encode(), salt=salt, n=2 ** 14, r=8, p=1,
        dklen=64, maxmem=64 * 1024 * 1024)
    return material[:32], material[32:]


def encrypt_blob(plaintext, passphrase):
    if not passphrase or len(passphrase) < 16:
        raise ValueError("backup key must be at least 16 characters")
    salt, nonce = secrets.token_bytes(16), secrets.token_bytes(12)
    enc_key, mac_key = _keys(passphrase, salt)
    cipher = _chacha20(enc_key, nonce, plaintext)
    header = MAGIC + salt + nonce
    tag = hmac.new(mac_key, header + cipher, hashlib.sha256).digest()
    return header + cipher + tag


def decrypt_blob(blob, passphrase):
    if len(blob) < len(MAGIC) + 16 + 12 + 32 or \
            not blob.startswith(MAGIC):
        raise ValueError("not an Aanvi backup")
    salt = blob[len(MAGIC):len(MAGIC) + 16]
    nonce = blob[len(MAGIC) + 16:len(MAGIC) + 28]
    cipher, tag = blob[len(MAGIC) + 28:-32], blob[-32:]
    enc_key, mac_key = _keys(passphrase, salt)
    expected = hmac.new(mac_key, blob[:-32], hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise ValueError("backup key is wrong or backup is damaged")
    return _chacha20(enc_key, nonce, cipher)


# ----------------------------------------------------------- snapshot

def snapshot_data_dir(data_dir):
    """Consistent tar.gz of the flat data directory, in memory."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name in sorted(os.listdir(data_dir)):
            path = os.path.join(data_dir, name)
            if not os.path.isfile(path) or \
                    not name.endswith(_ALLOWED_SUFFIXES):
                continue
            if name.endswith(".db"):
                # SQLite online backup: a clean copy even mid write.
                tmp = io.BytesIO()
                src = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
                try:
                    dst_path = path + ".bak-tmp"
                    dst = sqlite3.connect(dst_path)
                    try:
                        src.backup(dst)
                    finally:
                        dst.close()
                    with open(dst_path, "rb") as fh:
                        tmp.write(fh.read())
                    os.unlink(dst_path)
                finally:
                    src.close()
                payload = tmp.getvalue()
            else:
                with open(path, "rb") as fh:
                    payload = fh.read()
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            info.mtime = int(time.time())
            info.mode = 0o600
            tar.addfile(info, io.BytesIO(payload))
    data = buffer.getvalue()
    if len(data) > MAX_BLOB_BYTES:
        raise ValueError("data is over the 25 MB backup cap")
    return data


def restore_snapshot(data_dir, payload):
    """Write a snapshot back. Names are basenames only, no traversal."""
    os.makedirs(data_dir, exist_ok=True)
    restored = []
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as tar:
        for member in tar.getmembers():
            name = os.path.basename(member.name)
            if name != member.name or not member.isfile() or \
                    not name.endswith(_ALLOWED_SUFFIXES):
                continue
            extracted = tar.extractfile(member)
            if extracted is None:
                continue
            body = extracted.read(MAX_BLOB_BYTES + 1)
            if len(body) > MAX_BLOB_BYTES:
                raise ValueError("backup file too large")
            target = os.path.join(data_dir, name)
            with open(target + ".restore-tmp", "wb") as fh:
                fh.write(body)
            os.chmod(target + ".restore-tmp", 0o600)
            os.replace(target + ".restore-tmp", target)
            restored.append(name)
    return restored


def data_dir_is_empty(data_dir):
    if not data_dir or not os.path.isdir(data_dir):
        return True
    return not any(name.endswith(_ALLOWED_SUFFIXES)
                   for name in os.listdir(data_dir))


# -------------------------------------------------------------- stores

class TursoStore:
    """One encrypted blob row in a free Turso database, over HTTP."""

    def __init__(self, url, token, timeout=20, opener=None):
        url = (url or "").strip()
        for scheme in ("libsql://", "turso://"):
            if url.startswith(scheme):
                url = "https://" + url[len(scheme):]
        if not url.startswith("https://") or not token:
            raise ValueError("Turso URL and token are required")
        self.url = url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self._opener = opener or urllib.request.urlopen

    def _execute(self, sql, args=()):
        typed = []
        for arg in args:
            if isinstance(arg, bytes):
                typed.append({"type": "blob",
                              "base64": base64.b64encode(arg).decode()})
            elif isinstance(arg, int):
                typed.append({"type": "integer", "value": str(arg)})
            else:
                typed.append({"type": "text", "value": str(arg)})
        body = json.dumps({"requests": [
            {"type": "execute",
             "stmt": {"sql": sql, "args": typed}},
            {"type": "close"}]}).encode()
        request = urllib.request.Request(
            self.url + "/v2/pipeline", data=body, method="POST",
            headers={"Authorization": "Bearer " + self.token,
                     "Content-Type": "application/json"})
        with self._opener(request, timeout=self.timeout) as response:
            payload = json.loads(response.read().decode())
        result = payload["results"][0]
        if result.get("type") != "ok":
            raise RuntimeError("backup store refused the request")
        return result["response"]["result"]

    def _ensure_table(self):
        self._execute(
            "CREATE TABLE IF NOT EXISTS aanvi_backup("
            "id INTEGER PRIMARY KEY, blob BLOB NOT NULL,"
            " updated_at INTEGER NOT NULL)")

    def put(self, blob):
        self._ensure_table()
        self._execute(
            "INSERT INTO aanvi_backup(id, blob, updated_at) "
            "VALUES(1, ?, ?) ON CONFLICT(id) DO UPDATE SET "
            "blob = excluded.blob, updated_at = excluded.updated_at",
            (blob, int(time.time())))

    def get(self):
        self._ensure_table()
        result = self._execute(
            "SELECT blob FROM aanvi_backup WHERE id = 1")
        rows = result.get("rows") or []
        if not rows:
            return None
        cell = rows[0][0]
        if cell.get("type") == "blob":
            return base64.b64decode(cell["base64"])
        return None


class FileStore:
    """Self hosted option: one encrypted file outside the data dir."""

    def __init__(self, path):
        self.path = path

    def put(self, blob):
        folder = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(folder, exist_ok=True)
        with open(self.path + ".tmp", "wb") as fh:
            fh.write(blob)
        os.chmod(self.path + ".tmp", 0o600)
        os.replace(self.path + ".tmp", self.path)

    def get(self):
        try:
            with open(self.path, "rb") as fh:
                return fh.read(MAX_BLOB_BYTES + 1)
        except FileNotFoundError:
            return None


# ------------------------------------------------------------- manager

class BackupManager:
    def __init__(self, store, passphrase, data_dir, debounce=1):
        self.store = store
        self.passphrase = passphrase
        self.data_dir = data_dir
        self.debounce = debounce
        self._lock = threading.Lock()
        self._timer = None
        self.last_backup_at = None
        self.last_error = None
        self.restored_on_start = False
        self.pending = False
        self.kind = "file"

    @classmethod
    def from_env(cls, data_dir, env=None):
        env = os.environ if env is None else env
        passphrase = env.get("AANVI_BACKUP_KEY", "")
        if not passphrase or not data_dir:
            return None
        if env.get("TURSO_DATABASE_URL") and env.get("TURSO_AUTH_TOKEN"):
            store = TursoStore(env["TURSO_DATABASE_URL"],
                               env["TURSO_AUTH_TOKEN"])
            kind = "turso"
        elif env.get("AANVI_BACKUP_FILE"):
            store = FileStore(env["AANVI_BACKUP_FILE"])
            kind = "file"
        else:
            # Automatic by default once a key exists: encrypted file
            # beside the data folder. Turso is the redeploy safe route
            # on a free host; status says which one is active.
            store = FileStore(os.path.join(
                os.path.dirname(os.path.abspath(data_dir)),
                "aanvi-backup.bak"))
            kind = "local-file"
        manager = cls(store, passphrase, data_dir)
        manager.kind = kind
        return manager

    def status(self):
        kind = getattr(self, "kind", "file")
        return {"on": True, "automatic": True, "selected": True,
                "store": kind,
                "redeploy_safe": kind == "turso",
                "pending": self.pending,
                "last_backup_at": self.last_backup_at,
                "restored_on_start": self.restored_on_start,
                "error": self.last_error}

    def restore_if_empty(self):
        """Startup restore. Never overwrites live local data."""
        if not data_dir_is_empty(self.data_dir):
            return False
        try:
            blob = self.store.get()
            if not blob:
                return False
            restored = restore_snapshot(
                self.data_dir, decrypt_blob(blob, self.passphrase))
            self.restored_on_start = bool(restored)
            self.last_error = None
            return self.restored_on_start
        except Exception as exc:  # boot must survive a bad backup
            self.last_error = type(exc).__name__
            return False

    def startup_backup(self, background=True):
        """Automatic save on startup when data already exists."""
        if data_dir_is_empty(self.data_dir):
            return False
        self.pending = True
        if background:
            thread = threading.Thread(
                target=self.backup_now, daemon=True,
                name="aanvi-startup-backup")
            thread.start()
            return True
        return self.backup_now()["ok"]

    def backup_now(self):
        with self._lock:
            if self._timer:
                self._timer.cancel()
                self._timer = None
            self.pending = False
            try:
                blob = encrypt_blob(
                    snapshot_data_dir(self.data_dir), self.passphrase)
                self.store.put(blob)
                self.last_backup_at = int(time.time())
                self.last_error = None
                return {"ok": True, "bytes": len(blob),
                        "at": self.last_backup_at}
            except Exception as exc:
                self.last_error = type(exc).__name__
                return {"ok": False, "error": self.last_error}

    def mark_dirty(self):
        """Automatic backup after a change, coalesced for 1 second."""
        with self._lock:
            self.pending = True
            if self._timer:
                self._timer.cancel()
            self._timer = threading.Timer(self.debounce, self.backup_now)
            self._timer.daemon = True
            self._timer.start()
