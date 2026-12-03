"""2.23.2 plugin refresh (marketplace review #16147): the encrypted upload is bounded on the PC's side, not only by the TV's limit.

A file is stat()ed and checked against the PC's own cap (min(SEND_MAX, what the TV accepts)) before a byte is read;
only one upload runs at a time per process (another request is declined at once, never queued or buffered); and the
file is encrypted from disk in 64 KiB chunks, so memory stays at one chunk whatever the file's size."""
import builtins
import os
import threading
import tracemalloc
import unittest
from pathlib import Path
from unittest import mock

import helpers
from test_plaintext_serving import Base, INLINE
from omarchy_link import cast, client as link, crypto, media, session

MiB = 1 << 20


def sparse(path: Path, size: int) -> Path:
    with open(path, "wb") as f:
        f.truncate(size)
    return path


def item_for(path: Path) -> dict:
    return {"kind": "video", "path": str(path), "mime": "video/mp4", "size": path.stat().st_size, "title": path.stem}


class NoRead:
    """While active, the PC-side modules that touch files (cast, client, crypto) cannot open or read one: proves a
    refusal happened before any read. (The mock TV runs in this process, so builtins are left alone.)"""

    def __enter__(self):
        def no(*a, **kw):
            raise AssertionError("a file was opened")
        self.ps = [mock.patch.object(cast, "open", no, create=True), mock.patch.object(crypto, "seal_stream", no)]
        self.ps.append(mock.patch.object(cast.Path, "read_bytes", no))
        self.ps.append(mock.patch.object(cast.Path, "read_text", no))
        for p in self.ps:
            p.start()

    def __exit__(self, *exc):
        for p in self.ps:
            p.stop()


def offline_client(client, upload_max):
    """The TV's status is answered locally, so nothing but the PC's own code runs while NoRead is on."""
    client.status = lambda: {"capabilities": ["cast", "cast-upload", "enc-a256gcm-stream"], "castKinds": list(cast.KINDS),
                             "castUploadMax": upload_max}
    client.caps = {"enc-a256gcm-stream"}
    return client


class SenderSideCap(Base):
    def test_the_pc_cap_applies_even_when_the_tv_accepts_more(self):
        tv = self.tv(cast_upload_max=1 << 30)
        big = sparse(self.files / "huge.mkv", cast.SEND_MAX + 1)
        c = offline_client(link.Client(**self.client_args()), 1 << 30)
        with NoRead(), mock.patch.object(cast, "FileServer", side_effect=AssertionError("plain server")):
            with self.assertRaises(cast.CastError) as cm:
                cast.via_link(c, item_for(big), out=lambda *_: None)
        self.assertEqual(cm.exception.code, "too_large")
        self.assertIn("64 MiB", str(cm.exception))
        self.assertEqual(tv.casts, [])

    def test_the_limit_is_the_smaller_of_the_two(self):
        wire = crypto.stream_wire_len
        for m in (10 * MiB, 64 * MiB, 65552, 65551, 70000, 1024, 0):   # the largest file whose wire size fits the TV's limit
            n = cast.upload_limit({"uploadMax": m})
            self.assertLessEqual(wire(n) if n else 0, m)
            self.assertGreater(wire(n + 1), m)
        self.assertEqual(cast.upload_limit({"uploadMax": 1 << 40}), cast.SEND_MAX)
        self.assertEqual(cast.upload_limit({"uploadMax": 0}), 0)

    def test_a_lowered_pc_cap_declines_before_any_read(self):
        tv = self.tv(cast_upload_max=1 << 30)
        f = sparse(self.files / "a.mp4", 5000)
        c = offline_client(link.Client(**self.client_args()), 1 << 30)
        with mock.patch.object(cast, "SEND_MAX", 4096), NoRead():
            with self.assertRaises(cast.CastError) as cm:
                cast.via_link(c, item_for(f), out=lambda *_: None)
        self.assertEqual(cm.exception.code, "too_large")
        self.assertEqual(tv.casts, [])

    def test_the_size_is_taken_from_stat_now_not_from_the_classified_item(self):
        tv = self.tv(cast_upload_max=1 << 30)
        f = sparse(self.files / "grew.mp4", 100)
        item = item_for(f)
        f.write_bytes(b"x" * (cast.SEND_MAX + 1))   # grew after classify()
        c = offline_client(link.Client(**self.client_args()), 1 << 30)
        with NoRead(), self.assertRaises(cast.CastError) as cm:
            cast.via_link(c, item, out=lambda *_: None)
        self.assertEqual(cm.exception.code, "too_large")
        self.assertEqual(tv.casts, [])

    def test_a_vanished_file_is_a_clean_decline(self):
        self.tv()
        f = sparse(self.files / "gone.mp4", 10)
        item = item_for(f)
        f.unlink()
        with self.assertRaises(cast.CastError) as cm:
            cast.via_link(link.Client(**self.client_args()), item, out=lambda *_: None)
        self.assertEqual(cm.exception.code, "no_such_file")

    def test_the_tvs_limit_counts_the_tags_so_the_edge_is_decided_here_not_by_a_413(self):
        tv = self.tv(cast_upload_max=crypto.stream_wire_len(64 * 1024))   # the TV compares the wire length to this
        f = self.files / "edge.mp4"
        f.write_bytes(os.urandom(64 * 1024))
        cast.via_link(link.Client(**self.client_args()), item_for(f), out=lambda *_: None)   # fits exactly
        self.assertIn("file", tv.casts[-1])
        f.write_bytes(os.urandom(64 * 1024 + 1))
        c = offline_client(link.Client(**self.client_args()), crypto.stream_wire_len(64 * 1024))
        with NoRead(), self.assertRaises(cast.CastError) as cm:   # one byte more: declined, nothing sent
            cast.via_link(c, item_for(f), out=lambda *_: None)
        self.assertEqual(cm.exception.code, "too_large")
        self.assertEqual(len(tv.casts), 1)

    def client_args(self):
        from omarchy_link import config
        p = config.Pairing.load()
        return {"tv": p.tv, "pc_id": p.pc_id, "strict_subnet": False}


