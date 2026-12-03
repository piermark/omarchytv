"""2.23.1 (marketplace security review): the PC never sends anything to the TV in the clear, and its runtime
directory fails closed. Encryption is mandatory (python-cryptography is required, no plaintext fallback);
cast files and theme ZIPs go as chunked AES-256-GCM; event frames are encrypted; tampering is detected."""
import base64
import http.client
import io
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import helpers  # noqa: F401  (isolated HOME, paths)
from mock_tv import MockTV
from omarchy_link import client as link, config, crypto

TOKEN = bytes(range(32))
MARKER = b"TOP-SECRET-MARKER-0123456789"


class Recording(http.client.HTTPConnection):
    """An HTTPConnection that keeps every byte it puts on the wire."""
    wire: list = []

    def send(self, data):
        if hasattr(data, "read"):
            data = data.read()
        Recording.wire.append(bytes(data) if not isinstance(data, str) else data.encode())
        return super().send(data)


def _wire() -> bytes:
    return b"".join(Recording.wire)


class NoPlaintextFallback(unittest.TestCase):
    def test_client_refuses_without_python_cryptography(self):
        tv = {"address": "127.0.0.1", "port": 9, "token": base64.b64encode(TOKEN).decode()}
        with mock.patch.object(crypto, "HAVE_AES", False), mock.patch.object(crypto, "_AESGCM", None):
            with self.assertRaises(link.LinkError) as e:
                link.Client(tv, "pc1", strict_subnet=False)
            self.assertEqual(e.exception.code, "crypto_missing")
            self.assertIn("python-cryptography", str(e.exception))
            with self.assertRaises(link.LinkError) as e:
                link.pair("127.0.0.1", 9, "123456", "pc1", "pc")
            self.assertEqual(e.exception.code, "crypto_missing")

    def test_existing_client_sends_nothing_when_crypto_disappears(self):
        tv = {"address": "127.0.0.1", "port": 9, "token": base64.b64encode(TOKEN).decode()}
        c = link.Client(tv, "pc1", strict_subnet=False)
        c.caps = {crypto.ENC_STREAM_CAP}
        opened = []
        with mock.patch.object(crypto, "HAVE_AES", False), mock.patch.object(crypto, "_AESGCM", None), \
                mock.patch.object(link, "_conn", lambda *a, **k: opened.append(a)):
            for args in (("POST", "/v1/remote/key", {"key": "home"}), ("GET", "/v1/status")):
                with self.assertRaises(link.LinkError):
                    c.request(*args)
            with self.assertRaises(link.LinkError):
                c.request("PUT", "/v1/cast/file", raw=MARKER, content_type="text/plain")
        self.assertEqual(opened, [])   # no connection was even opened

    def test_no_env_switch_turns_it_off(self):
        tv = {"address": "127.0.0.1", "port": 9, "token": base64.b64encode(TOKEN).decode()}
        with mock.patch.dict(os.environ, {"OMARCHY_LINK_ENCRYPT": "0"}):
            c = link.Client(tv, "pc1", strict_subnet=False)
        self.assertFalse(hasattr(c, "encrypt"))


class OverMockTV(unittest.TestCase):
    encryption = "full"

    def setUp(self):
        helpers.reset_pc_state()
        self.tvdir = helpers.TMP / f"sec-{self.id().rsplit('.', 1)[-1]}"
        self.tv = MockTV(self.tvdir, code="123456", encryption=self.encryption).start()
        info = link.pair("127.0.0.1", self.tv.port, self.tv.code, "a1" * 16, "pc")
        self.c = link.Client(info, "a1" * 16, strict_subnet=False)
        Recording.wire = []
        p = mock.patch.object(link, "_conn", lambda h, port, t: Recording(h, port, timeout=t))
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        self.tv.close()


