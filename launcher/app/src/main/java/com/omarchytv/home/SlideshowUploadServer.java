package com.omarchytv.home;

import com.omarchytv.home.link.NetPolicy;

import org.json.JSONObject;

import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.Closeable;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * v2.27 LAN-only one-time-PIN HTTP upload server for the Photo & Video Slideshow.
 * Only runs while the QR upload dialog is open on the TV; never exposed when the feature is off.
 * Validates peer IP via {@link NetPolicy#localHost}, requires the 6-digit PIN on every request,
 * caps body size, and delegates magic-byte/quota/path-safety checks to {@link SlideshowStore}.
 */
public final class SlideshowUploadServer implements Closeable {

    public interface Listener {
        void onUploaded(int totalCount);
    }

    private final File storeDir;
    private final int apiLevel;
    private final String pin;
    private final Listener listener;
    private ServerSocket server;
    private Thread acceptThread;
    private volatile boolean running;

    public SlideshowUploadServer(File storeDir, int apiLevel, Listener listener) {
        this.storeDir = storeDir;
        this.apiLevel = apiLevel;
        this.listener = listener;
        this.pin = String.format(Locale.ROOT, "%06d", new SecureRandom().nextInt(1_000_000));
    }

    public String pin() {
        return pin;
    }

    public int port() {
        return server != null ? server.getLocalPort() : -1;
    }

    public void start(InetAddress bindAddr, int port) throws IOException {
        if (running) return;
        server = new ServerSocket(port, 8, bindAddr);
        running = true;
        acceptThread = new Thread(this::acceptLoop, "slideshow-upload");
        acceptThread.setDaemon(true);
        acceptThread.start();
    }

    @Override
    public void close() {
        running = false;
        if (server != null) {
            try { server.close(); } catch (IOException ignored) {}
            server = null;
        }
    }

    private void acceptLoop() {
        while (running && server != null && !server.isClosed()) {
            try {
                Socket s = server.accept();
                s.setSoTimeout(15_000);
                Thread t = new Thread(() -> handle(s), "slideshow-req");
                t.setDaemon(true);
                t.start();
            } catch (IOException e) {
                if (!running) break;
            }
        }
    }

    private void handle(Socket s) {
        try (Socket sock = s;
             BufferedInputStream in = new BufferedInputStream(sock.getInputStream());
             OutputStream out = sock.getOutputStream()) {
            String peer = sock.getInetAddress() != null ? sock.getInetAddress().getHostAddress() : "";
            if (!NetPolicy.localHost(peer)) {
                send(out, 403, "text/plain", "LAN access only");
                return;
            }
            String reqLine = readLine(in);
            if (reqLine == null || reqLine.isEmpty()) return;
            String[] parts = reqLine.split(" ");
            if (parts.length < 2) { send(out, 400, "text/plain", "Bad request"); return; }
            String method = parts[0], target = parts[1];
            Map<String, String> headers = new HashMap<>();
            String line;
            while ((line = readLine(in)) != null && !line.isEmpty()) {
                int col = line.indexOf(':');
                if (col > 0) headers.put(line.substring(0, col).trim().toLowerCase(Locale.ROOT), line.substring(col + 1).trim());
            }
            String qPin = queryParam(target, "pin");
            String hPin = headers.get("x-omarchy-pin");
            String path = target.contains("?") ? target.substring(0, target.indexOf('?')) : target;

            if ("GET".equals(method) && "/".equals(path)) {
                boolean authed = pin.equals(qPin);
                send(out, 200, "text/html; charset=utf-8", uploadHtml(authed ? pin : ""));
                return;
            }
            if ("POST".equals(method) && "/upload".equals(path)) {
                if (!pin.equals(hPin) && !pin.equals(qPin)) {
                    send(out, 401, "application/json", new JSONObject().put("ok", false).put("error", "Invalid PIN").toString());
                    return;
                }
                long cl = -1;
                try { cl = Long.parseLong(headers.getOrDefault("content-length", "-1")); } catch (NumberFormatException ignored) {}
                if (cl <= 0 || cl > SlideshowStore.MAX_VIDEO_BYTES) {
                    send(out, 413, "application/json", new JSONObject().put("ok", false).put("error", "File too large or missing Content-Length").toString());
                    return;
                }
                byte[] body = readExact(in, (int) cl);
                if (body == null) {
                    send(out, 400, "application/json", new JSONObject().put("ok", false).put("error", "Incomplete upload").toString());
                    return;
                }
                long free = storeDir.getUsableSpace();
                SlideshowStore.SaveResult res = SlideshowStore.saveUpload(storeDir, body, apiLevel, free);
                if (!res.ok) {
                    send(out, 400, "application/json", new JSONObject().put("ok", false).put("error", res.error).toString());
                    return;
                }
                int count = SlideshowStore.listMedia(storeDir, "", apiLevel).size();
                if (listener != null) listener.onUploaded(count);
                send(out, 200, "application/json", new JSONObject()
                        .put("ok", true)
                        .put("kind", res.type.kind.name().toLowerCase(Locale.ROOT))
                        .put("count", count).toString());
                return;
            }
            send(out, 404, "text/plain", "Not found");
        } catch (Exception ignored) {
        }
    }

    private static String readLine(InputStream in) throws IOException {
        ByteArrayOutputStream buf = new ByteArrayOutputStream();
        int b;
        while ((b = in.read()) != -1) {
            if (b == '\n') break;
            if (b != '\r') buf.write(b);
            if (buf.size() > 8192) return null;
        }
        return b == -1 && buf.size() == 0 ? null : buf.toString("UTF-8");
    }

    private static byte[] readExact(InputStream in, int len) throws IOException {
        byte[] out = new byte[len];
        int off = 0;
        while (off < len) {
            int n = in.read(out, off, len - off);
            if (n < 0) return null;
            off += n;
        }
        return out;
    }

    private static String queryParam(String target, String key) {
        int q = target.indexOf('?');
        if (q < 0) return "";
        for (String pair : target.substring(q + 1).split("&")) {
            int eq = pair.indexOf('=');
            if (eq > 0 && key.equals(pair.substring(0, eq))) return pair.substring(eq + 1);
        }
        return "";
    }

    private static void send(OutputStream out, int code, String ct, String body) throws IOException {
        byte[] b = body.getBytes(StandardCharsets.UTF_8);
        String head = "HTTP/1.1 " + code + " OK\r\nContent-Type: " + ct + "\r\nContent-Length: " + b.length
                + "\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n";
        out.write(head.getBytes(StandardCharsets.US_ASCII));
        out.write(b);
        out.flush();
    }

    private static String uploadHtml(String prefillPin) {
        return "<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
                + "<title>OmarchyTV Slideshow Upload</title>"
                + "<style>body{background:#1a1b26;color:#c0caf5;font-family:monospace;margin:0;padding:24px}"
                + ".box{max-width:480px;margin:0 auto;border:2px solid #7aa2f7;padding:20px;background:#16161e}"
                + "h1{font-size:18px;margin:0 0 12px;color:#7aa2f7}p{font-size:13px;color:#9aa5ce}"
                + "input,button{width:100%;box-sizing:border-box;padding:12px;margin:8px 0;font-family:monospace;font-size:15px}"
                + "input{background:#24283b;color:#c0caf5;border:1px solid #414868}"
                + "button{background:#7aa2f7;color:#1a1b26;border:0;font-weight:bold;cursor:pointer}"
                + "#log{margin-top:12px;font-size:13px;white-space:pre-wrap}</style></head><body>"
                + "<div class='box'><h1>OMARCHY TV · SLIDESHOW UPLOAD</h1>"
                + "<p>Send photos (JPG, PNG, WebP, HEIC) and videos (MP4, WebM) over your local Wi-Fi. No account needed.</p>"
                + "<label>TV PIN</label><input id='pin' value='" + prefillPin + "' placeholder='6-digit PIN' inputmode='numeric'>"
                + "<input id='files' type='file' accept='image/*,video/mp4,video/webm' multiple>"
                + "<button onclick='go()'>Upload to TV</button><div id='log'></div></div>"
                + "<script>async function go(){const pin=document.getElementById('pin').value.trim();"
                + "const fs=document.getElementById('files').files;const log=document.getElementById('log');"
                + "if(!pin){log.textContent='Enter the 6-digit PIN shown on your TV.';return;}"
                + "if(!fs.length){log.textContent='Pick one or more photos or videos first.';return;}"
                + "log.textContent='';for(const f of fs){log.textContent+='Uploading '+f.name+'... ';try{"
                + "const r=await fetch('/upload',{method:'POST',headers:{'X-Omarchy-Pin':pin},body:f});"
                + "const j=await r.json();log.textContent+=(j.ok?'OK ('+j.kind+', total '+j.count+')':'Error: '+j.error)+'\n';"
                + "}catch(e){log.textContent+='Network error\n';}}}</script></body></html>";
    }
}
