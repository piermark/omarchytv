# OmarchyTV on Hisense VIDAA (experimental)

> **Experimental and unsupported.** Tested by the community on one TV (Hisense 55U7KQTUK, VIDAA 9). Port by
> [Egly443](https://github.com/piermark/omarchytv/issues/179) (#179). Reports and fixes are welcome in #179.

VIDAA has no developer mode, so OmarchyTV cannot be installed on it like on LG or Samsung. The supported way to try it
changes nothing on the TV: **your Omarchy PC serves the app, and the TV's own browser opens it.**

## Try it (no change to the TV)

1. On the PC, build the package (or take `omarchytv-vidaa-<version>.tar.gz` from a release):

   ```sh
   python3 vidaa/build-tar.py            # prints the path of omarchytv-vidaa-<version>.tar.gz
   ```

2. Serve it with the LG / Samsung bridge (plain HTTP on your LAN, like the rest of the bridge):

   ```sh
   omarchy-tv webos-serve --tv-app vidaa/out/omarchytv-vidaa-<version>.tar.gz
   ```

3. On the TV, open the browser and go to `http://<your PC's LAN IP>:8765/tv/`. Bookmark it. The app finds the PC by
   itself (it is the one that served the page), so status, AI credits, Grok Bot and the other bridge features work
   as on LG and Samsung. Weather follows your IP location until you pick a city.

## What works and what does not

- The same app as on LG and Samsung: the Home, widgets, themes, Pulse, Cinemarchy, Grok Bot, the PC bridge. Checked
  served from the bridge in a desktop browser; on a real VIDAA TV only by the community so far (#179).
- The VIDAA remote is a pointer: arrows move a cursor and OK clicks. Only the colour keys reach the page as keys.
- The app cannot open the TV's own apps (Netflix, YouTube…): VIDAA has no web API for it. The tiles return you to
  the VIDAA Home, where you open the app.
- No "Update via PC": open the new package with `--tv-app` instead.
- The VIDAA Home tile does not work; use the browser bookmark.

## On the TV itself (advanced, experimental)

To have OmarchyTV on the TV without the PC, the community method from #179 is in
[INSTALL-VIDAA-ADVANCED.md](INSTALL-VIDAA-ADVANCED.md). It changes a service of the TV's firmware and opens a root
shell, so it is **unsupported and at your own risk**, and the two files it needs come from the contributor (#179), not
from this repository. Prefer the browser way above.

## For contributors

- `vidaa-shim.js` sets `OMARCHY_PLATFORM = "vidaa"`, the app list and the launch behaviour; the shared app is
  `webos/app/`. Tests: `node --test vidaa/shim.test.cjs`.
- `build-tar.py` builds the package from `webos/app/` (like `tizen/build-wgt.py`).
- `VIDAA-GAP-ANALYSIS.md` lists what is done and what is missing, from the original port.
