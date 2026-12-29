# OmarchyTV Photo & Video Slideshow (v2.27.0)

An Omarchy-styled photo & video slideshow (tiled Hyprland-like frame, active theme colors, live clock & date overlay, no Mac window dots). Off by default. Turn it on or off on the TV under the main **omarchytv** menu → **Screensaver → Use Photo & Video Slideshow**, with `slideshow.enabled` in `omarchytv.json`, or accept the prompt shown when opening the slideshow or the upload screen. Works as a **Screensaver** (`screensaver.mode = "slideshow"`) or as a direct launch from the main **omarchytv** menu → **Screensaver** or **Walker**.

## Supported Sources

### 1. Phone Upload via QR (Default — No Account, No PC Needed)
1. Open the main **omarchytv** menu → **Screensaver → Upload photos & videos (QR)** (or search **Upload Slideshow** in Walker).
2. Scan the QR code from any phone on the same Wi-Fi, or open the shown LAN URL and enter the 6-digit PIN (valid for that upload session; a new PIN is generated each time the dialog opens).
3. Select photos (`JPG`, `PNG`, `WebP`, `HEIC` on Android 9+) and videos (`MP4`/H.264, `WebM`).
4. Press **Done** on the TV — the temporary LAN upload server stops immediately.

Security & limits: LAN peers only, a fresh 6-digit PIN for each upload session, required on every upload, content verified by magic bytes (extensions are never trusted), safe generated filenames (no path traversal), max 25 MB/photo, max 150 MB/video, max 200 items / 500 MB total, minimum 200 MB free space preserved on the TV.

### 2. The App's Own Folder on the TV (No Account)
Point `slideshow.folder` in `omarchytv.json` to a folder inside the app's own external files directory:
```json
{
  "slideshow": {
    "enabled": true,
    "folder": "/sdcard/Android/data/com.omarchytv.home/files/slideshow",
    "intervalSec": 12,
    "reducedMotion": false,
    "videoMuted": true,
    "videoMaxSec": 30
  }
}
```

Copy files there from a computer, for example with `adb push photo.jpg /sdcard/Android/data/com.omarchytv.home/files/slideshow/`. OmarchyTV does not request storage or media permissions, so shared folders such as `/sdcard/Pictures` are generally not readable.

> **USB drives are not supported yet.** To use files from a USB drive, copy them on a computer into the app's folder above, serve them with `omarchy-link photos`, or upload them from your phone with the QR code.

### 3. LAN HTTP Manifest URL (Android TV; NAS / Home Server / PC)
Point `slideshow.lanUrl` to any private LAN / tailnet JSON manifest (`{"items": [{"url": "http://192.168.1.x:8767/media/photo.jpg", "kind": "photo"}]}`). Media is cached locally on the TV so offline playback continues without errors.

### 4. Google Photos Public Shared-Album Link (Best Effort / Unofficial)
Set `slideshow.sharedAlbumUrl` to a public `https://photos.app.goo.gl/...` or `https://photos.google.com/share/...` link.
> **Note:** Google provides no official API for public shared-album links. OmarchyTV extracts photo URLs best-effort and caches TV-sized copies locally; if Google changes its page markup, OmarchyTV fails gracefully and keeps showing any cached photos.

### 5. Optional PC-Side Google Photos Picker (`omarchy-link photos`)
Since **March 31, 2025**, Google removed `photoslibrary.readonly` for third-party apps — apps can only read albums they created via the Library API. The official supported path is the **Google Photos Picker API** (`https://www.googleapis.com/auth/photospicker.mediaitems.readonly`), which runs on your PC so **no Google credentials ever live on the TV**:

1. In Google Cloud Console, enable **Google Photos Picker API** and create an OAuth Desktop client.
2. Put your credentials in `~/.config/omarchy-link/secrets.json` with `chmod 600`:
   ```json
   {
     "google_photos": {
       "client_id": "YOUR_CLIENT_ID.apps.googleusercontent.com",
       "client_secret": "YOUR_CLIENT_SECRET",
       "refresh_token": "YOUR_REFRESH_TOKEN"
     }
   }
   ```
3. Run `omarchy-link photos picker` (or `omarchy-link photos folder ~/Pictures/Family`) to download, EXIF-orient, resize and cache locally in `~/.cache/omarchy-link/photos/`.
4. Run `omarchy-link photos serve --port 8767` and set `slideshow.lanUrl` on the TV to `http://<pc-lan-ip>:8767/manifest.json`.

> **API limitation:** Picker API `baseUrl` links expire after ~60 minutes, so `omarchy-link photos picker` downloads and caches all selected items locally right away.

## Videos, Weak TVs & Platform Support
- **Videos:** Muted by default (`videoMuted: true`, press `M`/Mute to toggle sound), capped at `videoMaxSec` (default `30`s, `0` = full clip), unsupported codecs are skipped gracefully.
- **Weak TVs (< 2.5 GB RAM):** Automatic light mode — downsampled images, no Ken Burns zoom, videos disabled by default (`videoOnWeak: false`).
- **Offline:** Plays cached photos/videos; if empty in screensaver mode, falls back silently to the still wallpaper with no errors.
- **Platform support:** Full Photo & Video Slideshow (QR upload, app's own folder, LAN manifest, shared album, PC-side Google Photos Picker) is currently **Android TV / Google TV**. Tizen and webOS support is planned for a future release.