class EncryptedOnTheWire(OverMockTV):
    def test_json_bodies_and_answers_are_encrypted(self):
        self.c.request("PUT", "/v1/office", {"note": MARKER.decode()})
        self.assertEqual(self.tv.office, {"note": MARKER.decode()})   # the TV decrypted it
        self.assertNotIn(MARKER, _wire())
        self.assertEqual(self.tv.wire[-1], ("PUT", "/v1/office", crypto.ENC_ALG))
        st = self.c.status()   # the answer was sealed by the TV and opened here
        self.assertIn(crypto.ENC_STREAM_CAP, st["capabilities"])

    def test_cast_file_upload_is_encrypted_and_arrives_intact(self):
        data = (MARKER + os.urandom(1000)) * 200 + MARKER   # ~200 KiB: four chunks, the last one short
        r = self.c.request("PUT", "/v1/cast/file", raw=data, content_type="video/mp4", timeout=30)
        import hashlib
        self.assertEqual(r["file"], hashlib.sha256(data).hexdigest())
        self.assertEqual((self.tvdir / "internal/cast" / r["file"]).read_bytes(), data)
        wire = _wire()
        self.assertNotIn(MARKER, wire)
        self.assertNotIn(data[:4096], wire)
        self.assertIn(b"X-OTV-Enc: A256GCM-STREAM", wire)
        self.assertEqual(self.tv.wire[-1], ("PUT", "/v1/cast/file", crypto.ENC_STREAM_ALG))

    def test_theme_zip_upload_is_encrypted(self):
        try:
            self.c.request("PUT", "/v1/themes/tokyo-night", raw=b"PK\x03\x04" + MARKER * 100, content_type="application/zip")
        except link.LinkError:
            pass   # the mock has no theme store (404): what matters is what went on the wire
        self.assertNotIn(MARKER, _wire())
        self.assertEqual(self.tv.wire[-1], ("PUT", "/v1/themes/tokyo-night", crypto.ENC_STREAM_ALG))

    def test_upload_from_file_keeps_memory_bounded(self):
        f = helpers.TMP / "big.bin"
        f.write_bytes(MARKER * 20000)   # ~560 KiB, read 64 KiB at a time by seal_stream
        chunks = list(crypto.seal_stream(TOKEN, "n", f, f.stat().st_size))
        self.assertTrue(all(len(c) <= crypto.STREAM_CHUNK + crypto.TAG for c in chunks))
        self.assertEqual(sum(map(len, chunks)), crypto.stream_wire_len(f.stat().st_size))


class OlderLauncherRefused(OverMockTV):
    encryption = "rest"   # 2.13 to 2.23.0: decrypts JSON bodies, writes uploads to disk as they come

    def test_upload_is_refused_before_anything_is_sent(self):
        with self.assertRaises(link.LinkError) as e:
            self.c.request("PUT", "/v1/cast/file", raw=MARKER, content_type="text/plain")
        self.assertEqual(e.exception.code, "enc_required")
        self.assertNotIn(MARKER, _wire())
        self.assertNotIn(("PUT", "/v1/cast/file"), [w[:2] for w in self.tv.wire])

    def test_events_refused(self):
        with self.assertRaises(link.LinkError) as e:
            self.c.events()
        self.assertEqual(e.exception.code, "enc_required")


class PlaintextLauncherRefused(OverMockTV):
    encryption = "none"   # before 2.13

    def setUp(self):
        super().setUp()

    def test_plaintext_answer_is_refused(self):
        with self.assertRaises(link.LinkError) as e:
            self.c.status()
        self.assertEqual(e.exception.code, "enc_required")


