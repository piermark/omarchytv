# Build the TV by talking (v2.24)

Press the mic on the remote and say what you want. Your PC's AI builds it, and it shows up on the TV a few seconds
later:

- *"Make me a widget with the weather in Fubine and a countdown to New Year"*
- *"Bigger"* · *"Add the Juventus news"* · *"Undo"*
- *"A cyberpunk theme in the rain"*: palette, wallpaper and Pulse scene, applied together to the TV, the Omarchy
  desktop (Hyprland, bar, terminal) and the room's lights
- *"A theme from this photo"*: send a photo to the PC (LocalSend saves it in Downloads), then say it
- *"Put the Tokyo Night theme"*: an installed theme is used as it is, with no AI

It is **off by default**:

```sh
omarchy-link maker on
```

It uses the AI that the TV assistant already uses on your PC (Claude Code, Codex, Gemini, Grok, ollama, or an API).
In [offline mode](WIREGUARD.md#offline-mode) it uses only a local model.

## How it stays safe

- **The AI writes data, never code.** A widget is a small JSON recipe: where the numbers come from (weather, a JSON
  or RSS feed, time, a countdown, this PC, text, or an installed [widget pack](WIDGET-PACKS.md)) and how they show
  on one of the TV's own text widgets. The PC checks the recipe, fetches the data itself, and sends plain text to the
  TV through the usual `/v1/widgets` API. Nothing is rendered as HTML, and nothing the AI writes is run.
- **You approve every new site on the TV.** The first time a widget wants to read from a website, the TV asks
  *Allow / No* (agent messages and questions must be on: Settings › Agents). Approved sites are listed by
  `omarchy-link maker status`. Redirects to another host are refused. The weather uses Open-Meteo, which is built in.
- **Themes are checked.** The PC fixes any text colour that would not read on the background, draws the wallpaper
  itself (nothing is downloaded), and writes a normal Omarchy theme folder `~/.config/omarchy/themes/ai-<name>/`. A
  folder it did not write is never touched.
- **Undo.** "Undo" (or `omarchy-link maker undo`) takes back the last widget, change or theme. Up to 10 steps.

## From the command line

```sh
omarchy-link maker widget "the weather in Rome and the next Juventus match"
omarchy-link maker edit "bigger, and add tomorrow"
omarchy-link maker theme "a warm winter cabin"
omarchy-link maker photo ~/Downloads/sunset.jpg
omarchy-link maker undo
omarchy-link maker status        # widgets, approved sites, undo steps
omarchy-link widgets export ai-rome rome.json   # share a widget; widgets import rome.json
```

Widgets refresh on the PC every 5 to 1440 minutes (the recipe's `refreshMin`) while the PC is on. When the PC is off,
the TV keeps the last numbers and dims them once they are old.

## Limits

- Android TV first. LG and Samsung get the widgets through the bridge in a later release.
- The AI can only use public feeds it knows. For anything else (a team's results, your own services, an API with a
  key), use or write a [widget pack](WIDGET-PACKS.md).
