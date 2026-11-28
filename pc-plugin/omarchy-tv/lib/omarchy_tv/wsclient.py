"""A small WebSocket client (RFC 6455) for the TVs' own remote APIs: LG SSAP (ws :3000 / wss :3001) and Samsung's
remote control channel (wss :8002). Standard library only, text frames, client-side masking, ping answered.

TLS: both TVs use a self-signed certificate. The first connection after the TV's own "allow" prompt records the
certificate's SHA-256 (trust on first use); later connections must present the same certificate.
"""
from __future__ import annotations

import base64
import hashlib
import os
import socket
import ssl
import struct
from urllib.parse import urlsplit

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
MAX_FRAME = 4 << 20


class WsError(OSError):
    pass


class Conn:
    def __init__(self, sock, fingerprint: str = ""):
        self.sock = sock
        self.fingerprint = fingerprint   # sha256 hex of the TV's certificate, "" for plain ws
        self.buf = b""

    def _read(self, n: int) -> bytes:
        while len(self.buf) < n:
            d = self.sock.recv(65536)
            if not d:
                raise WsError("closed")
            self.buf += d
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, opcode: int, payload: bytes) -> None:
        n = len(payload)
        head = bytes([0x80 | opcode])
        if n < 126:
            head += bytes([0x80 | n])
        elif n < 65536:
            head += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            head += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def send_text(self, text: str) -> None:
        self.send(1, text.encode("utf-8"))

    def recv(self) -> str:
        """The next text message (pings are answered, binary ignored)."""
        parts = b""
        while True:
            b0, b1 = self._read(2)
            n = b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            if n > MAX_FRAME:
                raise WsError("frame too large")
            mask = self._read(4) if b1 & 0x80 else None
            data = self._read(n)
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            op = b0 & 0x0F
            if op == 8:
                raise WsError("closed by the TV" + (f" ({struct.unpack('>H', data[:2])[0]})" if len(data) >= 2 else ""))
            if op == 9:
                self.send(10, data)
                continue
            if op in (0, 1):
                parts += data
                if b0 & 0x80:
                    return parts.decode("utf-8", "replace")

    def close(self) -> None:
        try:
            self.send(8, b"\x03\xe8")
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


def connect(url: str, timeout: float = 8.0, origin: str | None = None, pin: str = "") -> Conn:
    """Open a WebSocket. For wss, `pin` is the expected certificate SHA-256 (hex); empty = first use, recorded."""
    u = urlsplit(url)
    if u.scheme not in ("ws", "wss") or not u.hostname:
        raise WsError("ws:// or wss:// URL expected")
    port = u.port or (443 if u.scheme == "wss" else 80)
    raw = socket.create_connection((u.hostname, port), timeout=timeout)
    fp = ""
    if u.scheme == "wss":
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE   # self-signed on the TV: pinned below instead
        raw = ctx.wrap_socket(raw, server_hostname=u.hostname)
        fp = hashlib.sha256(raw.getpeercert(binary_form=True) or b"").hexdigest()
        if pin and fp != pin:
            raw.close()
            raise WsError("the TV's certificate changed: pair again (omarchy-tv native forget, then pair)")
    key = base64.b64encode(os.urandom(16)).decode()
    path = (u.path or "/") + (("?" + u.query) if u.query else "")
    req = (f"GET {path} HTTP/1.1\r\nHost: {u.hostname}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
           f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n" + (f"Origin: {origin}\r\n" if origin else "") + "\r\n")
    raw.sendall(req.encode())
    head = b""
    while b"\r\n\r\n" not in head:
        d = raw.recv(4096)
        if not d:
            raw.close()
            raise WsError("no WebSocket answer")
        head += d
        if len(head) > 16384:
            raw.close()
            raise WsError("bad WebSocket answer")
    top, rest = head.split(b"\r\n\r\n", 1)
    lines = top.decode("latin-1").split("\r\n")
    if " 101 " not in lines[0] + " ":
        raw.close()
        raise WsError("the TV refused the connection: " + lines[0][:80])
    want = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
    if not any(l.lower().startswith("sec-websocket-accept:") and l.split(":", 1)[1].strip() == want for l in lines[1:]):
        raw.close()
        raise WsError("bad Sec-WebSocket-Accept")
    c = Conn(raw, fp)
    c.buf = rest
    return c
