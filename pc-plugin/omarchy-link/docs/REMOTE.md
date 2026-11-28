# The bar as the TV's remote (v2.23)

Everything here drives the TV through one short list of steps (`lib/omarchy_link/actions.py`): remote keys
(never power), apps by name, channels, inputs, Ambilight, the lights hub, Home Assistant entities the TV is set up
for, this PC's theme, typing into an LG / Samsung field, short waits. Nothing outside that list runs, whoever
asks: you, a saved macro, the PC's AI or an agent. It works with the paired Android TV, or with an LG / Samsung
TV paired on the bridge (`omarchy-tv native pair`).

## TV mode: the keyboard is the remote

```bash
omarchy-link tv-keys install --apply    # writes ~/.config/hypr/omarchy-tv-keys.conf and sources it once
omarchy-link tv-keys remove
```

**SUPER+ALT+T** enters TV mode (a notification says so). Then: arrows, Enter = OK, Backspace = back, H = home,
Space = play / pause, + and − = volume (held: repeats), M = mute, PgUp / PgDn = channel, S = settings, I = input,
0–9. **Esc** (or SUPER+ALT+T again) leaves. Outside TV mode the keys are Omarchy's as always.

## Tell the TV

In the Remote tab, or:

```bash
omarchy-link do "metti Netflix e abbassa le luci"          # shows the plan, asks, runs
omarchy-link do "volume up 3, channel 5" --yes
omarchy-link do "something for a cosy film night" --ai --dry-run
```

Plain words are understood on this PC without an AI (Italian and English: open / metti, volume, mute, pause,
channel, HDMI, the lights, a macro's name). When they are not enough, the PC's own AI (the ask providers) writes the
plan; its answer is checked against the list, so it cannot add anything else. The plan is always shown before it
runs. Omarchy's dictation types into the field, so it works by voice too.

## Macros

Cinema, Night, Party and Pause all are built in; "Save as macro" keeps a plan under its own name.

```bash
omarchy-link macro list
omarchy-link macro run Cinema
omarchy-link macro save "Sport" --steps '[{"launch":"DAZN"},{"ambilight":"video","brightness":80}]'
omarchy-link macro remove Sport
```

Yours are in `~/.config/omarchy-link/remote-macros.json` (mode 600); one with a built-in's name replaces it. A
step outside the list in that file is dropped when it is read.

## Agents

The MCP bridge (`omarchy-link mcp`) answers these on the PC: `tv_remote_steps` and `tv_macro_run` (scope
`control`), `tv_remote_plan` and `tv_macro_list` (scope `read`). An agent with a `read` or `notify` bridge cannot
drive the TV.
