import base64
import io
import json
import os
import sqlite3
import tempfile
import unittest

from backup import (BackupManager, FileStore, TursoStore, decrypt_blob,
                    encrypt_blob, restore_snapshot, snapshot_data_dir)
from server import handle_api, make_server
from integrations import ProfileStore
from aanvi.agent import Aanvi

KEY = "test backup passphrase long enough"


class CryptoTest(unittest.TestCase):
    def test_roundtrip_and_tamper_and_wrong_key(self):
        blob = encrypt_blob(b"secret memories", KEY)
        self.assertNotIn(b"secret", blob)
        self.assertEqual(decrypt_blob(blob, KEY), b"secret memories")
        with self.assertRaises(ValueError):
            decrypt_blob(blob, "wrong passphrase long enough")
        bad = bytearray(blob)
        bad[40] ^= 1
        with self.assertRaises(ValueError):
            decrypt_blob(bytes(bad), KEY)

    def test_short_key_refused(self):
        with self.assertRaises(ValueError):
            encrypt_blob(b"x", "short")


class SnapshotTest(unittest.TestCase):
    def test_snapshot_restore_and_traversal_blocked(self):
        with tempfile.TemporaryDirectory() as src, \
                tempfile.TemporaryDirectory() as dst:
            db = sqlite3.connect(os.path.join(src, "profiles.db"))
            db.execute("CREATE TABLE t(v TEXT)")
            db.execute("INSERT INTO t VALUES('kept')")
            db.commit()
            db.close()
            with open(os.path.join(src, "brains-a.json"), "w") as fh:
                fh.write('{"k": 1}')
            with open(os.path.join(src, "ignore.txt"), "w") as fh:
                fh.write("no")
            payload = snapshot_data_dir(src)
            restored = restore_snapshot(dst, payload)
            self.assertEqual(sorted(restored),
                             ["brains-a.json", "profiles.db"])
            check = sqlite3.connect(os.path.join(dst, "profiles.db"))
            self.assertEqual(
                check.execute("SELECT v FROM t").fetchone()[0], "kept")
            check.close()

    def test_manager_restore_only_when_empty(self):
        with tempfile.TemporaryDirectory() as root:
            data = os.path.join(root, "data")
            os.makedirs(data)
            with open(os.path.join(data, "a.json"), "w") as fh:
                fh.write("{}")
            manager = BackupManager(
                FileStore(os.path.join(root, "bk.bin")), KEY, data)
            self.assertTrue(manager.backup_now()["ok"])
            # Live data present: restore must not overwrite.
            with open(os.path.join(data, "a.json"), "w") as fh:
                fh.write('{"live": true}')
            self.assertFalse(manager.restore_if_empty())
            os.unlink(os.path.join(data, "a.json"))
            self.assertTrue(manager.restore_if_empty())
            with open(os.path.join(data, "a.json")) as fh:
                self.assertEqual(fh.read(), "{}")
            self.assertNotIn(KEY, json.dumps(manager.status()))


class TursoStoreTest(unittest.TestCase):
    def test_pipeline_shape_and_blob_roundtrip(self):
        calls = []
        stored = {}

        def opener(request, timeout=None):
            body = json.loads(request.data.decode())
            calls.append((request.full_url,
                          request.headers.get("Authorization"), body))
            stmt = body["requests"][0]["stmt"]
            if stmt["sql"].startswith("INSERT"):
                stored["blob"] = base64.b64decode(
                    stmt["args"][0]["base64"])
                result = {"cols": [], "rows": []}
            elif stmt["sql"].startswith("SELECT"):
                result = {"cols": [{"name": "blob"}], "rows": [[
                    {"type": "blob", "base64": base64.b64encode(
                        stored["blob"]).decode()}]]}
            else:
                result = {"cols": [], "rows": []}
            payload = {"results": [
                {"type": "ok",
                 "response": {"type": "execute", "result": result}},
                {"type": "ok", "response": {"type": "close"}}]}
            return io.BytesIO(json.dumps(payload).encode())

        store = TursoStore("libsql://aanvi-org.turso.io", "tok",
                           opener=opener)
        store.put(b"ciphertext")
        self.assertEqual(store.get(), b"ciphertext")
        self.assertTrue(calls[0][0].endswith("/v2/pipeline"))
        self.assertEqual(calls[0][1], "Bearer tok")


class ServerBackupTest(unittest.TestCase):
    def test_startup_restore_brings_profile_back(self):
        with tempfile.TemporaryDirectory() as root:
            data = os.path.join(root, "data")
            os.makedirs(data)
            profiles = ProfileStore(os.path.join(data, "profiles.db"))
            profiles.register("vaibhav", "password123", "Vaibhav")
            profiles.close()
            manager = BackupManager(
                FileStore(os.path.join(root, "bk.bin")), KEY, data)
            self.assertTrue(manager.backup_now()["ok"])
            # Host loses the disk.
            for name in os.listdir(data):
                os.unlink(os.path.join(data, name))
            server = make_server(port=0, data_dir=data, backup=manager)
            try:
                self.assertTrue(manager.restored_on_start)
            finally:
                server.server_close()
            back = ProfileStore(os.path.join(data, "profiles.db"))
            self.assertEqual(
                back.login("vaibhav", "password123")
                ["profile"]["username"], "vaibhav")
            back.close()

    def test_backup_api_status_hides_key(self):
        with tempfile.TemporaryDirectory() as root:
            manager = BackupManager(
                FileStore(os.path.join(root, "bk.bin")), KEY, root)
            result = handle_api(Aanvi(":memory:"), "/api/backup",
                                {"action": "status"},
                                {"backup": manager})
            self.assertTrue(result["backup"]["on"])
            self.assertNotIn(KEY, json.dumps(result))
            off = handle_api(Aanvi(":memory:"), "/api/backup",
                             {"action": "status"}, {})
            self.assertFalse(off["backup"]["on"])


if __name__ == "__main__":
    unittest.main()
