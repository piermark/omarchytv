"""2.23.2 (marketplace review #16147): the PC never serves bytes in plaintext unless its user turned that on.

What the TV asks for (media_play), `cast`, `cast --screen`, the TV's screen-mirror request and `console` either go
through the encrypted upload, or are declined with a message, or (only with --serve / "castServe": true) are served
as plain HTTP. Nothing the TV sends can turn the opt-in on."""
import json
import os
import shutil
import sys
import types
import unittest
from unittest import mock

import helpers
from helpers import cli
from mock_tv import MockTV
from omarchy_link import cast, client as link, config, console, media, session


INLINE = types.SimpleNamespace(Thread=lambda target, daemon=None: mock.Mock(start=target))   # runs the handler's worker at once


class Base(unittest.TestCase):
    def setUp(self):
        helpers.reset_pc_state()
        self.files = helpers.TMP / "plainfiles"
        self.files.mkdir(exist_ok=True)

    def tearDown(self):
        helpers.reset_pc_state()

    def tv(self, **kw):
        tv = MockTV(helpers.TMP / f"tv-{self.id().rsplit('.', 1)[-1]}", code="123456", **kw).start()
        self.addCleanup(tv.close)
        cli("pair", f"127.0.0.1:{tv.port}", "--code", tv.code)
        return tv

    def set_config(self, **cfg):
        d = helpers.HOME / ".config/omarchy-link"
        d.mkdir(parents=True, exist_ok=True)
        (d / "config.json").write_text(json.dumps(cfg))

    def session(self, cfg=None):
        p = config.Pairing.load()
        s = session.Session.__new__(session.Session)
        s.cfg, s.log, s.stream = cfg or {}, mock.Mock(), mock.Mock()
        s.client = link.Client(p.tv, p.pc_id, False)
        s._tell_tv = mock.Mock()
        s._decline_media = mock.Mock()
        return s

    def media_file(self, name, size):
        f = self.files / name
        f.write_bytes(b"\x1a\x45\xdf\xa3" + os.urandom(size))
        return f

    def play(self, s, f):
        with mock.patch.object(media, "resolve", return_value=f), mock.patch.object(session, "threading", INLINE):
            s.handle_media_play({"path": f.name})


class TvAsksForAFile(Base):
    def test_default_big_file_is_declined_and_no_port_is_opened(self):
        tv = self.tv(cast_upload_max=1024)
        f = self.media_file("film.mkv", 300_000)
        s = self.session()
        with mock.patch.object(cast, "FileServer", side_effect=AssertionError("a plaintext server was opened")):
            self.play(s, f)
        self.assertEqual(tv.casts, [])
        s._decline_media.assert_called_once()
        self.assertIn("Not played", s._decline_media.call_args[0][1])
        self.assertIn("unencrypted", " ".join(str(c) for c in s.log.call_args_list))

    def test_default_small_file_goes_as_an_encrypted_upload(self):
        tv = self.tv()
        f = self.media_file("clip.mp4", 200_000)
        s = self.session()
        with mock.patch.object(cast, "FileServer", side_effect=AssertionError("a plaintext server was opened")), \
             mock.patch.object(cast, "via_link", wraps=cast.via_link) as via:
            self.play(s, f)
        self.assertFalse(via.call_args[1]["serve_ok"])
        c = tv.casts[-1]
        self.assertIn("file", c)
        self.assertNotIn("url", c)
        s._decline_media.assert_not_called()

    def test_launcher_without_encrypted_uploads_gets_nothing(self):
        tv = self.tv()
        f = self.media_file("clip.mp4", 2000)
        s = self.session()
        caps = {"cast": True, "upload": False, "kinds": list(cast.KINDS), "uploadMax": 0}
        with mock.patch.object(cast, "link_caps", return_value=caps), \
             mock.patch.object(cast, "FileServer", side_effect=AssertionError("a plaintext server was opened")):
            self.play(s, f)
        self.assertEqual(tv.casts, [])
        self.assertIn("Update the TV app", s._decline_media.call_args[0][2])

    def test_a_declined_file_is_explained_in_the_tv_list(self):
        self.tv()
        s = self.session()
        s._decline_media = session.Session._decline_media.__get__(s)
        with mock.patch.object(media, "listing", return_value={"path": "Videos", "dirs": [], "files": []}) as ls:
            s._decline_media("Videos/film.mkv", "Not played: too big.", "why")
        ls.assert_called_once_with("Videos")
        kind, body = s.stream.send.call_args[0]
        self.assertEqual((kind, body["error"], body["errorDetail"], body["path"]), ("media_list", "Not played: too big.", "why", "Videos"))

    def test_opt_in_serves_big_files_only_when_the_pc_user_set_it(self):
        tv = self.tv(cast_upload_max=1024)
        big = self.media_file("film.mkv", 300_000)
        small = self.media_file("tiny.mp4", 100)
        s = self.session({"castServe": True})
        self.play(s, small)
        self.assertIn("file", tv.casts[-1])   # still encrypted: serving is only the fallback for what cannot be uploaded
        self.assertNotIn("url", tv.casts[-1])
        self.play(s, big)
        c = tv.casts[-1]
        self.assertRegex(c["url"], r"^http://127\.0\.0\.1:\d+/cast/")
        self.assertIn("unencrypted", " ".join(str(x) for x in s.log.call_args_list))

    def test_only_a_literal_true_opts_in(self):
        for v in (False, None, 0, "", "false", "no", 1, "yes", [], {}):
            self.assertFalse(cast.plaintext_allowed({"castServe": v}), v)
        self.assertTrue(cast.plaintext_allowed({"castServe": True}))
        self.assertTrue(cast.plaintext_allowed({}, True))
        self.assertFalse(cast.plaintext_allowed({}))
        # the TV cannot reach the setting: media_play data is never read for it
        self.tv()
        s = self.session({})
        with mock.patch.object(cast, "via_link") as via, mock.patch.object(session, "threading", INLINE), \
             mock.patch.object(media, "resolve", return_value=self.media_file("a.mp4", 10)):
            s.handle_media_play({"path": "a.mp4", "castServe": True, "serve_ok": True, "serve": True})
        self.assertFalse(via.call_args[1]["serve_ok"])


