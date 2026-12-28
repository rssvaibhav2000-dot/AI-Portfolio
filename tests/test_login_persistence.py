import json
import os
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

from backup import BackupManager, FileStore
from integrations import ProfileStore
from server import make_server
from ui import INDEX_HTML as PAGE

KEY = "test backup passphrase long enough"


class LoginPersistenceTest(unittest.TestCase):
    def test_username_case_and_spaces_one_profile(self):
        store = ProfileStore()
        made = store.register("  Vaibhav  ", "correct horse", "Vaibhav")
        self.assertEqual(made["profile"]["username"], "vaibhav")
        store.logout(made["token"])
        again = store.login("VAIBHAV ", "correct horse")
        self.assertEqual(again["profile"]["username"], "vaibhav")
        with self.assertRaisesRegex(ValueError, "already taken"):
            store.register("vAiBhAv", "another password")

    def test_old_mixed_case_profile_still_logs_in(self):
        store = ProfileStore()
        # Simulate a profile created before normalisation.
        from integrations import _hash_password
        salt, digest = _hash_password("correct horse")
        store.db.execute(
            "INSERT INTO profiles(username, display_name, language,"
            " salt, digest) VALUES(?,?,?,?,?)",
            ("Vaibhav", "Vaibhav", "en", salt, digest))
        store.db.commit()
        result = store.login("vaibhav", "correct horse")
        self.assertEqual(result["profile"]["username"], "Vaibhav")
        self.assertEqual(
            store.profile_for_token(result["token"])["username"],
            "Vaibhav")

    def test_not_found_vs_wrong_password(self):
        store = ProfileStore()
        store.register("vaibhav", "correct horse")
        with self.assertRaisesRegex(ValueError, "profile not found"):
            store.login("nobody", "correct horse")
        with self.assertRaisesRegex(ValueError, "wrong password"):
            store.login("vaibhav", "wrong password")

    def test_ninety_day_sliding_session(self):
        store = ProfileStore()
        result = store.register("vaibhav", "correct horse")
        self.assertEqual(result["session_days"], 90)
        row = store.db.execute("SELECT expires FROM sessions").fetchone()
        self.assertGreater(row[0] - time.time(), 89 * 86400)
        # Half used: next use renews back to about 90 days.
        store.db.execute("UPDATE sessions SET expires = ?",
                         (time.time() + 10 * 86400,))
        store.db.commit()
        self.assertIsNotNone(store.profile_for_token(result["token"]))
        row = store.db.execute("SELECT expires FROM sessions").fetchone()
        self.assertGreater(row[0] - time.time(), 89 * 86400)

    def test_register_logout_login_after_restart_and_restore(self):
        with tempfile.TemporaryDirectory() as root:
            data = os.path.join(root, "data")
            os.makedirs(data)
            path = os.path.join(data, "profiles.db")
            store = ProfileStore(path)
            made = store.register("Vaibhav", "correct horse", "Vaibhav")
            store.logout(made["token"])
            store.close()
            # Plain restart: same file, login still works.
            store = ProfileStore(path)
            self.assertTrue(store.login("vaibhav", "correct horse"))
            store.close()
            manager = BackupManager(
                FileStore(os.path.join(root, "bk.bin")), KEY, data)
            self.assertTrue(manager.backup_now()["ok"])
            for name in os.listdir(data):
                os.unlink(os.path.join(data, name))
            server = make_server(port=0, data_dir=data, backup=manager)
            try:
                self.assertTrue(manager.restored_on_start)
            finally:
                server.server_close()
            back = ProfileStore(path)
            self.assertEqual(
                back.login("VAIBHAV", "correct horse")
                ["profile"]["username"], "vaibhav")
            back.close()


class ServerLoginTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = os.path.join(self.tmp.name, "data")
        os.makedirs(self.data)
        self.manager = BackupManager(
            FileStore(os.path.join(self.tmp.name, "bk.bin")),
            KEY, self.data)
        self.server = make_server(
            port=0, data_dir=self.data, backup=self.manager,
            require_auth=True)
        self.base = "http://127.0.0.1:%d" % self.server.server_address[1]
        self.thread = threading.Thread(
            target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def post(self, path, payload, token=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        request = urllib.request.Request(
            self.base + path, data=json.dumps(payload).encode(),
            headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return (response.status, json.loads(response.read()),
                        response.headers.get("Set-Cookie"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read()), None

    def test_cookie_backup_and_brain_after_login(self):
        status, data, cookie = self.post("/api/auth", {
            "action": "register", "username": " Vaibhav ",
            "password": "correct horse", "display_name": "Vaibhav"})
        self.assertEqual(status, 200)
        self.assertIn("Max-Age=7776000", cookie)
        self.assertIn("HttpOnly", cookie)
        # Register saved a backup immediately, before any redeploy.
        self.assertTrue(data["backup"]["on"])
        self.assertTrue(data["backup"]["saved_now"])
        self.assertTrue(os.path.exists(
            os.path.join(self.tmp.name, "bk.bin")))
        token = data["token"]
        # Her brain works with the fresh session, no stale guest gate.
        status, brain, _ = self.post(
            "/api/brain", {"action": "status"}, token)
        self.assertEqual(status, 200)
        self.assertIn("providers", brain["brain"])
        status, me, _ = self.post("/api/auth", {"action": "me"}, token)
        self.assertEqual(me["profile"]["username"], "vaibhav")
        self.assertTrue(me["require_auth"])
        self.assertTrue(me["backup"]["on"])
        self.post("/api/auth", {"action": "logout"}, token)
        status, data, _ = self.post("/api/auth", {
            "action": "login", "username": "VAIBHAV",
            "password": "correct horse"})
        self.assertEqual(status, 200)
        status, data, _ = self.post("/api/auth", {
            "action": "login", "username": "ghost",
            "password": "correct horse"})
        self.assertEqual(status, 400)
        self.assertIn("profile not found", data["error"])


class UiLoginTest(unittest.TestCase):
    def test_remember_username_never_password(self):
        self.assertIn("aanvi-username", PAGE)
        self.assertIn("Remember my username on this device", PAGE)
        self.assertIn("Only the username is remembered", PAGE)
        self.assertNotIn("aanvi-password", PAGE)
        self.assertIn('autocapitalize="none"', PAGE)

    def test_session_propagates_to_profile_cards(self):
        # refreshProfile reloads Her brain, backup and persona, and
        # entering PROFILE re-checks the session.
        self.assertIn("refreshBrains().catch", PAGE)
        self.assertIn("refreshBackup().catch", PAGE)
        self.assertIn('id === "profile"', PAGE)
        self.assertIn("window.__requireAuth", PAGE)
        self.assertIn("Log in above first. Then Her brain opens", PAGE)

    def test_backup_off_warning_and_operator_env(self):
        self.assertIn("Automatic backup is off", PAGE)
        self.assertIn("TURSO_DATABASE_URL", PAGE)
        self.assertIn("Never paste those values in this app or in chat",
                      PAGE)


if __name__ == "__main__":
    unittest.main()


class AutomaticBackupTest(unittest.TestCase):
    def test_startup_and_change_save_by_themselves(self):
        with tempfile.TemporaryDirectory() as root:
            data = os.path.join(root, "data")
            os.makedirs(data)
            store = ProfileStore(os.path.join(data, "profiles.db"))
            store.register("vaibhav", "correct horse")
            store.close()
            manager = BackupManager(
                FileStore(os.path.join(root, "bk.bin")), KEY, data,
                debounce=0.05)
            status = manager.status()
            self.assertTrue(status["automatic"])
            self.assertTrue(status["selected"])
            # Startup with existing data: no manual tap.
            self.assertTrue(manager.startup_backup(background=False))
            self.assertTrue(os.path.exists(os.path.join(root, "bk.bin")))
            first = manager.last_backup_at
            self.assertIsNotNone(first)
            # Data change: mark_dirty saves by itself.
            manager.last_backup_at = None
            manager.mark_dirty()
            self.assertTrue(manager.pending)
            deadline = time.time() + 5
            while manager.last_backup_at is None and time.time() < deadline:
                time.sleep(0.05)
            self.assertIsNotNone(manager.last_backup_at)
            self.assertFalse(manager.pending)

    def test_default_local_file_when_only_key_set(self):
        with tempfile.TemporaryDirectory() as root:
            data = os.path.join(root, "data")
            os.makedirs(data)
            manager = BackupManager.from_env(
                data, {"AANVI_BACKUP_KEY": KEY})
            self.assertIsNotNone(manager)
            self.assertEqual(manager.status()["store"], "local-file")
            self.assertFalse(manager.status()["redeploy_safe"])

    def test_ui_selected_by_default_no_manual_button(self):
        self.assertIn('id="oAutoBackup" checked', PAGE)
        self.assertIn('id="pAutoBackup" checked', PAGE)
        self.assertIn("Automatic backup is on", PAGE)
        self.assertIn("aanvi-auto-backup", PAGE)
        self.assertNotIn("Back up now", PAGE)
        self.assertNotIn("backupNow", PAGE)
