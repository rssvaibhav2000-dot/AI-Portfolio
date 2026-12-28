import json
import os
import stat
import tempfile
import unittest
import urllib.parse

from connectors import CATALOG, ConnectorManager, ConnectorStore

EXPECTED = {"gmail", "calendar", "drive", "docs", "outlook", "notion",
            "github", "canva", "zoom", "instagram", "facebook",
            "tailscale", "deepl", "gumroad", "chatgpt", "custom"}


class FakeHTTP:
    """Canned app answers; records every call."""

    def __init__(self):
        self.calls = []

    def __call__(self, method, url, headers=None, body=None, form=None):
        self.calls.append((method, url, headers or {}, form))
        if "oauth2.googleapis.com/token" in url or \
                "login.microsoftonline.com" in url and "/token" in url:
            assert form["grant_type"] in ("authorization_code",
                                          "refresh_token")
            return 200, {"access_token": "at-1",
                         "refresh_token": "rt-1", "expires_in": 3600}
        if "gmail.googleapis.com" in url and "profile" in url:
            return 200, {"emailAddress": "me@example.com"}
        if "gmail.googleapis.com" in url and "messages?" in url:
            return 200, {"messages": [{"id": "m1"}]}
        if "gmail.googleapis.com" in url:
            return 200, {"payload": {"headers": [
                {"name": "Subject", "value": "Hello"},
                {"name": "From", "value": "a@b.c"}]}}
        if "api.github.com/user/repos" in url:
            return 200, [{"full_name": "me/proj", "private": True}]
        if "api.github.com/user" in url:
            if "bad-key" in (headers or {}).get("Authorization", ""):
                return 401, {"message": "Bad credentials"}
            return 200, {"login": "me"}
        if "api.notion.com/v1/users/me" in url:
            return 200, {"name": "Me"}
        if "api.notion.com/v1/search" in url:
            return 200, {"results": [{"object": "page", "properties": {
                "Name": {"type": "title", "title": [
                    {"plain_text": "Trip plan"}]}}}]}
        if "api-free.deepl.com/v2/usage" in url:
            return 200, {"character_count": 10,
                         "character_limit": 500000}
        if "api-free.deepl.com/v2/translate" in url:
            return 200, {"translations": [{"text": "Guten Morgen"}]}
        if "api.tailscale.com" in url:
            return 200, {"devices": [{"name": "macbook"}]}
        if "api.gumroad.com/v2/user" in url:
            return 200, {"user": {"name": "Me"}}
        if "api.gumroad.com/v2/products" in url:
            return 200, {"products": [{"name": "Book",
                                       "sales_count": 3}]}
        if "api.openai.com/v1/models" in url:
            return 200, {"data": [{"id": "gpt-x"}]}
        if "graph.facebook.com" in url:
            return 200, {"id": "1", "username": "me.ig"}
        return 404, {"error": "nope " + url}


