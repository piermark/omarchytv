import base64, hashlib, json, os, socket, stat, sys, tempfile, threading, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))
from omarchy_tv import native, wsclient


class FakeConn:
    """A scripted TV socket: `answer(sent_msg)` returns the messages the TV sends back."""
    def __init__(self, answer, fingerprint="ab" * 32):
        self.answer, self.fingerprint, self.sent, self.queue = answer, fingerprint, [], []
        self.sock = mock.Mock()
        self.closed = False

    def send_text(self, t):
        self.sent.append(t)
        self.queue += self.answer(t)

    def recv(self):
        if not self.queue:
            raise wsclient.WsError("closed")
        return json.dumps(self.queue.pop(0))

    def close(self):
        self.closed = True


def lg_tv(log, refuse=()):
    pointer = []
    def dial(url, timeout=8, origin=None, pin=""):
        log.append(("dial", url, pin))
        if "pointer" in url:
            c = FakeConn(lambda t: [])
            pointer.append(c)
            return c
        def answer(t):
            m = json.loads(t)
            if m["type"] == "register":
                return [{"type": "response", "id": "reg0", "payload": {"pairingType": "PROMPT", "returnValue": True}},
                        {"type": "registered", "id": "reg0", "payload": {"client-key": "lg-key-123"}}]
            uri = m["uri"]
            if uri.rsplit("/", 1)[-1] in refuse:
                return [{"type": "error", "id": m["id"], "error": "401 insufficient permissions"}]
            if uri.endswith("getPointerInputSocket"):
                return [{"type": "response", "id": m["id"], "payload": {"returnValue": True, "socketPath": "wss://tv.local:3001/resources/x/netinput.pointer.sock"}}]
            if uri.endswith("listLaunchPoints"):
                return [{"type": "response", "id": m["id"], "payload": {"returnValue": True, "launchPoints": [{"id": "netflix", "title": "Netflix"}]}}]
            return [{"type": "response", "id": m["id"], "payload": {"returnValue": True}}]
        c = FakeConn(answer)
        log.append(c)
        return c
    return dial, pointer