class TamperDetection(unittest.TestCase):
    def roundtrip(self, data: bytes, wire: bytes | None = None, nonce: str = "n1", token: bytes = TOKEN) -> bytes:
        wire = wire if wire is not None else b"".join(crypto.seal_stream(TOKEN, "n1", data, len(data)))
        out = io.BytesIO()
        crypto.open_stream(token, nonce, io.BytesIO(wire).read, len(wire), out.write)
        return out.getvalue()

    def test_sizes_round_trip(self):
        for n in (0, 1, crypto.STREAM_CHUNK - 1, crypto.STREAM_CHUNK, crypto.STREAM_CHUNK + 1, 3 * crypto.STREAM_CHUNK):
            data = os.urandom(n)
            wire = b"".join(crypto.seal_stream(TOKEN, "n1", data, n))
            self.assertEqual(len(wire), crypto.stream_wire_len(n))
            self.assertEqual(self.roundtrip(data, wire), data)

    def test_tampering_is_detected(self):
        data = os.urandom(2 * crypto.STREAM_CHUNK + 10)
        wire = b"".join(crypto.seal_stream(TOKEN, "n1", data, len(data)))
        c = crypto.STREAM_CHUNK + crypto.TAG
        flipped = bytearray(wire)
        flipped[c + 5] ^= 1
        cases = {
            "bit flip": bytes(flipped),
            "truncated (last chunk dropped)": wire[:2 * c],
            "truncated (bytes cut)": wire[:-1],
            "chunks swapped": wire[c:2 * c] + wire[:c] + wire[2 * c:],
            "extra bytes": wire + b"\0" * 20,
        }
        for name, bad in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                self.roundtrip(data, bad)
        with self.assertRaises(ValueError):
            self.roundtrip(data, wire, nonce="other-request")   # spliced into another request
        with self.assertRaises(ValueError):
            self.roundtrip(data, wire, token=b"k" * 32)

    def test_exact_multiple_cannot_drop_last_chunk(self):
        data = os.urandom(2 * crypto.STREAM_CHUNK)
        wire = b"".join(crypto.seal_stream(TOKEN, "n1", data, len(data)))
        with self.assertRaises(ValueError):   # the first chunk was sealed as "more", not "last"
            self.roundtrip(data, wire[:crypto.STREAM_CHUNK + crypto.TAG])

    def test_rest_body_and_event_frames(self):
        sealed = bytearray(crypto.seal(TOKEN, "OTV1-E\nn", MARKER))
        sealed[-1] ^= 1
        with self.assertRaises(Exception):
            crypto.unseal(TOKEN, "OTV1-E\nn", bytes(sealed))
        frame = crypto.seal_ws(TOKEN, "tv", b'{"seq":1}')
        self.assertNotIn("seq", frame)
        self.assertEqual(crypto.open_ws(TOKEN, "tv", frame), b'{"seq":1}')
        for bad in (crypto.seal_message(TOKEN, b'{"seq":1}'), frame[:-2] + ("A" if frame[-2] != "A" else "B") + frame[-1]):
            with self.assertRaises(ValueError):
                crypto.open_ws(TOKEN, "tv", bad)
        with self.assertRaises(ValueError):   # a frame cannot be reflected back as the other side's
            crypto.open_ws(TOKEN, "pc", frame)

    def test_tampered_upload_rejected_by_tv(self):
        helpers.reset_pc_state()
        tv = MockTV(helpers.TMP / "sec-tamper", code="123456").start()
        self.addCleanup(tv.close)
        c = link.Client(link.pair("127.0.0.1", tv.port, tv.code, "b2" * 16, "pc"), "b2" * 16, strict_subnet=False)
        c.status()
        real = crypto.seal_stream

        def evil(*a, **k):
            for i, part in enumerate(real(*a, **k)):
                yield part if i else bytes([part[0] ^ 1]) + part[1:]
        with mock.patch.object(crypto, "seal_stream", evil):   # both passes, so the HMAC still matches
            with self.assertRaises(link.LinkError) as e:
                c.request("PUT", "/v1/cast/file", raw=MARKER * 10, content_type="text/plain")
        self.assertEqual(e.exception.code, "bad_enc")


