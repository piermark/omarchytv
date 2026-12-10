# OmarchyTV over WireGuard (v2.24)

Omarchy Link is local-network only by design. **WireGuard** is a first-class way back home, next to
[Tailscale](TAILSCALE.md). Use it when you already run a WireGuard server, for example on your router (FRITZ!Box,
OpenWrt, UniFi, pfSense/OPNsense), on a Raspberry Pi or with `wg-quick`. It is **off by default** on both sides.

Nothing is opened to the internet by OmarchyTV: no port forwarding for Link, no cloud relay. Your WireGuard server
is the only door, and it is yours.

## How it works

```
laptop (Omarchy, wg0 10.6.0.2)  ──WireGuard──▶  router (10.6.0.1 / 192.168.1.1)  ──LAN──▶  TV 192.168.1.50:47800
```

- **The PC** normally only talks to a TV on one of its own subnets. With `omarchy-link wireguard on` and a WireGuard
  interface up, it also talks to a TV on a **private** address (10.x, 172.16-31.x, 192.168.x, fdxx::) that is
  reached through the tunnel. Never a public address.
- **The TV** normally only accepts peers from its own subnet. Your laptop arrives from the tunnel's network
  (`10.6.0.0/24` in the picture). The PC sends that network to the TV, and the TV accepts it only after you turn
  **Allow WireGuard networks** on, on the TV itself. A PC cannot turn it on.
- Every request is still paired, signed and encrypted exactly as on the LAN.

If your router masquerades (NATs) the tunnel into the LAN, the TV sees the router's LAN address and you only need
the PC side.

## Set it up

1. Connect the tunnel on the PC (`wg-quick up wg0`, or the WireGuard connection in NetworkManager). The tunnel
   must route your home LAN (for example `AllowedIPs = 10.6.0.0/24, 192.168.1.0/24`).
2. On the PC:

   ```sh
   omarchy-link wireguard on          # detects wg* interfaces and sends their networks to the TV
   omarchy-link wireguard add 10.6.0.0/24   # or name the tunnel network yourself
   omarchy-link wireguard status
   ```

3. On the TV: **Settings › Connect Omarchy Linux › Allow WireGuard networks → on**. The row shows the networks the
   PC sent, for example `on · 10.6.0.0/24`.
4. Pair once on the LAN as usual, or pair through the tunnel with `omarchy-link pair 192.168.1.50` (mDNS
   discovery does not cross a tunnel, so give the TV's address).

## Rules and limits

- Networks: RFC 1918 IPv4 with a prefix of /16 or narrower, or ULA IPv6 (`fc00::/7`) /48 or narrower; at most 4.
  `0.0.0.0/0`, public ranges and the Tailscale ranges are refused by both the PC and the TV.
- `omarchy-link wireguard off` clears the networks on the PC and on the TV.
- `GET /v1/link/wireguard` (paired PC) answers `{enabled, nets, offline}`; `PUT /v1/link/wireguard {"nets": [...]}`
  stores the networks (the switch stays the TV owner's).
- LG / Samsung: the PC bridge (`omarchy-tv webos-serve`) already accepts LAN peers on private addresses; the TV app
  reaches the bridge on the PC's LAN address as before.
- Tailscale and WireGuard can be on together; each keeps its own switch.

## Offline mode

WireGuard pairs well with the new **offline mode** (also off by default), for a house where nothing leaves:

- On the TV: **Settings › Connect Omarchy Linux › Offline mode → on**. OmarchyTV itself reaches nothing outside the
  house. Weather, radio from the internet, update checks, Pulse's live data, web apps and YouTube stop. The LAN,
  Link, casts from the PC, Home Assistant on the LAN, Hue and local IPTV keep working.
- On the PC: `omarchy-link offline on`. omarchy-link and `omarchy-tv` use no internet. The TV assistant and the AI
  maker answer only with a local model (ollama, or an OpenAI-compatible API on your LAN); sign-in CLIs that call
  home (Claude Code, Codex, Gemini, Grok) are not used.

Android itself, Google services and other apps on the TV are not covered by OmarchyTV's offline mode. Use your
router or a DNS filter for those.