class OneUploadAtATime(Base):
    def test_a_second_upload_is_declined_at_once_without_reading(self):
        tv = self.tv()
        f = sparse(self.files / "b.mp4", 1000)
        c = offline_client(link.Client(**self.client_args()), 64 * MiB)
        with cast.upload_slot():
            with NoRead(), self.assertRaises(cast.CastError) as cm:
                cast.via_link(c, item_for(f), out=lambda *_: None)
        self.assertEqual(cm.exception.code, "busy")
        self.assertEqual(tv.casts, [])
        c = link.Client(**self.client_args())
        cast.via_link(c, item_for(f), out=lambda *_: None)   # the slot is free again
        self.assertEqual(len(tv.casts), 1)

    def test_two_threads_only_one_uploads(self):
        self.tv()
        f = self.media_file("c.mp4", 1000)
        entered, release = threading.Event(), threading.Event()
        seen = {"puts": 0}
        real = link.Client.request

        def slow(self_, method, path, *a, **kw):
            if method == "PUT" and path == "/v1/cast/file":
                seen["puts"] += 1
                entered.set()
                release.wait(10)
            return real(self_, method, path, *a, **kw)

        results = {}

        def first():
            try:
                cast.via_link(link.Client(**self.client_args()), item_for(f), out=lambda *_: None)
                results["first"] = "ok"
            except Exception as e:  # noqa: BLE001
                results["first"] = repr(e)

        with mock.patch.object(link.Client, "request", slow):
            t = threading.Thread(target=first)
            t.start()
            self.assertTrue(entered.wait(10))
            with self.assertRaises(cast.CastError) as cm:
                cast.via_link(link.Client(**self.client_args()), item_for(f), out=lambda *_: None)
            self.assertEqual(cm.exception.code, "busy")
            release.set()
            t.join(20)
        self.assertEqual(results["first"], "ok")
        self.assertEqual(seen["puts"], 1)

    def test_the_slot_is_released_after_a_failed_upload(self):
        self.tv()
        f = self.media_file("d.mp4", 1000)
        c = link.Client(**self.client_args())
        with mock.patch.object(link.Client, "request", side_effect=link.LinkError("boom")):
            with self.assertRaises(link.LinkError):
                cast.via_link(c, item_for(f), out=lambda *_: None)
        with cast.upload_slot():   # would raise busy if the failed upload still held it
            pass

    def test_the_tv_cannot_pile_up_play_workers(self):
        self.tv()
        f = self.media_file("e.mp4", 100)
        s = self.session()
        taken = [session._PLAY_WORKERS.acquire(blocking=False) for _ in range(session.MAX_PLAY_WORKERS)]
        try:
            self.assertTrue(all(taken))
            with mock.patch.object(cast, "via_link") as via:
                self.play(s, f)
            via.assert_not_called()
            self.assertEqual(s._decline_media.call_args[0][1], "Not played: busy")
        finally:
            for _ in taken:
                session._PLAY_WORKERS.release()
        with mock.patch.object(cast, "via_link") as via:   # and a worker frees its place when it ends
            for _ in range(session.MAX_PLAY_WORKERS * 3):
                self.play(s, f)
        self.assertEqual(via.call_count, session.MAX_PLAY_WORKERS * 3)

    def test_a_busy_upload_is_explained_on_the_tv(self):
        self.tv()
        f = self.media_file("g.mp4", 100)
        s = self.session()
        with mock.patch.object(cast, "via_link", side_effect=cast.CastError("busy", "busy")):
            self.play(s, f)
        self.assertEqual(s._decline_media.call_args[0][1], "Not played: busy")

    def client_args(self):
        return SenderSideCap.client_args(self)


