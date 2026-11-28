"""v2.23 the PC's camera and microphone on the TV, inside an OmarchyTV screen (WebRTC, the TV only receives).

`omarchy-link camera` serves one page on 127.0.0.1 (a random port and a random path, Host checked) and opens it
in the browser: the browser captures the camera and the microphone (its own permission prompt), makes the WebRTC
offer, and this process carries the offer and the answer over the signed link (POST /v1/rtc, GET /v1/rtc). The
TV asks its owner for every call and shows a red badge while it runs. Media goes browser -> TV on the LAN,
never through this process and never recorded. Other TV apps (Meet, Zoom) do not see it: there is no virtual
camera on the TV.

`omarchy-link camera --stop` hangs up from anywhere.
"""
from __future__ import annotations

import http.server
import json
import os
import secrets
import shutil
import subprocess
import threading
import time

from . import client as link

PAGE = """<!doctype html><html><head><meta charset=utf-8><title>OmarchyTV · camera on the TV</title>
<style>body{margin:0;background:#1a1b26;color:#a9b1d6;font:15px monospace;display:flex;flex-direction:column;align-items:center}
video{width:min(92vw,960px);margin-top:18px;border-radius:10px;background:#000;transform:scaleX(-1)}
#s{margin:14px;color:#c0caf5}button{font:inherit;margin:4px;padding:8px 16px;border-radius:20px;border:1px solid #7aa2f7;background:#1a1b26;color:#c0caf5;cursor:pointer}
button.r{border-color:#f7768e;color:#f7768e}</style></head><body>
<video id=v autoplay muted playsinline></video><div id=s>Allow the camera and the microphone in the browser…</div>
<div><button id=mic>Mute mic</button><button id=cam>Camera off</button><button id=end class=r>Hang up</button></div>
<script>
const B = location.pathname.replace(/\\/$/, ""), S = document.getElementById("s");
let pc, stream, done = false;
const say = t => S.textContent = t;
async function post(p, b) { const r = await fetch(B + p, {method: "POST", body: JSON.stringify(b || {})}); return r.json(); }
function stop(t) { if (done) return; done = true; say(t); if (stream) stream.getTracks().forEach(x => x.stop()); if (pc) pc.close(); navigator.sendBeacon(B + "/hangup", "{}"); }
document.getElementById("end").onclick = () => stop("Call ended. You can close this tab.");
document.getElementById("mic").onclick = e => { const a = stream && stream.getAudioTracks()[0]; if (a) { a.enabled = !a.enabled; e.target.textContent = a.enabled ? "Mute mic" : "Unmute mic"; } };
document.getElementById("cam").onclick = e => { const v = stream && stream.getVideoTracks()[0]; if (v) { v.enabled = !v.enabled; e.target.textContent = v.enabled ? "Camera off" : "Camera on"; } };
addEventListener("pagehide", () => stop(""));
(async () => {
  try { stream = await navigator.mediaDevices.getUserMedia({video: {width: {ideal: 1280}, height: {ideal: 720}}, audio: true}); }
  catch (e) { return stop("No camera or microphone: " + e.message); }
  document.getElementById("v").srcObject = stream;
  pc = new RTCPeerConnection({iceServers: []});
  stream.getTracks().forEach(t => pc.addTrack(t, stream));
  pc.onconnectionstatechange = () => { if (pc.connectionState === "connected") say("On the TV ● live"); if (["failed", "closed"].includes(pc.connectionState)) stop("The call ended."); };
  await pc.setLocalDescription(await pc.createOffer());
  await new Promise(r => { if (pc.iceGatheringState === "complete") return r(); pc.onicegatheringstatechange = () => pc.iceGatheringState === "complete" && r(); setTimeout(r, 3000); });
  const o = await post("/offer", {sdp: pc.localDescription.sdp});
  if (o.error) return stop("The TV said: " + (o.message || o.error));
  say("Answer on the TV: allow the camera from the PC…");
  while (!done) {
    await new Promise(r => setTimeout(r, 1000));
    let a; try { a = await (await fetch(B + "/answer")).json(); } catch (e) { continue; }
    if (a.id !== o.id || a.state === "ended") return stop("The TV ended the call.");
    if (a.state === "declined") return stop("Not allowed on the TV" + (a.reason ? ": " + a.reason : "") + ".");
    if (a.state === "answered" && !pc.remoteDescription) { await pc.setRemoteDescription({type: "answer", sdp: a.answer}); say("Connecting…"); }
  }
})();
</script></body></html>"""


