import json, threading, unittest, urllib.request, urllib.error
import server as server_mod

def call(base, path, body=None, headers=None):
    req = urllib.request.Request(base+path, method="POST" if body is not None else "GET",
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type":"application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, dict(r.headers), json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw=e.read()
        try: data=json.loads(raw or b"{}")
        except Exception: data={}
        return e.code, dict(e.headers), data

class HostedSecurityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = server_mod.make_server(port=0, require_auth=True)
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        cls.t = threading.Thread(target=cls.srv.serve_forever, daemon=True); cls.t.start()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown()
    def test_guest_api_blocked_when_hosted(self):
        code,_,_=call(self.base,"/api/state",{})
        self.assertEqual(code,401)
        code,_,_=call(self.base,"/command",{"text":"hi"})
        self.assertEqual(code,401)
    def test_profile_then_api_and_headers(self):
        code,headers,data=call(self.base,"/api/auth",{"action":"register","username":"audituser","password":"longenough1"})
        self.assertEqual(code,200)
        self.assertIn("HttpOnly",headers.get("Set-Cookie",""))
        self.assertEqual(headers.get("X-Content-Type-Options"),"nosniff")
        self.assertEqual(headers.get("X-Frame-Options"),"DENY")
        cookie=headers["Set-Cookie"].split(";")[0]
        code,_,_=call(self.base,"/api/state",{},{"Cookie":cookie})
        self.assertEqual(code,200)
    def test_cross_origin_post_blocked(self):
        code,_,_=call(self.base,"/api/state",{},{"Origin":"https://evil.example"})
        self.assertEqual(code,403)
    def test_health_open(self):
        code,headers,_=call(self.base,"/health")
        self.assertEqual(code,200)
        self.assertEqual(headers.get("Referrer-Policy"),"same-origin")
if __name__=="__main__": unittest.main()