class StreamedFromDisk(Base):
    def test_the_wire_bytes_are_the_same_as_for_an_in_memory_body(self):
        f = self.files / "same.bin"
        data = os.urandom(3 * crypto.STREAM_CHUNK + 17)
        f.write_bytes(data)
        a = b"".join(crypto.seal_stream(b"k" * 32, "nonce", str(f), len(data)))
        b = b"".join(crypto.seal_stream(b"k" * 32, "nonce", data, len(data)))
        self.assertEqual(a, b)
        self.assertEqual(len(a), crypto.stream_wire_len(len(data)))

    def test_a_file_of_the_wrong_size_aborts(self):
        self.tv()
        f = self.files / "short.mp4"
        f.write_bytes(b"x" * 1000)
        c = link.Client(**self.client_args())
        for claimed in (1500, 500):
            with self.assertRaises(link.LinkError) as cm:
                c.request("PUT", "/v1/cast/file", raw=link.FileBody(str(f), claimed), content_type="video/mp4")
            self.assertEqual(cm.exception.code, "bad_upload")

    def test_a_file_only_goes_through_the_streamed_routes(self):
        self.tv()
        c = link.Client(**self.client_args())
        with self.assertRaises(ValueError):
            c.request("PUT", "/v1/wallpaper", raw=link.FileBody("/dev/null", 0), content_type="image/jpeg")

    def test_memory_stays_at_a_few_chunks_for_a_large_file(self):
        # The request is encrypted and sent through a connection that consumes the body and drops it, so the peak
        # is the PC's own (the in-process mock TV would otherwise buffer the upload and be counted too).
        self.tv()
        size = 48 * MiB
        f = sparse(self.files / "big.mkv", size)
        c = link.Client(**self.client_args())
        c.status = lambda: {"capabilities": ["cast", "cast-upload", "enc-a256gcm-stream"], "castKinds": list(cast.KINDS),
                            "castUploadMax": 64 * MiB}
        c.caps = ["enc-a256gcm-stream"]
        sent = {"n": 0}

        class Sink:
            def request(self, method, path, body=None, headers=None):
                for part in body:   # the generator that reads the file and encrypts it chunk by chunk
                    sent["n"] += len(part)
                    assert len(part) <= crypto.STREAM_CHUNK + crypto.TAG

            def getresponse(self):
                raise OSError("sink: nothing answers")

            def close(self):
                pass

        tracemalloc.start()
        try:
            tracemalloc.reset_peak()
            with mock.patch.object(link, "_conn", lambda *a, **k: Sink()), self.assertRaises(link.LinkError):
                cast.via_link(c, item_for(f), out=lambda *_: None)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertEqual(sent["n"], crypto.stream_wire_len(size))   # the whole file went through the encryptor
        self.assertLess(peak, 2 * MiB, f"peak {peak / MiB:.1f} MiB while encrypting {size // MiB} MiB")

    def test_a_text_card_never_reads_a_whole_file(self):
        f = sparse(self.files / "huge.txt", 200 * MiB)
        tracemalloc.start()
        try:
            tracemalloc.reset_peak()
            self.assertLessEqual(len(cast.classify(str(f))["text"]), cast.TEXT_MAX)
            self.assertLessEqual(len(cast.classify(str(f), kind="text")["text"]), cast.TEXT_MAX)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 1 * MiB)

    def client_args(self):
        return SenderSideCap.client_args(self)


if __name__ == "__main__":
    unittest.main()