class Bridge:
    """The page's three calls, each one signed to the paired TV. Testable without a browser."""

    def __init__(self, c: link.Client):
        self.c = c
        self.id = None
        self.last = time.time()

    def offer(self, body: dict) -> tuple[int, dict]:
        sdp = str(body.get("sdp", ""))
        if not sdp.startswith("v=0") or len(sdp) > 48 * 1024:
            return 400, {"error": "bad_request", "message": "not a WebRTC offer"}
        try:
            r = self.c.request("POST", "/v1/rtc", {"sdp": sdp}, timeout=8)
        except link.LinkError as e:
            return 200, {"error": "tv", "message": ("this TV has no camera screen (update OmarchyTV to 2.23)"
                                                    if e.status in (404, 409) else str(e))[:160]}
        self.id = r.get("id")
        return 200, {"id": self.id}

    def answer(self) -> tuple[int, dict]:
        self.last = time.time()
        try:
            return 200, self.c.request("GET", "/v1/rtc", timeout=8)
        except link.LinkError as e:
            return 200, {"state": "waiting", "error": str(e)[:120]}

    def hangup(self) -> None:
        try:
            self.c.request("POST", "/v1/rtc/hangup", {}, timeout=5)
        except link.LinkError:
            pass


def serve(c: link.Client, open_page=True, say=print, idle_s: float = 30.0) -> int:
    br = Bridge(c)
    token = secrets.token_urlsafe(18)
    stop = threading.Event()

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _ok(self) -> str | None:
            host = self.headers.get("Host", "")
            if host != f"127.0.0.1:{self.server.server_address[1]}":   # no DNS rebinding
                return None
            pre = f"/{token}"
            return self.path[len(pre):] if self.path == pre or self.path.startswith(pre + "/") else None

        def _send(self, status: int, body: bytes, ctype="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            p = self._ok()
            if p is None:
                return self._send(404, b"{}")
            if p in ("", "/"):
                return self._send(200, PAGE.encode(), "text/html; charset=utf-8")
            if p == "/answer":
                st, out = br.answer()
                if out.get("state") in ("ended", "declined") and br.id and out.get("id") == br.id:
                    threading.Timer(3, stop.set).start()
                return self._send(st, json.dumps(out).encode())
            self._send(404, b"{}")

        def do_POST(self):
            p = self._ok()
            if p is None:
                return self._send(404, b"{}")
            n = int(self.headers.get("Content-Length") or 0)
            if n > 64 * 1024:
                return self._send(413, b"{}")
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                body = {}
            if p == "/offer":
                st, out = br.offer(body if isinstance(body, dict) else {})
                return self._send(st, json.dumps(out).encode())
            if p == "/hangup":
                br.hangup()
                stop.set()
                return self._send(200, b"{}")
            self._send(404, b"{}")

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    url = f"http://127.0.0.1:{srv.server_address[1]}/{token}/"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    say("Camera on the TV: allow the camera in the browser, then on the TV")
    if open_page:
        _open(url)
    try:
        while not stop.wait(2):
            if br.id is None and time.time() - br.last > 300:
                break   # the page never dialled
            if br.id is not None and time.time() - br.last > idle_s:
                br.hangup()   # the page is gone (closed tab, crashed browser): end the call on the TV
                break
    except KeyboardInterrupt:
        br.hangup()
    srv.shutdown()
    say("Camera call ended")
    return 0


def _open(url: str) -> None:
    for argv in (["omarchy-launch-webapp", url], ["chromium", "--app=" + url], ["xdg-open", url]):
        if shutil.which(argv[0]):
            subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True, env={**os.environ})
            return
    print(url)