class RuntimeDir(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp(prefix="rt-", dir=helpers.TMP))

    def test_creates_0700(self):
        d = config.ensure_private_dir(self.base / "omarchy-link-x", strict=True)
        st = os.lstat(d)
        self.assertTrue(stat.S_ISDIR(st.st_mode))
        self.assertEqual(stat.S_IMODE(st.st_mode), 0o700)

    def test_tightens_own_loose_dir(self):
        d = self.base / "loose"
        d.mkdir()
        os.chmod(d, 0o777)
        config.ensure_private_dir(d, strict=True)
        self.assertEqual(stat.S_IMODE(os.lstat(d).st_mode), 0o700)

    def test_rejects_symlink(self):
        target = self.base / "attacker"
        target.mkdir()
        os.chmod(target, 0o755)
        link_path = self.base / "omarchy-link-1000"
        link_path.symlink_to(target)
        with self.assertRaises(config.UnsafeRuntimeDir):
            config.ensure_private_dir(link_path, strict=True)
        self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o755)   # not chmod-ed through the link

    def test_rejects_dangling_symlink(self):
        link_path = self.base / "dangling"
        link_path.symlink_to(self.base / "nowhere")
        with self.assertRaises(config.UnsafeRuntimeDir):
            config.ensure_private_dir(link_path, strict=True)
        self.assertFalse((self.base / "nowhere").exists())

    def test_rejects_file(self):
        f = self.base / "file"
        f.write_text("x")
        with self.assertRaises(config.UnsafeRuntimeDir):
            config.ensure_private_dir(f, strict=True)

    def test_rejects_wrong_owner(self):
        d = self.base / "theirs"
        d.mkdir(mode=0o700)
        real = os.lstat

        def lstat(p, *a, **k):
            st = real(p, *a, **k)
            if Path(p) == d:
                return os.stat_result((st.st_mode, st.st_ino, st.st_dev, st.st_nlink, os.getuid() + 1, st.st_gid,
                                       st.st_size, st.st_atime, st.st_mtime, st.st_ctime))
            return st
        with mock.patch.object(config.os, "lstat", lstat):
            with self.assertRaises(config.UnsafeRuntimeDir) as e:
                config.ensure_private_dir(d, strict=True)
        self.assertIn("owned by", str(e.exception))

    def test_runtime_dir_is_strict_by_default(self):
        self.assertTrue(config.RUNTIME_DIR.name.startswith("omarchy-link-"))
        with mock.patch.object(config, "RUNTIME_DIR", self.base / "rt"):
            (self.base / "rt").symlink_to(self.base)
            with self.assertRaises(config.UnsafeRuntimeDir):
                config.ensure_private_dir(config.RUNTIME_DIR)
            with self.assertRaises(config.UnsafeRuntimeDir):
                config.runtime_dir()

    def test_xdg_runtime_dir_used_only_when_private(self):
        good = self.base / "xdg"
        good.mkdir(mode=0o700)
        bad = self.base / "xdg-open"
        bad.mkdir()
        os.chmod(bad, 0o777)
        with mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": str(good)}):
            self.assertEqual(config._runtime_base(), good)
        for v in (str(bad), "relative/dir", str(self.base / "missing")):
            with mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": v}):
                self.assertEqual(config._runtime_base(), Path(tempfile.gettempdir()))

    def test_home_dirs_may_be_symlinked_to_our_own_dir(self):
        real = self.base / "dotfiles-omarchy-link"
        real.mkdir()
        os.chmod(real, 0o755)
        ln = self.base / "cfg"
        ln.symlink_to(real)
        config.ensure_private_dir(ln, strict=False)
        self.assertEqual(stat.S_IMODE(os.stat(real).st_mode), 0o700)

    def test_liftoff_state_is_not_read_from_an_unsafe_dir(self):
        from omarchy_link import liftoff
        rt = self.base / "rt2"
        rt.symlink_to(self.base)
        (self.base / "liftoff.json").write_text('{"name": "forged", "started": 1}')
        with mock.patch.object(config, "RUNTIME_DIR", rt), mock.patch.object(liftoff, "STATE_FILE", rt / "liftoff.json"):
            self.assertIsNone(liftoff.read_state())
            with self.assertRaises(config.UnsafeRuntimeDir):
                liftoff._write({"name": "x"})

    def test_cli_reports_a_refusal_instead_of_a_traceback(self):
        import contextlib
        from omarchy_link import cli
        for exc in (config.UnsafeRuntimeDir("/run/x is a symlink: refusing to use it"), crypto.CryptoUnavailable(crypto.MISSING_AES)):
            err = io.StringIO()
            with mock.patch.object(cli, "cmd_sync", side_effect=exc), contextlib.redirect_stderr(err):
                self.assertEqual(cli.main(["sync-theme"]), 1)
            self.assertIn(str(exc), err.getvalue())


if __name__ == "__main__":
    unittest.main()