class ConnectorsTest(unittest.TestCase):
    def setUp(self):
        self.http = FakeHTTP()
        self.manager = ConnectorManager(ConnectorStore(), http=self.http)

    def test_catalog_covers_asked_apps_with_honest_limits(self):
        self.assertEqual({c["id"] for c in CATALOG}, EXPECTED)
        for entry in CATALOG:
            self.assertTrue(entry["what"] and entry["free"]
                            and entry["limit"], entry["id"])
        chatgpt = [c for c in CATALOG if c["id"] == "chatgpt"][0]
        self.assertIn("Not free", chatgpt["free"])
        self.assertIn("Plus does not include", chatgpt["limit"])

    def test_status_never_leaks_secrets(self):
        self.manager.connect_key("github", {"token": "ghp_secret123"})
        blob = json.dumps(self.manager.status())
        self.assertNotIn("ghp_secret123", blob)
        app = [a for a in self.manager.status()["apps"]
               if a["id"] == "github"][0]
        self.assertTrue(app["connected"])
        self.assertEqual(app["account"], "me")

    def test_key_connect_probe_and_read(self):
        result = self.manager.connect_key("notion", {"token": "ntn_x"})
        self.assertEqual(result["account"], "Me")
        self.assertEqual(self.manager.try_read("notion")["lines"],
                         ["Trip plan"])
        self.manager.connect_key("github", {"token": "ghp_x"})
        self.assertEqual(self.manager.try_read("github")["lines"],
                         ["me/proj (private)"])

    def test_bad_key_is_refused_and_not_stored(self):
        with self.assertRaises(ValueError):
            self.manager.connect_key("github", {"token": "bad-key"})
        app = [a for a in self.manager.status()["apps"]
               if a["id"] == "github"][0]
        self.assertFalse(app["connected"])

    def test_missing_field_and_custom_https_only(self):
        with self.assertRaises(ValueError):
            self.manager.connect_key("tailscale", {"token": "tskey-x"})
        with self.assertRaises(ValueError):
            self.manager.connect_key(
                "custom", {"base_url": "http://api.example.com",
                           "token": "k"})

    def test_deepl_free_host_and_translate(self):
        self.manager.connect_key("deepl", {"token": "abc:fx"})
        self.assertIn("characters used",
                      self.manager.try_read("deepl")["lines"][0])
        self.assertEqual(
            self.manager.try_read("deepl", "Good morning")["lines"],
            ["Guten Morgen"])
        self.assertTrue(all("api-free.deepl.com" in url
                            for _, url, _, _ in self.http.calls))

    def test_disconnect_deletes(self):
        self.manager.connect_key("gumroad", {"token": "g"})
        self.assertEqual(self.manager.try_read("gumroad")["lines"],
                         ["Book · 3 sales"])
        self.assertTrue(self.manager.disconnect("gumroad")
                        ["disconnected"])
        with self.assertRaises(ValueError):
            self.manager.try_read("gumroad")

    def test_oauth_google_flow(self):
        with self.assertRaises(ValueError):  # codes first
            self.manager.oauth_start_url(
                "gmail", "http://127.0.0.1:8765/cb")
        self.manager.save_app("gmail", "cid", "csecret")
        url = self.manager.oauth_start_url(
            "gmail", "http://127.0.0.1:8765/cb")
        query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        self.assertEqual(query["scope"],
                         ["https://www.googleapis.com/auth/"
                          "gmail.readonly"])
        self.assertEqual(query["access_type"], ["offline"])
        result = self.manager.oauth_callback("code1",
                                             query["state"][0])
        self.assertEqual(result["account"], "me@example.com")
        self.assertEqual(self.manager.try_read("gmail")["lines"],
                         ["Hello — a@b.c"])
        with self.assertRaises(ValueError):  # state is single-use
            self.manager.oauth_callback("code1", query["state"][0])

    def test_oauth_microsoft_pkce_no_secret(self):
        self.manager.save_app("outlook", "cid-only")
        url = self.manager.oauth_start_url(
            "outlook", "http://127.0.0.1:8765/cb")
        query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        self.assertIn("code_challenge", query)
        self.assertEqual(query["code_challenge_method"], ["S256"])

    def test_expired_token_refreshes(self):
        self.manager.save_app("gmail", "cid", "csecret")
        url = self.manager.oauth_start_url("gmail", "http://x/cb")
        state = urllib.parse.parse_qs(
            urllib.parse.urlparse(url).query)["state"][0]
        self.manager.oauth_callback("code1", state)
        record = self.manager.store.get_connection("gmail")
        record["expires_at"] = 0
        self.manager.store.set_connection("gmail", record)
        self.manager.try_read("gmail")
        grants = [form["grant_type"] for _, _, _, form in self.http.calls
                  if form]
        self.assertIn("refresh_token", grants)

    def test_store_file_owner_only_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "connectors-guest.json")
            manager = ConnectorManager(ConnectorStore(path),
                                       http=FakeHTTP())
            manager.connect_key("github", {"token": "ghp_x"})
            mode = stat.S_IMODE(os.stat(path).st_mode)
            self.assertEqual(mode, 0o600)
            again = ConnectorManager(ConnectorStore(path),
                                     http=FakeHTTP())
            app = [a for a in again.status()["apps"]
                   if a["id"] == "github"][0]
            self.assertTrue(app["connected"])


class ConnectorsServerTest(unittest.TestCase):
    def test_apps_tab_and_api(self):
        from server import handle_api, make_server
        from aanvi.agent import Aanvi
        import threading
        import urllib.request
        server = make_server(port=0, agent=Aanvi(":memory:"))
        thread = threading.Thread(target=server.serve_forever,
                                  daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            page = urllib.request.urlopen(
                "http://127.0.0.1:%d/" % port).read().decode()
            self.assertIn('"apps", name:"APPS"', page)
            self.assertIn("connect your other apps", page)
            request = urllib.request.Request(
                "http://127.0.0.1:%d/api/connectors" % port,
                data=json.dumps({"action": "status"}).encode(),
                headers={"Content-Type": "application/json"})
            data = json.loads(urllib.request.urlopen(request).read())
            self.assertEqual(len(data["apps"]), len(CATALOG))
            self.assertFalse(any(a["connected"] for a in data["apps"]))
        finally:
            server.shutdown()


if __name__ == "__main__":
    unittest.main()
