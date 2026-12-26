import http.server
import json
import sys
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))

from omarchy_link import config, local_model


class _MockOpenAIHandler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        reply = {
            "choices": [
                {"message": {"role": "assistant", "content": f"ok:{payload.get('model')}:{payload['messages'][-1]['content']}"}}
            ]
        }
        raw = json.dumps(reply).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format, *args):
        pass


class LocalModelTest(unittest.TestCase):
    def test_defaults_off(self):
        self.assertIsNone(config.DEFAULTS["localModelUrl"])
        self.assertIsNone(config.DEFAULTS["localModelName"])

    def test_url_policy(self):
        self.assertTrue(local_model.is_allowed_local_url("http://127.0.0.1:11434"))
        self.assertTrue(local_model.is_allowed_local_url("http://localhost:8080/v1"))
        self.assertTrue(local_model.is_allowed_local_url("http://192.168.1.50:11434"))
        self.assertTrue(local_model.is_allowed_local_url("http://100.80.10.5:11434"))
        self.assertTrue(local_model.is_allowed_local_url("https://box.tail1234.ts.net/v1"))
        self.assertFalse(local_model.is_allowed_local_url("https://api.example.com/v1"))
        self.assertFalse(local_model.is_allowed_local_url("http://8.8.8.8:11434"))
        self.assertFalse(local_model.is_allowed_local_url("file:///etc/passwd"))

    def test_chat_completion_loopback(self):
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _MockOpenAIHandler)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            out = local_model.chat_completion(f"http://127.0.0.1:{port}", "llama3.2", "hello")
            self.assertEqual(out, "ok:llama3.2:hello")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_refuses_public_url(self):
        with self.assertRaises(ValueError):
            local_model.chat_completion("https://8.8.8.8", "llama3.2", "hello")


if __name__ == "__main__":
    unittest.main()
