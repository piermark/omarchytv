import json
import unittest

import helpers  # noqa: F401
from omarchy_link import crypto as c

import make_vectors


class SpakeTest(unittest.TestCase):
    def test_group(self):
        self.assertEqual(pow(c.G, c.Q, c.P), 1)
        for e in (c.M, c.N):
            self.assertEqual(pow(e, c.Q, c.P), 1)
            self.assertNotIn(e, (1, c.P - 1))

    def test_same_code_agrees(self):
        a = c.PcPairing("042042", "pcpcpcpcpc")
        b = c.TvPairing("042042", "tvtv", "pcpcpcpcpc", a.message())
        k = a.finish("tvtv", b.message())
        self.assertEqual(k.token, b.keys.token)
        self.assertEqual(k.confirm_pc, b.keys.confirm_pc)
        self.assertEqual(k.confirm_tv, b.keys.confirm_tv)
        self.assertEqual(len(k.token), 32)

    def test_wrong_code_disagrees(self):
        a = c.PcPairing("111111", "pcpcpcpcpc")
        b = c.TvPairing("111112", "tvtv", "pcpcpcpcpc", a.message())
        k = a.finish("tvtv", b.message())
        self.assertNotEqual(k.confirm_pc, b.keys.confirm_pc)
        self.assertNotEqual(k.token, b.keys.token)

    def test_identity_binding(self):
        a = c.PcPairing("111111", "pcpcpcpcpc")
        b = c.TvPairing("111111", "tvtv", "pcpcpcpcpc", a.message())
        self.assertNotEqual(a.finish("other-tv", b.message()).token, b.keys.token)

    def test_rejects_small_subgroup_and_junk(self):
        for bad in (0, 1, c.P - 1, c.P, c.P - 4):  # -4 is a non-residue (p = 3 mod 4)
            with self.assertRaises(ValueError):
                c.parse_element(bad.to_bytes(256, "big") if bad < 1 << 2048 else b"\xff" * 256)
        with self.assertRaises(ValueError):
            c.parse_element(b"\x01" * 255)

    def test_code_format(self):
        for bad in ("12345", "1234567", "12a456", ""):
            with self.assertRaises(ValueError):
                c.code_scalar(bad)
        self.assertEqual(c.code_scalar("123 456"), c.code_scalar("123456"))

    def test_vectors_file_is_current(self):
        with open(helpers.ROOT / "docs/vectors.json") as f:
            self.assertEqual(json.load(f), make_vectors.vectors())


class AuthTest(unittest.TestCase):
    def test_sign_parse(self):
        auth, nonce = c.sign_request(b"k" * 32, "pc1abcdef", "PUT", "/v1/theme", b"{}", 1700000000)
        f = c.parse_authorization(auth)
        self.assertEqual(f["pc"], "pc1abcdef")
        self.assertEqual(f["nonce"], nonce)

    def test_sealed_messages(self):
        key = b"s" * 32
        frame = c.seal_message(key, b'{"seq":1}')
        self.assertEqual(c.open_message(key, frame), b'{"seq":1}')
        mac, _, payload = frame.partition(" ")
        with self.assertRaises(ValueError):
            c.open_message(key, mac + " " + payload.replace("1", "2"))
        with self.assertRaises(ValueError):
            c.open_message(b"x" * 32, frame)


class StreamedUploads(unittest.TestCase):
    """2.23.1: every body is encrypted. PUT /v1/cast/file and PUT /v1/themes/<name> (written to disk as they
    arrive on the TV) go as chunked AES-GCM (A256GCM-STREAM); everything else as one sealed body (A256GCM)."""
    def test_which_bodies_are_sealed(self):
        from unittest import mock
        from omarchy_link import client as link, crypto
        c = link.Client.__new__(link.Client)
        c.host, c.port, c.token, c.pc_id, c.skew = "127.0.0.1", 1, b"k" * 32, "pc", 0
        c.caps = {crypto.ENC_CAP, crypto.ENC_STREAM_CAP}
        sent = []

        class Conn:
            def request(self, method, path, body=None, headers=None):
                body = body if isinstance(body, (bytes, type(None))) else b"".join(body)
                sent.append((path, body, dict(headers)))

            def getresponse(self):
                r = mock.Mock(status=200)
                r.read.return_value = b""
                r.getheader.side_effect = lambda h, d="": d
                return r

            def close(self):
                pass
        with mock.patch.object(link, "_conn", lambda *a: Conn()):
            for method, path, raw in (("PUT", "/v1/cast/file", b"\x89PNG...."), ("PUT", "/v1/themes/tokyo-night", b"PK\x03\x04"),
                                      ("PUT", "/v1/wallpaper", b"\xff\xd8\xff..."), ("POST", "/v1/notify", None)):
                try:
                    c.request(method, path, {"text": "hi"} if raw is None else None, raw=raw)
                except link.LinkError:
                    pass
        alg = {p: h.get(crypto.ENC_HEADER) for p, b, h in sent}
        self.assertEqual(alg, {"/v1/cast/file": crypto.ENC_STREAM_ALG, "/v1/themes/tokyo-night": crypto.ENC_STREAM_ALG,
                               "/v1/wallpaper": crypto.ENC_ALG, "/v1/notify": crypto.ENC_ALG})
        for p, b, h in sent:
            self.assertIn("Authorization", h)   # all signed
            for plain in (b"\x89PNG", b"PK\x03\x04", b"\xff\xd8\xff", b"hi"):
                self.assertNotIn(plain, b)        # none in the clear
        cast = next(b for p, b, h in sent if p == "/v1/cast/file")
        self.assertEqual(len(cast), crypto.stream_wire_len(len(b"\x89PNG....")))


if __name__ == "__main__":
    unittest.main()
