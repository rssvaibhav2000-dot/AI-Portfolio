"""NEAR partner invite: link joins two profiles to one shared NEAR."""
import json
import threading
import unittest
import urllib.error
import urllib.request

import server
from aanvi.agent import Aanvi
from integrations import ProfileStore
from ui import INDEX_HTML


def call(base, path, data, token=None):
    req = urllib.request.Request(
        base + path, data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json",
                 **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


class TestNearInvite(unittest.TestCase):
    def setUp(self):
        self.profiles = ProfileStore()
        self.srv = server.make_server(
            "127.0.0.1", 0, agent=Aanvi(":memory:"),
            profiles=self.profiles)
        self.thread = threading.Thread(
            target=self.srv.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def register(self, name):
        status, body = call(self.base, "/api/auth", {
            "action": "register", "username": name,
            "password": "password123", "display_name": name.title()})
        self.assertEqual(status, 200, body)
        return body["token"]

    def test_partner_joins_and_shares_same_near(self):
        owner = self.register("vaibhav")
        partner = self.register("partner1")
        status, body = call(self.base, "/api/near", {
            "action": "invite_create", "person": "Partner"}, owner)
        self.assertEqual(status, 200, body)
        code = body["invite"]["code"]
        self.assertTrue(code)
        # Partner joins explicitly; consent turns on for Partner.
        status, body = call(self.base, "/api/near", {
            "action": "invite_accept", "code": code}, partner)
        self.assertEqual(status, 200, body)
        self.assertEqual(body["joined"]["owner"], "vaibhav")
        self.assertTrue(body["near"]["consent"]["Partner"])
        # Partner writes; owner sees it in the same NEAR.
        status, body = call(self.base, "/api/near", {
            "action": "share", "person": "Partner", "kind": "note",
            "text": "Sunset call Saturday"}, partner)
        self.assertTrue(body["shared"], body)
        status, body = call(self.base, "/api/near",
                            {"action": "state"}, owner)
        texts = [i["text"] for i in body["near"]["items"]]
        self.assertIn("Sunset call Saturday", texts)
        self.assertEqual(body["links"]["members"][0]["member"],
                         "partner1")
        # Single-use: the same code never works again.
        third = self.register("third1")
        status, body = call(self.base, "/api/near", {
            "action": "invite_accept", "code": code}, third)
        self.assertEqual(status, 400)
        self.assertIn("already used", body["error"])
        # Owner removes partner: link and consent both end.
        status, body = call(self.base, "/api/near", {
            "action": "invite_revoke", "member": "partner1"}, owner)
        self.assertEqual(status, 200, body)
        self.assertFalse(body["near"]["consent"]["Partner"])
        status, body = call(self.base, "/api/near",
                            {"action": "state"}, partner)
        self.assertIsNone(body["links"]["joined"])
        self.assertNotIn("Sunset call Saturday",
                         [i["text"] for i in body["near"]["items"]])

    def test_guest_cannot_invite_and_own_link_refused(self):
        status, body = call(self.base, "/api/near", {
            "action": "invite_create", "person": "Partner"})
        self.assertEqual(status, 400)
        self.assertIn("create your profile", body["error"])
        owner = self.register("owner1")
        _, body = call(self.base, "/api/near", {
            "action": "invite_create", "person": "Partner"}, owner)
        status, body = call(self.base, "/api/near", {
            "action": "invite_accept",
            "code": body["invite"]["code"]}, owner)
        self.assertEqual(status, 400)
        self.assertIn("your own invite", body["error"])

    def test_expired_invite_refused(self):
        store = ProfileStore()
        invite = store.create_near_invite("owner1", "Partner")
        store.db.execute("UPDATE near_invites SET expires = 0")
        store.db.commit()
        with self.assertRaises(ValueError) as ctx:
            store.accept_near_invite(invite["code"], "partner1")
        self.assertIn("expired", str(ctx.exception))
        # Codes are never stored in plain text.
        rows = store.db.execute(
            "SELECT code_hash FROM near_invites").fetchall()
        self.assertNotIn(invite["code"], [r[0] for r in rows])

    def test_ui_has_invite_and_join(self):
        for marker in ("Invite my partner", "near_invite",
                       "Join our NEAR", "Copy link",
                       "aanvi-near-invite"):
            self.assertIn(marker, INDEX_HTML)


if __name__ == "__main__":
    unittest.main()