class Guards(Base):
    def test_file_server_and_console_refuse_without_opt_in(self):
        f = self.media_file("song.mp3", 100)
        with self.assertRaises(TypeError):
            cast.FileServer("127.0.0.1", "song.mp3", "audio/mpeg", path=str(f))
        for bad in (False, None, "yes", 1):
            with self.assertRaises(cast.CastError) as e:
                cast.FileServer("127.0.0.1", "song.mp3", "audio/mpeg", path=str(f), opt_in=bad)
            self.assertEqual(e.exception.code, "serve_needed")
        with self.assertRaises(TypeError):
            console.serve("127.0.0.1", lambda: "x", "t")
        with self.assertRaises(PermissionError):
            console.serve("127.0.0.1", lambda: "x", "t", opt_in=False)

    def test_screen_mirror_is_refused_by_default(self):
        tv = self.tv()
        self.set_config(screenCommand=[sys.executable, "-c", "pass"])
        r = cli("cast", "--screen", check=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("unencrypted", r.stderr)
        self.assertIn("--serve", r.stderr)
        self.assertEqual(tv.casts, [])

    def test_console_is_refused_by_default(self):
        self.tv()
        log = self.files / "agent.log"
        log.write_text("hello\n")
        r = cli("console", "--file", str(log), check=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("unencrypted", r.stderr)

    def test_tv_screen_mirror_request_is_ignored_without_the_opt_in(self):
        self.tv()
        for cfg in ({}, {"screenMirrorFromTv": "allow"}):
            s = self.session(cfg)
            with mock.patch.object(session.subprocess, "Popen") as po:
                s.handle_screen_mirror("start")
            po.assert_not_called()
            s._tell_tv.assert_called_once()
            self.assertIn("unencrypted", s._tell_tv.call_args[0][0])
        s = self.session({"screenMirrorFromTv": "allow", "castServe": True})
        with mock.patch.object(session.subprocess, "Popen") as po:
            s.handle_screen_mirror("start")
        po.assert_called_once()

    def test_cast_big_file_names_the_encrypted_limit(self):
        tv = self.tv(cast_upload_max=1024)
        f = self.media_file("movie.mp4", 300_000)
        r = cli("cast", "--via", "link", str(f), check=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("over the encrypted link", r.stderr)
        self.assertIn("unencrypted", r.stderr)
        self.assertEqual(tv.casts, [])

    def test_cli_serve_still_uploads_what_fits_encrypted(self):
        tv = self.tv()
        f = self.media_file("small.mp4", 50_000)
        r = cli("cast", "--via", "link", "--serve", "--json", str(f))
        self.assertTrue(json.loads(r.stdout.strip().splitlines()[-1])["ok"])
        self.assertIn("file", tv.casts[-1])
        self.assertNotIn("url", tv.casts[-1])


if __name__ == "__main__":
    unittest.main()