class Native(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = mock.patch.object(native, "STORE", Path(self.tmp.name) / "native-remote.json")
        self.p.start()

    def tearDown(self):
        self.p.stop()
        self.tmp.cleanup()

    def test_lg_pairs_with_the_prompt_and_keeps_the_key_0600(self):
        log = []
        dial, _ = lg_tv(log)
        p = native.pair("lg", "tv.local", dial)
        self.assertEqual(p["kind"], "lg")
        self.assertNotIn("lg-key-123", json.dumps(p))   # never shown
        st = native.load()
        self.assertEqual(st["key"], "lg-key-123")
        self.assertEqual(stat.S_IMODE(os.stat(native.STORE).st_mode), 0o600)
        reg = json.loads(log[1].sent[0])
        self.assertEqual(reg["payload"]["pairingType"], "PROMPT")
        self.assertNotIn("signed", reg["payload"]["manifest"])   # no borrowed signature

    def test_lg_keys_go_through_the_pointer_socket(self):
        log = []
        dial, pointer = lg_tv(log)
        native.pair("lg", "tv.local", dial)
        native.call("key", "up", dial=dial)
        self.assertEqual(pointer[0].sent, ["type:button\nname:UP\n\n"])
        main = [x for x in log if isinstance(x, FakeConn)][-1]
        self.assertEqual(json.loads(main.sent[0])["payload"]["client-key"], "lg-key-123")   # reuses the key
        self.assertTrue(any(x[0] == "dial" and x[2] == "ab" * 32 for x in log if isinstance(x, tuple)))   # pinned

    def test_lg_apps_launch_channel_text(self):
        log = []
        dial, _ = lg_tv(log)
        native.pair("lg", "tv.local", dial)
        self.assertEqual(native.call("apps", dial=dial), [{"id": "netflix", "label": "Netflix"}])
        native.call("launch", "netflix", dial=dial)
        self.assertEqual(json.loads(log[-1].sent[1])["uri"], "ssap://system.launcher/launch")
        native.call("channel", 1, dial=dial)
        self.assertEqual(json.loads(log[-1].sent[1])["uri"], "ssap://tv/channelUp")
        native.call("text", "  breaking   bad ", enter=True, dial=dial)
        sent = [json.loads(x) for x in log[-1].sent[1:]]
        self.assertEqual(sent[0]["payload"], {"text": "breaking bad", "replace": 0})
        self.assertEqual(sent[1]["uri"], "ssap://com.webos.service.ime/sendEnterKey")

    def test_lg_refused_permission_is_an_error_not_a_crash(self):
        log = []
        dial, _ = lg_tv(log, refuse=("channelUp",))
        native.pair("lg", "tv.local", dial)
        with self.assertRaises(native.NativeError) as e:
            native.call("channel", 1, dial=dial)
        self.assertIn("insufficient permissions", str(e.exception))

    def test_samsung_pairs_and_sends_keys(self):
        conns = []
        def dial(url, timeout=8, origin=None, pin=""):
            conns.append((url, pin))
            def answer(t):
                m = json.loads(t)
                if m["params"].get("event") == "ed.installedApp.get":
                    return [{"event": "ed.installedApp.get", "data": {"data": [{"appId": "111299001912", "name": "YouTube"}]}}]
                return []
            c = FakeConn(answer)
            c.queue.append({"event": "ms.channel.connect", "data": {"token": "sam-tok-9"} if "token=" not in url else {}})
            conns.append(c)
            return c
        native.pair("samsung", "tv.local", dial)
        self.assertEqual(native.load()["token"], "sam-tok-9")
        native.call("key", "channel_up", dial=dial)
        self.assertIn("token=sam-tok-9", conns[-2][0])
        self.assertEqual(json.loads(conns[-1].sent[0])["params"]["DataOfCmd"], "KEY_CHUP")
        self.assertEqual(native.call("apps", dial=dial), [{"id": "111299001912", "label": "YouTube"}])
        native.call("text", "hello", dial=dial)
        self.assertEqual(base64.b64decode(json.loads(conns[-1].sent[0])["params"]["Cmd"]).decode(), "hello")

    def test_samsung_denied(self):
        def dial(url, timeout=8, origin=None, pin=""):
            c = FakeConn(lambda t: [])
            c.queue.append({"event": "ms.channel.unauthorized"})
            return c
        with self.assertRaises(native.NativeError):
            native.pair("samsung", "tv.local", dial)
        self.assertEqual(native.load(), {})

    def test_bad_input(self):
        for bad in ("tv.local;rm", "", "a b"):
            with self.assertRaises(native.NativeError):
                native.check_host(bad)
        native.save({"kind": "lg", "host": "tv.local", "key": "k"})
        with self.assertRaises(native.NativeError):
            native.call("key", "power", dial=lambda *a, **k: None)
        with self.assertRaises(native.NativeError):
            native.call("launch", "x; reboot", dial=lambda *a, **k: None)
        self.assertEqual(native.run([], say=lambda s: None), 2)
        self.assertEqual(native.run(["pair", "--lg"], say=lambda s: None), 2)


class BridgeRoutes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = mock.patch.object(native, "STORE", Path(self.tmp.name) / "native-remote.json")
        self.p.start()

    def tearDown(self):
        self.p.stop()
        self.tmp.cleanup()

    def test_the_bridge_forwards_to_the_paired_tv(self):
        from omarchy_tv import ai_bridge
        log = []
        dial, pointer = lg_tv(log)
        self.assertEqual(ai_bridge.native_route("GET", "/v1/native", {}, dial), (200, {"paired": False}))
        self.assertEqual(ai_bridge.native_route("POST", "/v1/native/key", {"key": "up"}, dial)[0], 409)   # not paired
        st, out = ai_bridge.native_route("POST", "/v1/native/pair", {"kind": "lg", "host": "tv.local"}, dial)
        self.assertEqual(st, 200)
        self.assertNotIn("lg-key", json.dumps(out))
        self.assertIn("key:up", ai_bridge.native_route("GET", "/v1/native", {}, dial)[1]["capabilities"])
        self.assertEqual(ai_bridge.native_route("POST", "/v1/native/key", {"key": "select"}, dial), (200, {"ok": True}))
        self.assertEqual(pointer[-1].sent, ["type:button\nname:ENTER\n\n"])
        self.assertEqual(ai_bridge.native_route("GET", "/v1/native/apps", {}, dial)[1]["apps"][0]["label"], "Netflix")
        self.assertEqual(ai_bridge.native_route("POST", "/v1/native/key", {"key": "power"}, dial)[0], 400)
        self.assertEqual(ai_bridge.native_route("POST", "/v1/native/pair", {"kind": "sony", "host": "tv.local"}, dial)[0], 400)
        self.assertEqual(ai_bridge.native_route("POST", "/v1/native/forget", {}, dial)[0], 200)
        self.assertFalse(native.load())


class WsClient(unittest.TestCase):
    def test_handshake_and_text_against_a_local_server(self):
        srv = socket.socket(); srv.bind(("127.0.0.1", 0)); srv.listen(1)
        port = srv.getsockname()[1]
        def serve():
            c, _ = srv.accept()
            req = b""
            while b"\r\n\r\n" not in req:
                req += c.recv(4096)
            key = [l.split(b":", 1)[1].strip() for l in req.split(b"\r\n") if l.lower().startswith(b"sec-websocket-key")][0]
            acc = base64.b64encode(hashlib.sha1(key + wsclient.GUID.encode()).digest())
            c.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " + acc + b"\r\n\r\n")
            h = c.recv(2); n = h[1] & 0x7F; mask = c.recv(4); data = bytes(b ^ mask[i % 4] for i, b in enumerate(c.recv(n)))
            c.sendall(bytes([0x89, 0]) + bytes([0x81, len(data)]) + data)   # a ping, then the echo
            c.recv(64); c.close()
        threading.Thread(target=serve, daemon=True).start()
        w = wsclient.connect(f"ws://127.0.0.1:{port}")
        w.send_text("hello")
        self.assertEqual(w.recv(), "hello")
        w.close(); srv.close()

    def test_refusals(self):
        with self.assertRaises(wsclient.WsError):
            wsclient.connect("http://tv.local")


if __name__ == "__main__":
    unittest.main()
